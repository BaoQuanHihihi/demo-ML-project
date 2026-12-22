"""Test tìm lại dòng gốc trong CSV (scripts/export_lib/raw_rows.py) trên CSV nhỏ dựng tay."""

import numpy as np
import pandas as pd
import pytest

from app.services.raw_netflow import convert_raw
from export_lib.raw_rows import row_keys, scan_raw_csv
from tests.raw_helpers import make_raw_frame

DURATION = "FLOW_DURATION_MILLISECONDS"
XSS, DDOS = 2, 3

# Dòng 0 và 2 khác nhau ở raw nhưng giống nhau sau khi sửa; dòng 3 cùng đặc trưng nhưng khác nhãn.
ROWS = [
    {"ICMP_TYPE": 111, "OUT_BYTES": 5000},
    {"OUT_BYTES": 6000, "L7_PROTO": 7.178, DURATION: 4_294_000},
    {"ICMP_TYPE": 222, "OUT_BYTES": 5000},
    {"OUT_BYTES": 5000},
    {"OUT_BYTES": 7000},
]
LABELS = ["xss", "ddos", "xss", "ddos", "Benign"]


@pytest.fixture
def csv_path(tmp_path):
    path = tmp_path / "raw.csv"
    extra = {"IPV4_SRC_ADDR": ["10.0.0.1"] * len(ROWS), "Attack": LABELS, "Label": [1, 1, 1, 1, 0]}
    make_raw_frame(ROWS, extra=extra).to_csv(path, index=False)
    return path


def _key(overrides: dict, class_id: int) -> np.uint64:
    return row_keys(convert_raw(make_raw_frame([overrides])).processed, np.array([class_id]))[0]


def test_first_original_row_is_returned_with_the_duplicate_count(csv_path):
    wanted = np.array([_key({"OUT_BYTES": 5000}, XSS), _key(ROWS[1], DDOS)])

    scan = scan_raw_csv(csv_path, wanted)

    assert scan.raw["ICMP_TYPE"].tolist() == [111, 0]  # dòng gốc đầu tiên, giữ nguyên giá trị trước khi sửa
    assert scan.raw[DURATION].tolist() == [422, 4_294_000]
    assert scan.raw["L7_PROTO"].tolist() == [7.0, 7.178]
    assert scan.flow_count.tolist() == [2, 1]


def test_same_features_with_another_label_is_another_row(csv_path):
    scan = scan_raw_csv(csv_path, np.array([_key({"OUT_BYTES": 5000}, DDOS)]))

    assert scan.flow_count.tolist() == [1]


def test_whole_file_statistics_count_every_row(csv_path):
    scan = scan_raw_csv(csv_path, np.array([_key(ROWS[1], DDOS)]))

    assert scan.n_rows == 5
    assert scan.repaired_rows["icmp_type_non_icmp"] == 2
    assert scan.repaired_rows["flow_duration_wraparound"] == 1
    assert scan.repaired_rows["in_bytes_lower_bound"] == 0


def test_key_that_is_not_in_the_file_has_zero_count(csv_path):
    scan = scan_raw_csv(csv_path, np.array([_key({"OUT_BYTES": 1}, XSS)]))

    assert scan.flow_count.tolist() == [0]
    assert scan.raw.isna().all(axis=None)


def test_result_does_not_depend_on_the_block_size(tmp_path):
    rows = [{"OUT_BYTES": 5000 + i % 7, "ICMP_TYPE": i} for i in range(400)]
    path = tmp_path / "raw.csv"
    make_raw_frame(rows, extra={"Attack": ["xss"] * len(rows)}).to_csv(path, index=False)
    wanted = np.array([_key({"OUT_BYTES": 5000 + i}, XSS) for i in range(7)])

    whole, split = scan_raw_csv(path, wanted), scan_raw_csv(path, wanted, block_bytes=4096)

    pd.testing.assert_frame_equal(whole.raw, split.raw)
    assert split.raw["ICMP_TYPE"].tolist() == list(range(7))
    assert split.flow_count.tolist() == whole.flow_count.tolist() == [58, 57, 57, 57, 57, 57, 57]


def test_unknown_label_in_the_csv_is_an_error(tmp_path):
    path = tmp_path / "raw.csv"
    make_raw_frame(1, extra={"Attack": ["worm"]}).to_csv(path, index=False)

    with pytest.raises(ValueError, match="không thuộc 10 lớp"):
        scan_raw_csv(path, np.array([1], dtype=np.uint64))
