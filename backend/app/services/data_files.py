"""Kiểm tra file trong `backend/data/` (sinh bằng `make samples`) lúc khởi động."""

from collections.abc import Container
from pathlib import Path

DATA_HINT = "Chạy `make samples` (docs/03-model-and-data.md mục 5)."


class DataStartupError(RuntimeError):
    """Dữ liệu sinh sẵn thiếu hoặc sai cấu trúc → backend không được khởi động."""


def require_file(path: Path) -> Path:
    if not path.is_file():
        raise DataStartupError(f"Không tìm thấy {path}. {DATA_HINT}")
    return path


def require_keys(available: Container[str], required: tuple[str, ...], source: Path | str) -> None:
    missing = [key for key in required if key not in available]
    if missing:
        raise DataStartupError(f"{source} thiếu {missing}. {DATA_HINT}")
