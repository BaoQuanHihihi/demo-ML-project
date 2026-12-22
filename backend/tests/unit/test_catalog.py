"""Hằng số đặc trưng / lớp phải khớp đặc tả, schema và frontend."""

import re
import typing
from pathlib import Path

from app.schemas.common import ClassName
from app.schemas.flow import ProcessedFeatures, RawFlowFeatures
from app.services.catalog import (
    CLASS_COLORS,
    CLASS_NAMES,
    CODE_FEATURES,
    FEATURE_DESCRIPTIONS,
    FEATURE_NAMES,
    INTEGER_FEATURES,
    MAX_VALUES,
    NUMERICAL_FEATURES,
)
from app.services.repair import DURATION_WRAP_MS, ICMP_PROTOCOLS, MAX_FLOW_LIFETIME_MS

FRONTEND_SRC = Path(__file__).resolve().parents[3] / "frontend/src"
FRONTEND_COLORS = FRONTEND_SRC / "lib/classColors.ts"
FRONTEND_REPAIR_NOTE = FRONTEND_SRC / "features/predict/repairNote.ts"


def test_there_are_33_distinct_features():
    assert len(FEATURE_NAMES) == len(set(FEATURE_NAMES)) == 33


def test_code_and_numerical_features_partition_the_33():
    assert len(CODE_FEATURES) == 8 and len(NUMERICAL_FEATURES) == 25
    assert set(CODE_FEATURES) | set(NUMERICAL_FEATURES) == set(FEATURE_NAMES)
    assert not set(CODE_FEATURES) & set(NUMERICAL_FEATURES)


def test_l7_proto_is_the_only_non_integer_feature():
    assert set(FEATURE_NAMES) - set(INTEGER_FEATURES) == {"L7_PROTO"}


def test_upper_bounds_follow_the_netflow_field_width():
    assert tuple(MAX_VALUES) == FEATURE_NAMES
    assert MAX_VALUES["PROTOCOL"] == MAX_VALUES["MAX_TTL"] == 255
    assert MAX_VALUES["TCP_WIN_MAX_IN"] == MAX_VALUES["ICMP_TYPE"] == 65_535
    assert MAX_VALUES["IN_PKTS"] == 2**31 - 1
    assert MAX_VALUES["IN_BYTES"] == MAX_VALUES["SRC_TO_DST_AVG_THROUGHPUT"] == 2**32 - 1


def test_every_feature_has_a_description_in_order():
    assert tuple(FEATURE_DESCRIPTIONS) == FEATURE_NAMES
    assert all(text.strip() for text in FEATURE_DESCRIPTIONS.values())


def test_schema_class_literal_matches_catalog():
    assert typing.get_args(ClassName) == CLASS_NAMES


def test_raw_and_processed_schemas_follow_model_feature_order():
    assert tuple(RawFlowFeatures.model_fields) == FEATURE_NAMES
    assert tuple(ProcessedFeatures.model_fields) == FEATURE_NAMES


def test_class_colors_match_frontend_class_colors():
    source = FRONTEND_COLORS.read_text(encoding="utf-8")
    frontend = dict(re.findall(r"^\s+(\w+): '(#[0-9a-fA-F]{6})',$", source, flags=re.MULTILINE))

    assert frontend == dict(CLASS_COLORS)
    assert tuple(CLASS_COLORS) == CLASS_NAMES


def test_frontend_repair_notes_use_the_same_constants():
    source = FRONTEND_REPAIR_NOTE.read_text(encoding="utf-8").replace("_", "")
    names = ("DURATIONWRAPMS", "MAXFLOWLIFETIMEMS")
    duration = [int(re.search(rf"{name} = (\d+)", source)[1]) for name in names]
    icmp = re.search(r"ICMPPROTOCOLS[^=]*= \[([\d, ]+)\]", source)[1]

    assert duration == [DURATION_WRAP_MS, MAX_FLOW_LIFETIME_MS]
    assert tuple(int(value) for value in icmp.split(",")) == ICMP_PROTOCOLS
