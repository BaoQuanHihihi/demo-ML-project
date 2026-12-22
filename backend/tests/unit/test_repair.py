"""5 phép sửa nProbe (docs/03 mục 4.2): giá trị biên của từng phép, thứ tự và tính bất biến."""

import numpy as np
import pytest

from app.services.catalog import FEATURE_NAMES
from app.services.repair import HISTOGRAM_COLUMNS, RULE_BY_COLUMN, RepairRule, apply_repairs
from tests.raw_helpers import RAW_BASE_ROW


def _columns(**overrides) -> dict[str, np.ndarray]:
    row = {**RAW_BASE_ROW, **overrides}
    return {
        name: np.array([value], dtype=np.float64 if name == "L7_PROTO" else np.int64)
        for name, value in row.items()
    }


def repaired(**overrides) -> dict[str, float]:
    return {name: values[0].item() for name, values in apply_repairs(_columns(**overrides)).items()}


def changed(**overrides) -> dict[str, float]:
    before = {**RAW_BASE_ROW, **overrides}
    return {name: value for name, value in repaired(**overrides).items() if value != before[name]}


def test_plausible_flow_is_left_alone():
    assert changed() == {}


class TestFlowDuration:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (0, 0),
            (119_999, 119_999),
            (4_174_966, 4_174_966),  # ngay dưới ngưỡng WRAP − 120.000
            (4_174_967, 120_000),
            (4_294_474, 493),
            (4_294_967, 0),
            (4_294_968, 4_294_968),  # vượt WRAP: không phải giá trị tràn
        ],
    )
    def test_wrapped_values_are_mirrored(self, raw, expected):
        assert repaired(FLOW_DURATION_MILLISECONDS=raw)["FLOW_DURATION_MILLISECONDS"] == expected


class TestIcmpType:
    @pytest.mark.parametrize("protocol", [6, 17, 2, 44])
    def test_garbage_on_other_protocols_becomes_zero(self, protocol):
        assert repaired(PROTOCOL=protocol, ICMP_TYPE=32256)["ICMP_TYPE"] == 0

    @pytest.mark.parametrize("protocol", [1, 58])
    def test_kept_for_icmp_and_icmpv6(self, protocol):
        assert repaired(PROTOCOL=protocol, ICMP_TYPE=2048)["ICMP_TYPE"] == 2048


class TestThroughputOverflow:
    BYTES = 600_000  # × 8000 = 4,8 tỷ, vượt uint32
    WRAPPED = 600_000 * 8000 - 2**32

    def test_wrapped_value_is_restored_when_duration_is_zero(self):
        row = repaired(IN_BYTES=self.BYTES, DURATION_IN=0, SRC_TO_DST_AVG_THROUGHPUT=self.WRAPPED)

        assert row["SRC_TO_DST_AVG_THROUGHPUT"] == self.BYTES * 8000

    def test_direction_out_uses_its_own_bytes_and_duration(self):
        row = repaired(OUT_BYTES=self.BYTES, DURATION_OUT=0, DST_TO_SRC_AVG_THROUGHPUT=self.WRAPPED)

        assert row["DST_TO_SRC_AVG_THROUGHPUT"] == self.BYTES * 8000

    @pytest.mark.parametrize(
        "overrides",
        [
            {"DURATION_IN": 5},  # có thời lượng: không biết giá trị đúng
            {"SRC_TO_DST_AVG_THROUGHPUT": WRAPPED + 1},  # không khớp quy tắc tràn
            {"SRC_TO_DST_AVG_THROUGHPUT": 0},  # làm tròn xuống, không phải lỗi
        ],
    )
    def test_anything_else_is_kept(self, overrides):
        row = {
            "IN_BYTES": self.BYTES, "DURATION_IN": 0, "SRC_TO_DST_AVG_THROUGHPUT": self.WRAPPED, **overrides
        }  # fmt: skip

        assert "SRC_TO_DST_AVG_THROUGHPUT" not in changed(**row)

    def test_uses_original_in_bytes_not_the_raised_one(self):
        """Thông lượng tính từ IN_BYTES gốc, dù IN_BYTES sau đó bị nâng lên cận dưới."""
        row = repaired(
            IN_BYTES=self.BYTES, IN_PKTS=1_000_000, DURATION_IN=0, SRC_TO_DST_AVG_THROUGHPUT=self.WRAPPED
        )

        assert row["SRC_TO_DST_AVG_THROUGHPUT"] == self.BYTES * 8000
        assert row["IN_BYTES"] == 1_000_000 * 40


class TestInBytesLowerBound:
    def test_raised_to_packets_times_shortest_packet(self):
        assert repaired(IN_BYTES=10, IN_PKTS=14, SHORTEST_FLOW_PKT=52)["IN_BYTES"] == 14 * 52

    def test_shortest_packet_is_at_least_an_ip_header(self):
        assert repaired(IN_BYTES=10, IN_PKTS=14, SHORTEST_FLOW_PKT=0)["IN_BYTES"] == 14 * 20

    def test_value_at_the_bound_is_kept(self):
        assert changed(IN_BYTES=14 * 40) == {}


class TestPacketHistogram:
    def _bins(self, *values, **overrides) -> list[int]:
        row = repaired(**dict(zip(HISTOGRAM_COLUMNS, values, strict=True)), **overrides)
        return [row[name] for name in HISTOGRAM_COLUMNS]

    def test_sum_above_packet_count_is_scaled_down_to_it(self):
        # tổng 40 > 10 gói → sàn (5, 2, 1, 1, 0) = 9, phần dư 1 dồn vào bin lớn nhất
        assert self._bins(20, 10, 6, 4, 0, IN_PKTS=5, OUT_PKTS=5) == [6, 2, 1, 1, 0]

    def test_tie_gives_the_remainder_to_the_first_largest_bin(self):
        assert self._bins(5, 5, 5, 0, 0, IN_PKTS=2, OUT_PKTS=2) == [2, 1, 1, 0, 0]

    def test_sum_below_packet_count_is_valid(self):
        assert self._bins(1, 0, 0, 0, 0, IN_PKTS=5, OUT_PKTS=5) == [1, 0, 0, 0, 0]

    def test_no_packets_at_all_empties_the_histogram(self):
        assert self._bins(3, 2, 0, 0, 0, IN_PKTS=0, OUT_PKTS=0) == [0, 0, 0, 0, 0]

    def test_largest_accepted_counts_do_not_overflow(self):
        top = 2**31 - 1

        bins = self._bins(top, top, top, top, top, IN_PKTS=top, OUT_PKTS=top)

        assert sum(bins) == 2 * top and min(bins) >= 0


def test_input_columns_are_not_modified():
    columns = _columns(PROTOCOL=17, ICMP_TYPE=99, IN_BYTES=1, FLOW_DURATION_MILLISECONDS=4_294_000)
    before = {name: values.copy() for name, values in columns.items()}

    apply_repairs(columns)

    assert all(np.array_equal(columns[name], before[name]) for name in FEATURE_NAMES)


def test_empty_input_gives_empty_columns():
    empty = {name: values[:0] for name, values in _columns().items()}

    assert all(len(values) == 0 for values in apply_repairs(empty).values())


def test_every_rule_owns_its_columns():
    assert set(RULE_BY_COLUMN.values()) == set(RepairRule)
    assert set(RULE_BY_COLUMN) <= set(FEATURE_NAMES)
    assert len(RULE_BY_COLUMN) == 10
