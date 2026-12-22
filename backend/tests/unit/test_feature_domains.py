"""Miền giá trị từ train (feature_domains.json) và cảnh báo giá trị lạ (docs/03 mục 4.4)."""

import json

import pytest

from app.services.catalog import CODE_FEATURES, FEATURE_NAMES, NUMERICAL_FEATURES
from app.services.data_files import DataStartupError
from app.services.feature_domains import FeatureDomains, load_feature_domains
from tests.raw_helpers import RAW_BASE_ROW


def _domains_payload() -> dict:
    codes = [{"value": 0, "label": None, "count": 5}, {"value": 2, "label": "SYN", "count": 3}]
    features = {name: {"kind": "code", "n_values": 2, "values": codes} for name in CODE_FEATURES} | {
        name: {"kind": "numerical", "min": 0.0, "p1": 1.0, "p50": 2.0, "p99": 3.0, "max": 4.0}
        for name in NUMERICAL_FEATURES
    }
    return {"source": "dataset.parquet (train)", "n_rows": 8, "features": features}


@pytest.fixture
def domains(tmp_path) -> FeatureDomains:
    path = tmp_path / "feature_domains.json"
    path.write_text(json.dumps(_domains_payload()), encoding="utf-8")
    return load_feature_domains(path)


def _flow(**overrides) -> dict[str, float]:
    return {name: overrides.get(name, 0) for name in FEATURE_NAMES}


def test_seen_values_produce_no_warning(domains):
    assert domains.unseen_value_warnings(_flow(CLIENT_TCP_FLAGS=2, L7_PROTO=2.0)) == []


def test_unseen_codes_are_named_in_warnings_in_feature_order(domains):
    warnings = domains.unseen_value_warnings(_flow(DNS_QUERY_TYPE=7, CLIENT_TCP_FLAGS=99, L7_PROTO=7.178))

    assert [w.split(" chưa từng")[0] for w in warnings] == [
        "L7_PROTO = 7.178",
        "CLIENT_TCP_FLAGS = 99",
        "DNS_QUERY_TYPE = 7",
    ]


def test_numerical_values_never_warn(domains):
    assert domains.unseen_value_warnings(_flow(IN_BYTES=10**9)) == []


def test_domain_lookup_by_feature(domains):
    assert domains.code_values("SERVER_TCP_FLAGS")[1] == {"value": 2, "label": "SYN", "count": 3}
    assert domains.numeric_range("IN_BYTES")["p99"] == 3.0
    assert domains.n_train_rows == 8


def test_missing_feature_in_file_is_rejected(tmp_path):
    payload = _domains_payload()
    del payload["features"]["DNS_TTL_ANSWER"]
    path = tmp_path / "feature_domains.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(DataStartupError, match="DNS_TTL_ANSWER"):
        load_feature_domains(path)


def test_missing_file_points_to_make_samples(tmp_path):
    with pytest.raises(DataStartupError, match="make samples"):
        load_feature_domains(tmp_path / "feature_domains.json")


def test_real_file_covers_the_whole_train_split(data_dir):
    real = load_feature_domains(data_dir / "feature_domains.json")

    assert real.n_train_rows == 622_857
    for name in CODE_FEATURES:
        assert sum(item["count"] for item in real.code_values(name)) == real.n_train_rows
    assert real.unseen_value_warnings(RAW_BASE_ROW) == []
    assert len(real.unseen_value_warnings({**RAW_BASE_ROW, "CLIENT_TCP_FLAGS": 255})) == 1
