"""Test scripts/export_samples.py: nguồn, mã thoát, và chạy thật (cần model + ML-project-20261)."""

import json
from pathlib import Path

import pytest

import export_samples
from app.config import Settings
from export_lib.checks import ConsistencyError
from export_lib.sources import RUNS, MLProjectSources

REPO_ROOT = Path(__file__).resolve().parents[3]
COMMITTED_DATA = REPO_ROOT / "backend" / "data"
OUTPUT_FILES = {
    "test_samples.parquet",
    "feature_domains.json",
    "report.json",
    "samples/batch_small.csv",
    "samples/batch_mixed.csv",
}


class TestSources:
    def _write_run(self, root: Path, key: str, status="completed", evaluated_on="test") -> None:
        run = root / RUNS[key]
        run.mkdir(parents=True)
        (run / "meta.json").write_text(json.dumps({"status": status}), encoding="utf-8")
        (run / "metrics.json").write_text(json.dumps({"evaluated_on": evaluated_on}), encoding="utf-8")

    def test_lists_every_missing_input(self, tmp_path):
        with pytest.raises(FileNotFoundError) as info:
            MLProjectSources(tmp_path).ensure_exists()

        for name in ("NF-ToN-IoT-v2.csv", "dataset.parquet", "prepare_summary.json", RUNS["logreg_top"]):
            assert name in str(info.value)

    def test_sources_are_written_relative_to_the_project(self, tmp_path):
        sources = MLProjectSources(tmp_path)

        assert sources.relative("dataset") == "data/processed/dataset.parquet"
        assert sources.relative("logreg_full") == RUNS["logreg_full"]

    def test_finished_test_run_is_loaded(self, tmp_path):
        self._write_run(tmp_path, "logreg_full")

        assert MLProjectSources(tmp_path).load_run("logreg_full")["metrics"] == {"evaluated_on": "test"}

    @pytest.mark.parametrize("bad", [{"status": "running"}, {"evaluated_on": "val"}])
    def test_unfinished_or_validation_runs_are_refused(self, tmp_path, bad):
        self._write_run(tmp_path, "logreg_full", **bad)

        with pytest.raises(ValueError, match="chưa hoàn tất"):
            MLProjectSources(tmp_path).load_run("logreg_full")


class TestMain:
    def test_default_output_is_backend_data(self):
        assert export_samples.parse_args([]).out == COMMITTED_DATA

    @pytest.mark.parametrize("parent", ["", "myGithub"])
    def test_ml_project_is_found_beside_the_repo_or_under_my_github(self, tmp_path, monkeypatch, parent):
        project = tmp_path / parent / "ML-project-20261"
        project.mkdir(parents=True)
        monkeypatch.setattr(export_samples, "REPO_ROOT", tmp_path / "demo")

        assert export_samples.default_ml_project() == project

    def test_missing_project_exits_2_without_writing(self, tmp_path, capsys):
        code = export_samples.main(["--ml-project", str(tmp_path / "nope"), "--out", str(tmp_path / "out")])

        assert code == 2
        assert "dataset.parquet" in capsys.readouterr().err
        assert not (tmp_path / "out").exists()

    def test_consistency_error_exits_1(self, tmp_path, monkeypatch, capsys):
        def _fail(*_args, **_kwargs):
            raise ConsistencyError(["phép sửa X: đổi 1 dòng ≠ 2"])

        monkeypatch.setattr(export_samples, "export", _fail)

        assert export_samples.main(["--out", str(tmp_path)]) == 1
        assert "phép sửa X" in capsys.readouterr().err

    def test_success_prints_each_file(self, tmp_path, monkeypatch, capsys):
        written = [tmp_path / "report.json"]
        written[0].write_text("{}\n", encoding="utf-8")
        monkeypatch.setattr(export_samples, "export", lambda *_a, **_k: written)

        assert export_samples.main(["--out", str(tmp_path)]) == 0
        assert "report.json" in capsys.readouterr().out


@pytest.mark.model
@pytest.mark.export
def test_fresh_export_matches_committed_files(ml_project, tmp_path):
    """Chạy lại script trên CSV gốc 2,7 GB → file giống hệt bản đã commit (khoảng 30 giây)."""
    if not (ml_project / "data/raw/NF-ToN-IoT-v2.csv").is_file():
        pytest.skip("không có CSV gốc")

    written = export_samples.export(ml_project, Settings().resolved_model_dir, tmp_path)

    assert {p.relative_to(tmp_path).as_posix() for p in written} == OUTPUT_FILES
    for name in OUTPUT_FILES:
        assert (tmp_path / name).read_bytes() == (COMMITTED_DATA / name).read_bytes(), name
