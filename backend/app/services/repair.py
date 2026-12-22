"""5 phép sửa giá trị lỗi của nProbe, giống `src/repair.py` của ML-project-20261 (docs/03 mục 4.2).

Mô hình được huấn luyện trên dữ liệu đã sửa, nên luồng raw phải đi qua đúng các phép này, đúng thứ tự này.
Khác bản gốc ở chỗ hàm thuần: nhận các cột int64, trả cột mới, không sửa đầu vào.
`tests/unit/test_repair_reference.py` chạy thẳng `src/repair.py` để đối chiếu (khi máy có ML-project-20261).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

import numpy as np

type Columns = Mapping[str, np.ndarray]

UINT32_WRAP = 2**32
DURATION_WRAP_MS = 4_294_967  # 2³² / 1000, làm tròn xuống
MAX_FLOW_LIFETIME_MS = 120_000  # nProbe ngắt luồng sau 2 phút nên giá trị tràn luôn ≥ WRAP − 120.000
ICMP_PROTOCOLS = (1, 58)  # ICMP, ICMPv6
THROUGHPUT_STEP_BPS = 8_000  # 1 byte/ms; thời lượng = 0 thì nProbe ghi bytes × 8000
MIN_IP_PACKET_BYTES = 20  # header IPv4 tối thiểu

DURATION_COLUMN = "FLOW_DURATION_MILLISECONDS"
HISTOGRAM_COLUMNS = (
    "NUM_PKTS_UP_TO_128_BYTES",
    "NUM_PKTS_128_TO_256_BYTES",
    "NUM_PKTS_256_TO_512_BYTES",
    "NUM_PKTS_512_TO_1024_BYTES",
    "NUM_PKTS_1024_TO_1514_BYTES",
)
THROUGHPUT_DIRECTIONS = (
    ("IN_BYTES", "DURATION_IN", "SRC_TO_DST_AVG_THROUGHPUT"),
    ("OUT_BYTES", "DURATION_OUT", "DST_TO_SRC_AVG_THROUGHPUT"),
)


class RepairRule(StrEnum):
    """Tên phép sửa, trùng khóa `repairs` trong `configs/protocol.yaml` của ML-project-20261."""

    FLOW_DURATION_WRAPAROUND = "flow_duration_wraparound"
    ICMP_TYPE_NON_ICMP = "icmp_type_non_icmp"
    THROUGHPUT_UINT32_OVERFLOW = "throughput_uint32_overflow"
    IN_BYTES_LOWER_BOUND = "in_bytes_lower_bound"
    PACKET_HISTOGRAM_RESCALE = "packet_histogram_rescale"


def _flow_duration_wraparound(columns: Columns) -> Columns:
    """Thời lượng âm bị tràn uint32: đảo lại bằng 4.294.967 − x."""
    x = columns[DURATION_COLUMN]
    wrapped = (x >= DURATION_WRAP_MS - MAX_FLOW_LIFETIME_MS) & (x <= DURATION_WRAP_MS)
    return {DURATION_COLUMN: np.where(wrapped, DURATION_WRAP_MS - x, x)}


def _icmp_type_non_icmp(columns: Columns) -> Columns:
    """ICMP_TYPE chỉ có nghĩa với ICMP / ICMPv6; ở luồng khác nProbe ghi rác → 0."""
    is_icmp = np.isin(columns["PROTOCOL"], ICMP_PROTOCOLS)
    return {"ICMP_TYPE": np.where(is_icmp, columns["ICMP_TYPE"], 0)}


def _throughput_uint32_overflow(columns: Columns) -> Columns:
    """Thời lượng = 0 và thông lượng đúng bằng (bytes × 8000) mod 2³² → trả lại bytes × 8000.

    Giá trị không tràn luôn là bội của 8000. Tràn khi thời lượng > 0 thì không biết giá trị đúng, giữ nguyên.
    """
    repaired = {}
    for bytes_column, duration_column, throughput_column in THROUGHPUT_DIRECTIONS:
        throughput = columns[throughput_column]
        expected = columns[bytes_column] * THROUGHPUT_STEP_BPS
        overflow = (
            (throughput % THROUGHPUT_STEP_BPS != 0)
            & (columns[duration_column] == 0)
            & (expected % UINT32_WRAP == throughput)
        )
        repaired[throughput_column] = np.where(overflow, expected, throughput)
    return repaired


def _in_bytes_lower_bound(columns: Columns) -> Columns:
    """IN_BYTES không thể nhỏ hơn IN_PKTS × max(SHORTEST_FLOW_PKT, 20): nâng lên cận dưới này."""
    lower = columns["IN_PKTS"] * np.maximum(columns["SHORTEST_FLOW_PKT"], MIN_IP_PACKET_BYTES)
    return {"IN_BYTES": np.maximum(columns["IN_BYTES"], lower)}


def _packet_histogram_rescale(columns: Columns) -> Columns:
    """Tổng 5 bin NUM_PKTS_* vượt IN_PKTS + OUT_PKTS → co tỷ lệ về đúng tổng số gói.

    Làm tròn xuống từng bin rồi dồn phần dư vào bin lớn nhất (bin đầu khi hòa).
    """
    histogram = np.stack([columns[name] for name in HISTOGRAM_COLUMNS], axis=1)
    total = columns["IN_PKTS"] + columns["OUT_PKTS"]
    over = histogram.sum(axis=1) > total
    bins, target = histogram[over], total[over]
    floored = bins * target[:, None] // bins.sum(axis=1)[:, None]
    is_largest = np.arange(len(HISTOGRAM_COLUMNS)) == bins.argmax(axis=1)[:, None]
    rescaled = floored + is_largest * (target - floored.sum(axis=1))[:, None]
    result = histogram.copy()
    result[over] = rescaled
    return {name: result[:, i] for i, name in enumerate(HISTOGRAM_COLUMNS)}


@dataclass(frozen=True, slots=True)
class _Repair:
    rule: RepairRule
    columns: tuple[str, ...]  # các cột phép sửa này có thể đổi
    apply: Callable[[Columns], Columns]


# Thứ tự cố định: thông lượng phải tính từ IN_BYTES gốc nên đứng trước phép nâng IN_BYTES.
_REPAIRS = (
    _Repair(RepairRule.FLOW_DURATION_WRAPAROUND, (DURATION_COLUMN,), _flow_duration_wraparound),
    _Repair(RepairRule.ICMP_TYPE_NON_ICMP, ("ICMP_TYPE",), _icmp_type_non_icmp),
    _Repair(
        RepairRule.THROUGHPUT_UINT32_OVERFLOW,
        tuple(throughput for _, _, throughput in THROUGHPUT_DIRECTIONS),
        _throughput_uint32_overflow,
    ),
    _Repair(RepairRule.IN_BYTES_LOWER_BOUND, ("IN_BYTES",), _in_bytes_lower_bound),
    _Repair(RepairRule.PACKET_HISTOGRAM_RESCALE, HISTOGRAM_COLUMNS, _packet_histogram_rescale),
)

# Mỗi cột chỉ do một phép sửa đổi giá trị, nên cột đổi là biết ngay phép nào.
RULE_BY_COLUMN: Mapping[str, RepairRule] = MappingProxyType(
    {column: repair.rule for repair in _REPAIRS for column in repair.columns}
)


def apply_repairs(columns: Columns) -> dict[str, np.ndarray]:
    """Áp cả 5 phép sửa theo thứ tự; trả bộ cột mới, cột không bị phép nào đụng tới giữ nguyên."""
    current = dict(columns)
    for repair in _REPAIRS:
        current = {**current, **repair.apply(current)}
    return current
