"""Ghi file tất định: cùng dữ liệu → cùng byte (để chạy lại script ra file giống hệt)."""

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

PARQUET_COMPRESSION = "zstd"
KIB = 1024
MIB = 1024 * 1024


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    """Parquet nén zstd, bỏ schema metadata (chứa phiên bản pandas) để byte không phụ thuộc môi trường."""
    table = pa.Table.from_pandas(frame, preserve_index=False).replace_schema_metadata(None)
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, path, compression=PARQUET_COMPRESSION)


def write_json(payload: Any, path: Path) -> None:
    """JSON UTF-8 thụt lề 2; NaN/inf hoặc kiểu numpy lọt vào → lỗi ngay thay vì ghi sai."""
    text = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def csv_text(frame: pd.DataFrame) -> str:
    """Nội dung CSV đúng như `write_csv` ghi (không index, xuống dòng `\\n`)."""
    return frame.to_csv(index=False, lineterminator="\n")


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(csv_text(frame), encoding="utf-8", newline="")  # không đổi `\n` theo hệ điều hành


def format_size(n_bytes: int) -> str:
    if n_bytes >= MIB:
        return f"{n_bytes / MIB:.2f} MB"
    if n_bytes >= KIB:
        return f"{n_bytes / KIB:.1f} KB"
    return f"{n_bytes} B"
