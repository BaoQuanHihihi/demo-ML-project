#!/usr/bin/env python3
"""Sinh backend/data/ từ ML-project-20261 (chỉ đọc): mẫu test, miền giá trị, report.json và 2 CSV mẫu.

Chạy: `make samples` (= `cd backend && uv run python ../scripts/export_samples.py`). Cần model đã copy vào
backend/models/lightgbm-33/ (hoặc MODEL_DIR / --model-dir) và CSV gốc trong ML-project-20261/data/raw/.
Trước khi ghi, script tự kiểm tra: số dòng mỗi phép sửa trên toàn CSV, giá trị đã sửa của mọi dòng test và
confusion matrix của model đều phải trùng số của ML-project-20261 (docs/03 mục 5). Lệch → không ghi file.
Mã thoát: 0 thành công · 1 số liệu không khớp · 2 thiếu/sai đầu vào.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))  # dùng lại model_service và raw_netflow của backend

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from app.config import Settings  # noqa: E402
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES  # noqa: E402
from app.services.model_service import ModelService, ModelStartupError, load_model  # noqa: E402
from export_lib import checks  # noqa: E402
from export_lib.constants import DEPLOYED_SEED, SEED  # noqa: E402
from export_lib.domains import build_feature_domains  # noqa: E402
from export_lib.frames import build_test_samples  # noqa: E402
from export_lib.raw_rows import ATTACK_COLUMN, RawScan, row_keys, scan_raw_csv  # noqa: E402
from export_lib.report import assemble_report, confusion_matrix  # noqa: E402
from export_lib.samples import sample_frames  # noqa: E402
from export_lib.sources import LGBM_FULL, RUNS, MLProjectSources  # noqa: E402
from export_lib.writers import format_size, write_csv, write_json, write_parquet  # noqa: E402

EXIT_OK, EXIT_INCONSISTENT, EXIT_BAD_INPUT = 0, 1, 2
ML_PROJECT_NAME = "ML-project-20261"


def default_ml_project() -> Path:
    """Thư mục ML-project-20261 nằm cạnh repo này, hoặc trong `myGithub/` cạnh repo này."""
    candidates = (REPO_ROOT.parent / ML_PROJECT_NAME, REPO_ROOT.parent / "myGithub" / ML_PROJECT_NAME)
    return next((path for path in candidates if path.is_dir()), candidates[0])


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ml-project", type=Path, default=None, help=f"thư mục gốc của {ML_PROJECT_NAME}")
    parser.add_argument("--model-dir", type=Path, default=None, help="thư mục model (mặc định MODEL_DIR)")
    parser.add_argument("--out", type=Path, default=BACKEND_DIR / "data", help="thư mục ghi (backend/data)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    model_dir = args.model_dir or Settings().resolved_model_dir
    try:
        written = export(args.ml_project or default_ml_project(), model_dir, args.out)
    except checks.ConsistencyError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return EXIT_INCONSISTENT
    except (FileNotFoundError, KeyError, ValueError, ModelStartupError) as exc:
        print(f"LỖI đầu vào: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    print(f"Đã ghi {len(written)} file vào {args.out}:")
    for path in written:
        print(f"  {format_size(path.stat().st_size):>10}  {path.relative_to(args.out).as_posix()}")
    return EXIT_OK


def export(ml_project: Path, model_dir: Path, out_dir: Path) -> list[Path]:
    """Tính mọi output trong bộ nhớ, tự kiểm tra, rồi mới ghi; trả về danh sách file đã ghi."""
    sources = MLProjectSources(ml_project)
    sources.ensure_exists()
    model = ModelService(load_model(model_dir))
    runs = {key: sources.load_run(key) for key in RUNS}
    raw_labels = list(runs[LGBM_FULL]["metrics"]["summary"]["recall"])
    checks.raise_if_any([*checks.class_name_problems(raw_labels), *checks.metric_problems(runs)])

    dataset = sources.load_dataset()
    test = dataset[dataset["fold"] == "test"].reset_index(drop=True)
    target = test[ATTACK_COLUMN].map({name: i for i, name in enumerate(raw_labels)}).to_numpy(dtype=np.int64)

    _progress(f"Dự đoán {len(test):,} dòng test bằng {model_dir.name}")
    pred = model.predict_proba(test[list(FEATURE_NAMES)]).argmax(axis=1)
    counts = confusion_matrix(target, pred, len(raw_labels))
    deployed = runs[LGBM_FULL]["metrics"]["per_seed"][str(DEPLOYED_SEED)]
    checks.raise_if_any(checks.confusion_problems(counts, deployed["confusion_matrix"]))
    _progress(f"Confusion matrix trùng metrics.json (seed {DEPLOYED_SEED})")

    scan = _find_raw_rows(sources, test, target)
    test_samples = build_test_samples(test["row_id"].to_numpy(), target, scan, pred)
    samples = sample_frames(test_samples, raw_labels, SEED)
    report = _build_report(sources, runs, model_dir.name)
    checks.raise_if_any(
        [
            *checks.feature_set_problems(report),
            *(
                p
                for name, rows in samples.items()
                for p in checks.sample_file_problems(name, rows, test_samples)
            ),
        ]
    )

    train = dataset[dataset["fold"] == "train"]
    outputs: dict[str, Any] = {
        "test_samples.parquet": test_samples,
        "feature_domains.json": build_feature_domains(train, f"{sources.relative('dataset')} (train)"),
        "report.json": report,
        **samples,
    }
    return [_write(out_dir / name, payload) for name, payload in outputs.items()]


def _find_raw_rows(sources: MLProjectSources, test: pd.DataFrame, target: np.ndarray) -> RawScan:
    _progress(f"Đọc lại {sources.relative('raw_csv')} để lấy giá trị trước khi sửa")
    scan = scan_raw_csv(sources.path("raw_csv"), row_keys(test, target))
    checks.raise_if_any(
        [
            *checks.scan_problems(scan, sources.load_json("prepare_summary")),
            *checks.matching_problems(scan, test["dup_count"].to_numpy()),
        ]
    )
    checks.raise_if_any(checks.conversion_problems("tập test", scan.raw, test))
    _progress(f"5 phép sửa trùng prepare_summary.json trên {scan.n_rows:,} dòng CSV và mọi dòng test")
    return scan


def _build_report(
    sources: MLProjectSources, runs: dict[str, dict[str, Any]], model_name: str
) -> dict[str, Any]:
    keys = (*RUNS, "prepare_summary", "k_curve", "shap_ranking")
    return assemble_report(
        runs=runs,
        seed_summaries=sources.load_seed_summaries(LGBM_FULL),
        prepare_summary=sources.load_json("prepare_summary"),
        k_curve_table=pd.read_csv(sources.path("k_curve")),
        shap_table=pd.read_csv(sources.path("shap_ranking")),
        class_names=CLASS_NAMES,
        deployed_seed=DEPLOYED_SEED,
        model_name=model_name,
        sources={key: sources.relative(key) for key in keys},
    )


def _write(path: Path, payload: Any) -> Path:
    writers = {".parquet": write_parquet, ".json": write_json, ".csv": write_csv}
    writers[path.suffix](payload, path)
    return path


def _progress(message: str) -> None:
    print(f"• {message}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
