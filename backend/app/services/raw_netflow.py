"""NetFlow gốc NF-ToN-IoT-v2 (33 cột) → 33 đặc trưng đưa vào model (docs/03 mục 4).

Mọi hàm đều thuần: không sửa DataFrame đầu vào, trả đối tượng đóng băng. `convert_raw` làm theo thứ tự:
1. Thiếu cột bắt buộc → `MissingColumnsError` liệt kê đủ, trước mọi xử lý khác. Cột thừa bị bỏ qua.
2. Đọc số từng ô (chuỗi CSV hoặc số). Ô lỗi chỉ loại dòng chứa nó; `RowIssues` kể đủ mọi trường lỗi.
3. Áp 5 phép sửa nProbe (`repair.apply_repairs`) trên các dòng hợp lệ.
4. Mỗi trường bị đổi giá trị → một `Transform`, để giao diện nói rõ model nhìn thấy gì.

L7_PROTO giữ nguyên số thập phân nDPI (7.178), không mã hóa; 32 cột còn lại là số nguyên.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES, INTEGER_FEATURES, MAX_VALUES
from app.services.repair import (
    DURATION_WRAP_MS,
    MIN_IP_PACKET_BYTES,
    RULE_BY_COLUMN,
    THROUGHPUT_DIRECTIONS,
    THROUGHPUT_STEP_BPS,
    RepairRule,
    apply_repairs,
)

ISSUE_NOT_NUMBER = "không phải số"
ISSUE_NOT_FINITE = "không hữu hạn"
ISSUE_NEGATIVE = "phải ≥ 0"
ISSUE_NOT_INTEGER = "phải là số nguyên"

_REASONS = MappingProxyType(
    {
        RepairRule.FLOW_DURATION_WRAPAROUND: f"thời lượng tràn uint32: {DURATION_WRAP_MS:,} − x",
        RepairRule.ICMP_TYPE_NON_ICMP: "PROTOCOL={PROTOCOL}, không phải ICMP / ICMPv6",
        RepairRule.THROUGHPUT_UINT32_OVERFLOW: (
            f"tràn uint32 khi thời lượng = 0: {{bytes_column}} × {THROUGHPUT_STEP_BPS:,}"
        ),
        RepairRule.IN_BYTES_LOWER_BOUND: (
            "nhỏ hơn cận dưới: {IN_PKTS} gói × "
            f"max(SHORTEST_FLOW_PKT={{SHORTEST_FLOW_PKT}}, {MIN_IP_PACKET_BYTES}) byte"
        ),
        RepairRule.PACKET_HISTOGRAM_RESCALE: (
            "tổng 5 cột NUM_PKTS_* vượt IN_PKTS + OUT_PKTS = {total_packets}: co về đúng tổng số gói"
        ),
    }
)
_BYTES_COLUMN = MappingProxyType(
    {throughput: bytes_column for bytes_column, _, throughput in THROUGHPUT_DIRECTIONS}
)
_CLASS_IDS = MappingProxyType({name.lower(): i for i, name in enumerate(CLASS_NAMES)})


class MissingColumnsError(ValueError):
    """Thiếu cột bắt buộc; `missing` theo thứ tự FEATURE_NAMES."""

    def __init__(self, missing: Sequence[str]) -> None:
        self.missing = tuple(missing)
        super().__init__(f"Thiếu {len(self.missing)} cột bắt buộc: {', '.join(self.missing)}")


@dataclass(frozen=True, slots=True)
class Transform:
    """Một trường bị đổi khi tiền xử lý: `raw_value` (như CSV gốc) → `processed_value` (đưa vào model)."""

    feature: str
    raw_value: int | float
    processed_value: int | float
    rule: RepairRule
    reason: str


@dataclass(frozen=True, slots=True)
class FieldIssue:
    field: str
    issue: str


@dataclass(frozen=True, slots=True)
class RowIssues:
    row: int  # vị trí dòng trong đầu vào, tính từ 0
    issues: tuple[FieldIssue, ...]  # mọi trường lỗi của dòng, theo thứ tự FEATURE_NAMES

    @property
    def first(self) -> FieldIssue:
        return self.issues[0]


@dataclass(frozen=True, eq=False)
class RawConversion:
    """Kết quả `convert_raw`; `raw`, `processed`, `transforms` song song theo dòng hợp lệ.

    `raw` và `processed` cùng 33 cột theo thứ tự model: số nguyên int64, riêng L7_PROTO float64.
    """

    n_rows: int
    row_numbers: np.ndarray  # vị trí gốc (từ 0) của các dòng hợp lệ; chỉ đọc
    raw: pd.DataFrame
    processed: pd.DataFrame
    transforms: tuple[tuple[Transform, ...], ...]
    rejected: tuple[RowIssues, ...]  # mọi dòng lỗi, theo thứ tự dòng

    @property
    def n_valid(self) -> int:
        return len(self.row_numbers)

    @property
    def n_rejected(self) -> int:
        return len(self.rejected)


# ------------------------------------------------------------------ API


def require_raw_columns(columns: Iterable[object]) -> None:
    present = {str(name) for name in columns}
    missing = [name for name in FEATURE_NAMES if name not in present]
    if missing:
        raise MissingColumnsError(missing)


def convert_raw(frame: pd.DataFrame) -> RawConversion:
    """Kiểm tra từng dòng raw rồi áp 5 phép sửa cho các dòng hợp lệ."""
    require_raw_columns(frame.columns)
    numbers = _read_numbers(frame)
    issues = _issue_table(numbers)
    valid = issues.isna().all(axis=1).to_numpy()
    raw = _typed(numbers.loc[valid])
    processed = repair_frame(raw)
    row_numbers = np.flatnonzero(valid)
    row_numbers.flags.writeable = False
    return RawConversion(
        n_rows=len(frame),
        row_numbers=row_numbers,
        raw=raw,
        processed=processed,
        transforms=_transforms(raw, processed),
        rejected=_rejected(issues),
    )


def repair_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Áp 5 phép sửa lên bảng raw đã đúng kiểu (33 cột FEATURE_NAMES, số nguyên int64)."""
    repaired = apply_repairs({name: raw[name].to_numpy() for name in FEATURE_NAMES})
    return pd.DataFrame(repaired, index=raw.index, columns=list(FEATURE_NAMES))


def attack_class_ids(values: pd.Series) -> pd.Series:
    """Id lớp (thứ tự model) của nhãn `Attack`: bỏ khoảng trắng hai đầu, không phân biệt hoa thường.

    CSV gốc ghi nhãn chữ thường (`ddos`), giao diện hiện `DDoS`. Nhãn không hợp lệ → <NA> (kiểu Int64).
    """
    ids = [_CLASS_IDS.get(str(value).strip().lower()) for value in values]
    return pd.Series(ids, index=values.index, dtype="Int64")


# ------------------------------------------------------------------ đọc và kiểm tra


def _read_numbers(frame: pd.DataFrame) -> pd.DataFrame:
    """33 cột float64, index 0..n−1; ô không đọc được thành số → NaN; −0.0 → 0.0."""
    columns = {
        name: pd.to_numeric(frame[name], errors="coerce").to_numpy(np.float64, na_value=np.nan) + 0.0
        for name in FEATURE_NAMES
    }
    return pd.DataFrame(columns, index=pd.RangeIndex(len(frame)))


def _checks(name: str, x: np.ndarray) -> list[tuple[np.ndarray, str]]:
    """Các điều kiện lỗi của một cột theo thứ tự ưu tiên (ô vi phạm nhiều điều kiện → báo điều kiện đầu)."""
    limit = MAX_VALUES[name]
    checks = [(np.isnan(x), ISSUE_NOT_NUMBER), (np.isinf(x), ISSUE_NOT_FINITE), (x < 0, ISSUE_NEGATIVE)]
    if name in INTEGER_FEATURES:
        checks.append((x != np.floor(x), ISSUE_NOT_INTEGER))
    return [*checks, (x > limit, f"phải ≤ {limit}")]


def _first_issue(checks: list[tuple[np.ndarray, str]], n_rows: int) -> np.ndarray:
    issues = np.full(n_rows, None, dtype=object)
    for bad, text in reversed(checks):  # gán ngược để điều kiện đứng trước thắng
        issues[bad] = text
    return issues


def _issue_table(numbers: pd.DataFrame) -> pd.DataFrame:
    """Lỗi của từng ô (`None` = hợp lệ): n × 33, cột theo thứ tự FEATURE_NAMES."""
    return pd.DataFrame(
        {name: _first_issue(_checks(name, numbers[name].to_numpy()), len(numbers)) for name in FEATURE_NAMES},
        index=numbers.index,
    )


def _typed(numbers: pd.DataFrame) -> pd.DataFrame:
    """Giá trị của dòng hợp lệ: số nguyên → int64, L7_PROTO float64; index 0..n_valid−1."""
    return numbers.reset_index(drop=True).astype({name: np.int64 for name in INTEGER_FEATURES})


def _rejected(issues: pd.DataFrame) -> tuple[RowIssues, ...]:
    # pandas ≥ 3 suy cột toàn chuỗi/None thành dtype `str` và đổi None → NaN (NaN là truthy): chỉ nhận chuỗi.
    bad = issues[issues.notna().any(axis=1)]
    names = tuple(issues.columns)
    return tuple(
        RowIssues(
            row=int(row),
            issues=tuple(
                FieldIssue(name, text)
                for name, text in zip(names, cells, strict=True)
                if isinstance(text, str)
            ),
        )
        for row, cells in zip(bad.index, bad.to_numpy(), strict=True)
    )


# ------------------------------------------------------------------ ghi lại trường bị đổi


def _transforms(raw: pd.DataFrame, processed: pd.DataFrame) -> tuple[tuple[Transform, ...], ...]:
    per_row: list[list[Transform]] = [[] for _ in range(len(raw))]
    columns = {name: raw[name].to_numpy() for name in FEATURE_NAMES}
    for name in FEATURE_NAMES:
        if name not in RULE_BY_COLUMN:
            continue
        rule = RULE_BY_COLUMN[name]
        before, after = columns[name], processed[name].to_numpy()
        for i in np.flatnonzero(before != after):
            reason = _reason(rule, name, columns, i)
            per_row[i].append(Transform(name, before[i].item(), after[i].item(), rule, reason))
    return tuple(tuple(row) for row in per_row)


def _reason(rule: RepairRule, column: str, columns: Mapping[str, np.ndarray], i: int) -> str:
    return _REASONS[rule].format(
        PROTOCOL=columns["PROTOCOL"][i],
        IN_PKTS=columns["IN_PKTS"][i],
        SHORTEST_FLOW_PKT=columns["SHORTEST_FLOW_PKT"][i],
        total_packets=columns["IN_PKTS"][i] + columns["OUT_PKTS"][i],
        bytes_column=_BYTES_COLUMN.get(column, ""),
    )
