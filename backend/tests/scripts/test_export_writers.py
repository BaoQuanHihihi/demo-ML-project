"""Test ghi file tất định (scripts/export_lib/writers.py)."""

import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from export_lib.writers import csv_text, format_size, write_csv, write_json, write_parquet


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "row_id": np.array([0, 1], dtype=np.int32),
            "IN_BYTES": np.array([1357.0, 0.5], dtype=np.float32),
            "flow_count": np.array([1, 7], dtype=np.int64),
        }
    )


def test_parquet_round_trips_dtypes_without_pandas_metadata(tmp_path):
    path = tmp_path / "x.parquet"

    write_parquet(_frame(), path)

    pd.testing.assert_frame_equal(pd.read_parquet(path), _frame())
    assert pq.read_schema(path).metadata is None


def test_parquet_is_byte_identical_across_runs(tmp_path):
    write_parquet(_frame(), tmp_path / "a.parquet")
    write_parquet(_frame(), tmp_path / "b.parquet")

    assert (tmp_path / "a.parquet").read_bytes() == (tmp_path / "b.parquet").read_bytes()


def test_json_is_utf8_indented_with_trailing_newline(tmp_path):
    path = tmp_path / "x.json"

    write_json({"lớp": "Không phải DNS", "v": [1, 0.5]}, path)

    text = path.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    assert "Không phải DNS" in text
    assert json.loads(text) == {"lớp": "Không phải DNS", "v": [1, 0.5]}


def test_json_rejects_nan_and_numpy_types(tmp_path):
    with pytest.raises(ValueError):
        write_json({"v": float("nan")}, tmp_path / "nan.json")
    with pytest.raises(TypeError):
        write_json({"v": np.int64(1)}, tmp_path / "np.json")


def test_csv_uses_unix_newlines_and_no_index(tmp_path):
    path = tmp_path / "x.csv"

    write_csv(pd.DataFrame({"a": [1, 2], "b": ["7.178", "0.0"]}), path)

    assert path.read_bytes() == b"a,b\n1,7.178\n2,0.0\n"


def test_csv_text_is_exactly_what_write_csv_writes(tmp_path):
    frame = pd.DataFrame({"a": [1, 2], "b": ["7.178", "0.0"], "c": [0.5, 1234567936.0]})
    path = tmp_path / "x.csv"

    write_csv(frame, path)

    assert path.read_bytes() == csv_text(frame).encode("utf-8")


def test_writers_create_parent_directories(tmp_path):
    path = tmp_path / "samples" / "x.csv"

    write_csv(pd.DataFrame({"a": [1]}), path)

    assert path.is_file()


@pytest.mark.parametrize(
    ("n_bytes", "text"),
    [(512, "512 B"), (2048, "2.0 KB"), (3_250_000, "3.10 MB")],
)
def test_format_size(n_bytes, text):
    assert format_size(n_bytes) == text
