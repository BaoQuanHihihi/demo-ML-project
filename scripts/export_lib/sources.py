"""Đường dẫn các file đọc từ ML-project-20261 (chỉ đọc)."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

LGBM_FULL, LGBM_TOP = "lgbm_full", "lgbm_top"

# Mỗi run là một lần chạy có tên theo thời gian + commit, nên ghim đúng tên thay vì lấy run mới nhất.
RUNS = {
    LGBM_FULL: "runs/lgbm/20261222-1054_lgbm_e9da166",
    LGBM_TOP: "runs/lgbm/20261222-1108_lgbm_e9da166",
    "rf_full": "runs/rf/20261222-1052_rf_e9da166",
    "rf_top": "runs/rf/20261222-1108_rf_e9da166",
    "mlp_full": "runs/mlp/20261222-1104_mlp_e9da166",
    "mlp_top": "runs/mlp/20261222-1118_mlp_e9da166",
    "logreg_full": "runs/logreg/20261222-1051_logreg_e9da166",
    "logreg_top": "runs/logreg/20261222-1107_logreg_e9da166",
}
SHAP_RUN = "runs/shap/20261220-2319_shap_4236f5c"

_FILES = {
    "raw_csv": "data/raw/NF-ToN-IoT-v2.csv",
    "dataset": "data/processed/dataset.parquet",
    "split": "data/processed/split.parquet",
    "prepare_summary": "data/processed/prepare_summary.json",
    "k_curve": f"{SHAP_RUN}/k_curve.csv",
    "shap_ranking": f"{SHAP_RUN}/shap_ranking.csv",
}
_RUN_FILES = ("meta.json", "metrics.json")


@dataclass(frozen=True)
class MLProjectSources:
    """Mọi file đọc từ ML-project-20261; `root` là thư mục gốc của dự án đó."""

    root: Path

    def path(self, key: str) -> Path:
        return self.root / _FILES[key]

    def relative(self, key: str) -> str:
        """Đường dẫn tương đối (ghi vào report.json để truy nguồn, không lộ đường dẫn máy)."""
        return RUNS[key] if key in RUNS else _FILES[key]

    def ensure_exists(self) -> None:
        expected = [
            *(self.path(key) for key in _FILES),
            *(self.root / run / name for run in RUNS.values() for name in _RUN_FILES),
        ]
        missing = [str(path) for path in expected if not path.is_file()]
        if missing:
            raise FileNotFoundError(
                "Thiếu file đầu vào của ML-project-20261:\n" + "\n".join(f"  - {m}" for m in missing)
            )

    def load_json(self, key: str) -> Any:
        return _read_json(self.path(key))

    def load_run(self, key: str) -> dict[str, Any]:
        """`meta` và `metrics` của một run; chỉ nhận run đã hoàn tất và đánh giá trên test."""
        run_dir = self.root / RUNS[key]
        meta, metrics = (_read_json(run_dir / name) for name in _RUN_FILES)
        if meta["status"] != "completed" or metrics["evaluated_on"] != "test":
            raise ValueError(f"{RUNS[key]} chưa hoàn tất hoặc không đánh giá trên test")
        return {"meta": meta, "metrics": metrics}

    def load_seed_summaries(self, key: str) -> dict[int, dict[str, Any]]:
        """`training_summary.json` của từng seed trong một run LightGBM."""
        seeds = self.load_run(key)["metrics"]["per_seed"]
        run_dir = self.root / RUNS[key]
        return {int(s): _read_json(run_dir / f"seed_{s}" / "training_summary.json") for s in seeds}

    def load_dataset(self) -> pd.DataFrame:
        """dataset.parquet ghép cột `fold` theo `row_id`."""
        dataset, split = pd.read_parquet(self.path("dataset")), pd.read_parquet(self.path("split"))
        merged = dataset.merge(split, on="row_id", how="left", validate="one_to_one")
        if merged["fold"].isna().any():
            raise ValueError("split.parquet không phủ hết các dòng của dataset.parquet")
        return merged


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))
