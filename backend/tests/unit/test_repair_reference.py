"""Đối chiếu bản port `repair.py` với `src/repair.py` của ML-project-20261 (skip khi không có dự án đó)."""

import importlib.util
import sys

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import FEATURE_NAMES, INTEGER_FEATURES
from app.services.raw_netflow import repair_frame
from app.services.repair import RULE_BY_COLUMN, RepairRule

N_RANDOM_FLOWS = 20_000


@pytest.fixture(scope="module")
def original(ml_project):
    """Nạp `src/repair.py` gốc; `src.protocol` chỉ dùng cho kiểu lỗi nên cũng nạp từ dự án đó."""
    loaded = {}
    for name in ("protocol", "repair"):
        spec = importlib.util.spec_from_file_location(f"src.{name}", ml_project / "src" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        loaded[spec.name] = sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    yield loaded["src.repair"]
    for name in loaded:
        del sys.modules[name]


def _random_flows() -> pd.DataFrame:
    """Luồng ngẫu nhiên, cố ý dồn nhiều dòng vào vùng mà các phép sửa kích hoạt."""
    rng = np.random.default_rng(42)
    n = N_RANDOM_FLOWS
    frame = pd.DataFrame({name: rng.integers(0, 60, n) for name in INTEGER_FEATURES})
    big_bytes = rng.integers(500_000, 2_000_000, n)
    wrapped = rng.random(n) < 0.5
    return frame.assign(
        PROTOCOL=rng.choice([1, 2, 6, 17, 58], n),
        L7_PROTO=rng.choice([0.0, 7.0, 7.178, 91.126], n),
        FLOW_DURATION_MILLISECONDS=rng.choice([5, 4_174_966, 4_174_967, 4_294_900, 4_294_967, 4_294_968], n),
        IN_BYTES=np.where(wrapped, big_bytes, frame["IN_BYTES"]),
        DURATION_IN=rng.integers(0, 2, n),
        SRC_TO_DST_AVG_THROUGHPUT=np.where(wrapped, big_bytes * 8000 % 2**32, 16_000),
        OUT_BYTES=big_bytes,
        DURATION_OUT=rng.integers(0, 2, n),
        DST_TO_SRC_AVG_THROUGHPUT=big_bytes * 8000 % 2**32,
    )[list(FEATURE_NAMES)]


def test_rule_names_and_order_match(original):
    assert tuple(rule.value for rule in RepairRule) == original.REPAIR_NAMES


def test_every_value_matches_the_original_code(original):
    raw = _random_flows()
    expected = raw.copy()
    counts = original.apply_repairs(expected, original.REPAIR_NAMES)

    actual = repair_frame(raw)

    assert min(counts.values()) > 100, "dữ liệu ngẫu nhiên phải kích hoạt đủ 5 phép sửa"
    for name in FEATURE_NAMES:
        np.testing.assert_array_equal(actual[name].to_numpy(), expected[name].to_numpy(), err_msg=name)


def test_columns_without_a_rule_are_never_changed_by_the_original(original):
    raw = _random_flows()
    expected = raw.copy()
    original.apply_repairs(expected, original.REPAIR_NAMES)

    changed = {name for name in FEATURE_NAMES if (raw[name].to_numpy() != expected[name].to_numpy()).any()}

    assert changed == set(RULE_BY_COLUMN)


def test_catalog_and_repairs_match_protocol_yaml(ml_project):
    """33 đặc trưng = header CSV gốc trừ `drop_columns` và nhãn; cả 5 phép sửa đều đang bật."""
    raw_csv = ml_project / "data/raw/NF-ToN-IoT-v2.csv"
    if not raw_csv.is_file():
        pytest.skip("không có CSV gốc")
    protocol = (ml_project / "configs/protocol.yaml").read_text(encoding="utf-8")
    dropped = protocol.split("drop_columns:")[1].split("]")[0]
    header = raw_csv.open(encoding="utf-8").readline().strip().split(",")

    kept = tuple(name for name in header if name not in dropped.replace("[", " ").replace(",", " ").split())

    assert kept == (*FEATURE_NAMES, "Attack")
    assert all(f"- {rule.value}" in protocol for rule in RepairRule)
