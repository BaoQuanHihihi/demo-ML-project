"""Test tự kiểm tra trước khi ghi (scripts/export_lib/checks.py): mỗi kiểu lệch phải bị bắt."""

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.raw_netflow import convert_raw
from export_lib.checks import (
    ConsistencyError,
    class_name_problems,
    confusion_problems,
    conversion_problems,
    feature_set_problems,
    matching_problems,
    metric_problems,
    raise_if_any,
    sample_file_problems,
    scan_problems,
)
from export_lib.frames import raw_csv_frame
from export_lib.raw_rows import RawScan
from tests.raw_helpers import make_raw_frame

RAW_LABELS = [CLASS_NAMES[0], *(name.lower() for name in CLASS_NAMES[1:])]


def _scan(n_rows=10, repaired=None, flow_count=(1, 2)) -> RawScan:
    return RawScan(n_rows, repaired or {"icmp_type_non_icmp": 4}, make_raw_frame(2), np.array(flow_count))


def test_raise_if_any_lists_every_problem():
    raise_if_any([])

    with pytest.raises(ConsistencyError) as info:
        raise_if_any(["lệch A", "lệch B"])
    assert info.value.problems == ["lệch A", "lệch B"]
    assert "lệch A" in str(info.value) and "lệch B" in str(info.value)


def test_class_order_ignores_case_only():
    assert class_name_problems(RAW_LABELS) == []
    assert class_name_problems(RAW_LABELS[::-1])


class TestScan:
    SUMMARY = {"rows_before_dedup": 10, "repairs": {"icmp_type_non_icmp": 4}}

    def test_matching_totals_pass(self):
        assert scan_problems(_scan(), self.SUMMARY) == []

    def test_row_count_and_repair_count_differences_are_reported(self):
        problems = scan_problems(_scan(n_rows=9, repaired={"icmp_type_non_icmp": 3}), self.SUMMARY)

        assert len(problems) == 2
        assert "9" in problems[0] and "icmp_type_non_icmp" in problems[1]

    def test_repair_unknown_to_the_backend_is_reported(self):
        summary = {**self.SUMMARY, "repairs": {"phep_sua_moi": 1}}

        assert "phep_sua_moi" in scan_problems(_scan(), summary)[0]

    def test_rows_must_be_found_with_the_same_duplicate_count(self):
        assert matching_problems(_scan(), np.array([1, 2])) == []
        assert "1 dòng" in matching_problems(_scan(), np.array([1, 3]))[0]
        assert "không tìm được" in matching_problems(_scan(flow_count=(0, 2)), np.array([1, 2]))[0]


class TestConversion:
    RAW = make_raw_frame([{"ICMP_TYPE": 9}, {}])

    def test_repaired_values_equal_to_the_dataset_pass(self):
        assert conversion_problems("x", self.RAW, make_raw_frame(2)) == []

    def test_wrong_column_is_named_with_the_number_of_rows(self):
        expected = make_raw_frame([{"OUT_PKTS": 15}, {}])

        assert conversion_problems("x", self.RAW, expected) == ["x: OUT_PKTS lệch ở 1 dòng"]

    def test_rows_rejected_by_the_backend_are_reported(self):
        (problem,) = conversion_problems("x", make_raw_frame([{"IN_PKTS": -1}, {}]), make_raw_frame(2))

        assert "IN_PKTS phải ≥ 0" in problem


def test_confusion_matrix_must_match_cell_by_cell():
    assert confusion_problems(np.eye(2), [[1, 0], [0, 1]]) == []
    assert "2 ô" in confusion_problems(np.eye(2), [[0, 1], [0, 1]])[0]


def test_reported_macro_f1_must_follow_from_the_confusion_matrix():
    def runs(macro_f1):
        seed = {"confusion_matrix": [[1, 0], [0, 1]], "macro_f1": macro_f1}
        return {"lgbm_full": {"metrics": {"per_seed": {"0": seed}}}}

    assert metric_problems(runs(1.0)) == []
    assert "lgbm_full seed 0" in metric_problems(runs(0.9))[0]


class TestFeatureSets:
    def _report(self, top=FEATURE_NAMES[:8], gain=FEATURE_NAMES) -> dict:
        return {
            "shap_ranking": [{"feature": name} for name in FEATURE_NAMES],
            "gain_importance": [{"feature": name} for name in gain],
            "comparison": {"top_features": list(top)},
        }

    def test_consistent_report_passes(self):
        assert feature_set_problems(self._report()) == []

    def test_missing_feature_and_wrong_top_set_are_reported(self):
        problems = feature_set_problems(self._report(top=FEATURE_NAMES[1:9], gain=FEATURE_NAMES[1:]))

        assert len(problems) == 2
        assert "gain_importance" in problems[0] and "top-8" in problems[1]


class TestSampleFile:
    @pytest.fixture
    def test_samples(self) -> pd.DataFrame:
        raw = make_raw_frame([{"ICMP_TYPE": 9, "L7_PROTO": 5.203}, {"OUT_BYTES": 7}])
        assert convert_raw(raw).n_rejected == 0
        return raw.assign(row_id=[4, 9], target=[2, 0], flow_count=1, pred=[2, 0])

    @pytest.fixture
    def sample(self, test_samples) -> pd.DataFrame:
        return raw_csv_frame(test_samples, np.array([1, 0]), RAW_LABELS)

    def test_file_read_back_as_text_matches(self, sample, test_samples):
        assert sample_file_problems("s", sample, test_samples) == []

    @pytest.mark.parametrize(
        ("column", "value"), [("Attack", "ddos"), ("Label", 5), ("OUT_BYTES", 8), ("L7_PROTO", 5.2)]
    )
    def test_any_altered_column_is_caught(self, sample, test_samples, column, value):
        problems = sample_file_problems("s", sample.assign(**{column: value}), test_samples)

        assert any(column in problem for problem in problems)
