"""raw_netflow: NetFlow gốc (33 cột) → 33 đặc trưng đã sửa lỗi nProbe (docs/03 mục 4). Không cần model."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES, INTEGER_FEATURES, MAX_VALUES
from app.services.raw_netflow import (
    MissingColumnsError,
    attack_class_ids,
    convert_raw,
    require_raw_columns,
)
from app.services.repair import RepairRule
from tests.raw_helpers import RAW_BASE_ROW, make_raw_frame, read_as_strings

DURATION = "FLOW_DURATION_MILLISECONDS"


def convert(rows=1, **kwargs):
    return convert_raw(make_raw_frame(rows, **kwargs))


def transforms_of(result, index: int = 0) -> dict:
    return {t.feature: t for t in result.transforms[index]}


def issues_of(result, index: int = 0) -> dict[str, str]:
    return {i.field: i.issue for i in result.rejected[index].issues}


# ------------------------------------------------------------------ cột


class TestColumns:
    def test_output_is_the_33_model_features_in_order_and_dtypes(self):
        result = convert(2)

        for frame in (result.raw, result.processed):
            assert tuple(frame.columns) == FEATURE_NAMES
            assert all(frame[c].dtype == np.int64 for c in INTEGER_FEATURES)
            assert frame["L7_PROTO"].dtype == np.float64
            assert frame.index.tolist() == [0, 1]

    def test_missing_columns_are_all_listed_in_model_order(self):
        with pytest.raises(MissingColumnsError) as info:
            convert(drop=["DNS_TTL_ANSWER", "PROTOCOL", "IN_BYTES"])

        assert info.value.missing == ("PROTOCOL", "IN_BYTES", "DNS_TTL_ANSWER")
        assert all(name in str(info.value) for name in info.value.missing)

    def test_missing_columns_are_checked_before_any_value(self):
        with pytest.raises(MissingColumnsError):
            convert([{"IN_BYTES": "abc"}], drop=["PROTOCOL"])

    def test_require_raw_columns_accepts_any_superset(self):
        require_raw_columns(["IPV4_SRC_ADDR", *reversed(FEATURE_NAMES), "Attack"])

        with pytest.raises(MissingColumnsError) as info:
            require_raw_columns(FEATURE_NAMES[1:])
        assert info.value.missing == ("PROTOCOL",)

    def test_extra_columns_of_the_original_csv_are_ignored(self):
        extra = {"IPV4_SRC_ADDR": ["192.168.1.1"], "L4_DST_PORT": [80], "Label": [1], "Attack": ["xss"]}

        with_extra, plain = convert(extra=extra), convert()

        pd.testing.assert_frame_equal(with_extra.processed, plain.processed)
        assert tuple(with_extra.raw.columns) == FEATURE_NAMES

    def test_input_column_order_does_not_matter(self):
        frame = make_raw_frame(3)

        shuffled = convert_raw(frame[list(reversed(frame.columns))])

        pd.testing.assert_frame_equal(shuffled.processed, convert_raw(frame).processed)

    def test_empty_frame_gives_empty_typed_output(self):
        result = convert_raw(make_raw_frame(0))

        assert (result.n_rows, result.n_valid, result.n_rejected) == (0, 0, 0)
        assert tuple(result.processed.columns) == FEATURE_NAMES


# ------------------------------------------------------------------ giá trị và trường bị đổi


class TestTransforms:
    def test_plausible_flow_reaches_the_model_unchanged(self):
        result = convert()

        assert result.processed.iloc[0].to_dict() == RAW_BASE_ROW
        assert result.transforms == ((),)

    @pytest.mark.parametrize("value", [7, "7", "7.0", 7.0, np.int64(7)])
    def test_l7_is_the_ndpi_number_itself_not_a_code(self, value):
        assert convert([{"L7_PROTO": value}]).processed["L7_PROTO"].tolist() == [7.0]

    def test_l7_decimals_are_kept_exactly(self):
        assert convert([{"L7_PROTO": "7.178"}]).processed["L7_PROTO"].tolist() == [7.178]

    def test_tcp_and_dns_fields_are_not_zeroed_for_other_protocols(self):
        """Khác bản demo cũ: ML-project-20261 không xóa cờ TCP của UDP hay TTL của luồng không phải DNS."""
        row = {"PROTOCOL": 17, "CLIENT_TCP_FLAGS": 27, "TCP_WIN_MAX_IN": 512, "DNS_TTL_ANSWER": 300}

        assert convert([row]).transforms == ((),)

    @pytest.mark.parametrize(
        ("overrides", "feature", "processed", "rule", "reason"),
        [
            ({DURATION: 4_294_474}, DURATION, 493, RepairRule.FLOW_DURATION_WRAPAROUND, "4,294,967 − x"),
            ({"ICMP_TYPE": 32256}, "ICMP_TYPE", 0, RepairRule.ICMP_TYPE_NON_ICMP, "PROTOCOL=6"),
            (
                {
                    "OUT_BYTES": 600_000,
                    "DURATION_OUT": 0,
                    "DST_TO_SRC_AVG_THROUGHPUT": 600_000 * 8000 - 2**32,
                },
                "DST_TO_SRC_AVG_THROUGHPUT",
                4_800_000_000,
                RepairRule.THROUGHPUT_UINT32_OVERFLOW,
                "OUT_BYTES × 8,000",
            ),
            ({"IN_BYTES": 10}, "IN_BYTES", 560, RepairRule.IN_BYTES_LOWER_BOUND, "14 gói"),
            (
                {"NUM_PKTS_UP_TO_128_BYTES": 28},
                "NUM_PKTS_UP_TO_128_BYTES",
                24,
                RepairRule.PACKET_HISTOGRAM_RESCALE,
                "IN_PKTS + OUT_PKTS = 28",
            ),
        ],
    )
    def test_each_repair_is_reported_with_values_and_reason(
        self, overrides, feature, processed, rule, reason
    ):
        transform = transforms_of(convert([overrides]))[feature]

        assert (transform.raw_value, transform.processed_value) == (overrides[feature], processed)
        assert transform.rule is rule
        assert reason in transform.reason

    def test_transforms_line_up_with_valid_rows(self):
        result = convert([{}, {"IN_BYTES": "x"}, {"ICMP_TYPE": 5}])

        assert result.row_numbers.tolist() == [0, 2]
        assert [[t.feature for t in row] for row in result.transforms] == [[], ["ICMP_TYPE"]]


# ------------------------------------------------------------------ validate


class TestValidation:
    @pytest.mark.parametrize("bad", ["abc", "", "nan", None, np.nan, "1,5"])
    @pytest.mark.parametrize("field", FEATURE_NAMES)
    def test_not_a_number_rejects_the_row(self, field, bad):
        result = convert([{field: bad}])

        assert result.n_valid == 0
        assert issues_of(result) == {field: "không phải số"}

    @pytest.mark.parametrize("bad", ["inf", "-inf", np.inf, -np.inf])
    def test_infinite_rejects_the_row(self, bad):
        assert issues_of(convert([{"IN_BYTES": bad}])) == {"IN_BYTES": "không hữu hạn"}

    @pytest.mark.parametrize("field", FEATURE_NAMES)
    def test_negative_rejects_the_row(self, field):
        assert issues_of(convert([{field: -1}])) == {field: "phải ≥ 0"}

    @pytest.mark.parametrize("field", INTEGER_FEATURES)
    def test_every_field_but_l7_must_be_an_integer(self, field):
        assert issues_of(convert([{field: 2.5}])) == {field: "phải là số nguyên"}

    @pytest.mark.parametrize("field", FEATURE_NAMES)
    def test_upper_bound_is_the_width_of_the_netflow_field(self, field):
        limit = MAX_VALUES[field]

        assert convert([{field: limit}]).n_rejected == 0
        assert issues_of(convert([{field: limit + 1}])) == {field: f"phải ≤ {limit}"}

    def test_every_problem_of_a_row_is_listed_in_model_order(self):
        result = convert([{"DNS_TTL_ANSWER": "x", "PROTOCOL": "tcp", "IN_BYTES": -1}])

        assert [i.field for i in result.rejected[0].issues] == ["PROTOCOL", "IN_BYTES", "DNS_TTL_ANSWER"]
        assert result.rejected[0].first.field == "PROTOCOL"

    def test_rejected_rows_keep_their_position_and_valid_rows_stay_aligned(self):
        rows = [{}, {"OUT_BYTES": "x"}, {"OUT_BYTES": 7}, {"PROTOCOL": 1.5}, {"OUT_BYTES": 9}]

        result = convert(rows)

        assert (result.n_rows, result.n_valid, result.n_rejected) == (5, 3, 2)
        assert result.row_numbers.tolist() == [0, 2, 4]
        assert [r.row for r in result.rejected] == [1, 3]
        assert result.processed["OUT_BYTES"].tolist() == [5042, 7, 9]
        assert len(result.raw) == len(result.transforms) == 3

    def test_strings_from_a_csv_are_parsed(self):
        csv = "\n".join([",".join(FEATURE_NAMES), ",".join(f" {RAW_BASE_ROW[c]} " for c in FEATURE_NAMES)])

        result = convert_raw(read_as_strings(csv))

        pd.testing.assert_frame_equal(result.processed, convert().processed)

    def test_row_issues_list_only_the_invalid_fields(self):
        """Hồi quy: pandas 3 biến None thành NaN trong cột chuỗi; NaN không được thành một `FieldIssue`."""
        rows = [{}, {"IN_BYTES": "abc"}, {"PROTOCOL": 500}, {"IN_BYTES": -1, "OUT_BYTES": "x"}]

        rejected = convert_raw(read_as_strings(make_raw_frame(rows).to_csv(index=False))).rejected

        assert [(r.row, [(i.field, i.issue) for i in r.issues]) for r in rejected] == [
            (1, [("IN_BYTES", "không phải số")]),
            (2, [("PROTOCOL", "phải ≤ 255")]),
            (3, [("IN_BYTES", "phải ≥ 0"), ("OUT_BYTES", "không phải số")]),
        ]


# ------------------------------------------------------------------ thuần, bất biến


class TestPurity:
    def test_input_frame_is_not_modified(self):
        frame = make_raw_frame([{"ICMP_TYPE": 9, DURATION: 4_294_000}, {"IN_BYTES": "x"}]).astype(str)
        before = frame.copy()

        convert_raw(frame)

        pd.testing.assert_frame_equal(frame, before)

    def test_result_and_its_parts_are_frozen(self):
        result = convert([{"ICMP_TYPE": 9}, {"IN_BYTES": "x"}])

        with pytest.raises(dataclasses.FrozenInstanceError):
            result.n_rows = 0
        with pytest.raises(dataclasses.FrozenInstanceError):
            result.transforms[0][0].processed_value = 0
        with pytest.raises(dataclasses.FrozenInstanceError):
            result.rejected[0].issues[0].issue = ""
        assert not result.row_numbers.flags.writeable


# ------------------------------------------------------------------ nhãn Attack


class TestAttackLabels:
    def test_original_csv_spelling_maps_to_model_class_ids(self):
        """CSV gốc ghi chữ thường (trừ Benign); giao diện hiện tên có hoa."""
        original = ["Benign", "scanning", "xss", "ddos", "password", "dos", "injection", "backdoor", "mitm",
                    "ransomware"]  # fmt: skip

        assert attack_class_ids(pd.Series(original)).tolist() == list(range(len(CLASS_NAMES)))

    @pytest.mark.parametrize("value", ["DDoS", "DDOS", " ddos "])
    def test_case_and_spaces_do_not_matter(self, value):
        assert attack_class_ids(pd.Series([value])).tolist() == [CLASS_NAMES.index("DDoS")]

    @pytest.mark.parametrize("value", ["foo", "", "normal", "d dos", None, np.nan, 3])
    def test_unknown_or_empty_label_is_missing(self, value):
        ids = attack_class_ids(pd.Series([value], dtype=object))

        assert ids.isna().all() and str(ids.dtype) == "Int64"
