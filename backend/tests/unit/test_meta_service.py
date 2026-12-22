"""`build_meta`: 33 đặc trưng, gợi ý giá trị cho mã / cờ, khoảng train cho số (docs/05 `/api/meta`)."""

import pytest

from app.services.catalog import CLASS_NAMES, CODE_FEATURES, FEATURE_NAMES, NUMERICAL_FEATURES
from app.services.meta_service import build_meta
from tests.fakes import fake_domains


@pytest.fixture(scope="module")
def meta():
    return build_meta("lightgbm-33", 139, fake_domains())


@pytest.fixture(scope="module")
def features(meta) -> dict:
    return {feature.name: feature for feature in meta.features}


def test_features_and_classes_follow_model_order(meta):
    assert [f.name for f in meta.features] == list(FEATURE_NAMES)
    assert [c.name for c in meta.classes] == list(CLASS_NAMES)
    assert [c.name for c in meta.classes if not c.is_attack] == ["Benign"]


def test_code_features_list_the_values_seen_in_train(features):
    flags = features["CLIENT_TCP_FLAGS"]

    assert (flags.kind, flags.range, flags.max_value) == ("code", None, 255)
    assert [(v.value, v.label, v.count) for v in flags.values] == [
        (0, "nhãn 0", 10),
        (2, "nhãn 2", 12),
        (27, "nhãn 27", 37),
    ]


def test_numerical_features_carry_train_range_and_limit(features):
    in_bytes = features["IN_BYTES"]

    assert (in_bytes.kind, in_bytes.values, in_bytes.max_value) == ("numerical", None, 2**32 - 1)
    assert in_bytes.range.p99 == 3.0


def test_kind_matches_the_catalog_groups(features):
    assert [n for n in FEATURE_NAMES if features[n].kind == "code"] == list(CODE_FEATURES)
    assert [n for n in FEATURE_NAMES if features[n].kind == "numerical"] == list(NUMERICAL_FEATURES)
