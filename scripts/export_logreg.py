#!/usr/bin/env python3
"""Xuất model Logistic regression của ML-project-20261 (chỉ đọc) thành backend/models/logreg-33/model.json.

Chạy: `make model` (= `cd backend && uv run python ../scripts/export_logreg.py`). Nguồn là model.joblib của
seed 0 trong run ghim ở export_lib/sources.py. Pipeline được mở một lần ở đây; backend chỉ đọc tham số
dạng JSON. Sau khi ghi, script nạp lại file bằng chính code của backend để chắc chắn dùng được.
Mã thoát: 0 thành công · 2 thiếu/sai đầu vào.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))  # để import được `app` khi chạy thẳng script

from app.config import Settings  # noqa: E402
from app.services.flow_predictor import ModelStartupError  # noqa: E402
from app.services.model_service import MODEL_FILENAME, load_model  # noqa: E402
from export_lib.constants import DEPLOYED_SEED  # noqa: E402
from export_lib.logreg_model import load_pipeline, model_payload  # noqa: E402
from export_lib.sources import LOGREG_FULL, RUNS  # noqa: E402
from export_lib.writers import format_size, write_json  # noqa: E402
from export_samples import EXIT_BAD_INPUT, EXIT_OK, ML_PROJECT_NAME, default_ml_project  # noqa: E402


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ml-project", type=Path, default=None, help=f"thư mục gốc của {ML_PROJECT_NAME}")
    parser.add_argument("--out", type=Path, default=None, help="thư mục ghi (mặc định MODEL_DIR)")
    return parser.parse_args(argv)


def export_model(ml_project: Path, out_dir: Path) -> Path:
    source = f"{RUNS[LOGREG_FULL]}/seed_{DEPLOYED_SEED}"
    pipeline = load_pipeline(ml_project / source / "model.joblib")
    path = out_dir / MODEL_FILENAME
    write_json(model_payload(pipeline, source), path)
    load_model(out_dir)
    return path


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        path = export_model(
            args.ml_project or default_ml_project(), args.out or Settings().resolved_model_dir
        )
    except (FileNotFoundError, ValueError, ModelStartupError) as exc:
        print(f"LỖI đầu vào: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    print(f"Đã ghi {path} ({format_size(path.stat().st_size)})")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
