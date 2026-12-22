"""Dựng dòng NetFlow gốc (33 cột bắt buộc) nhỏ cho test, không cần model."""

import io
from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

from app.services.catalog import FEATURE_NAMES

RAW_BASE_ROW: dict[str, Any] = {  # một luồng TCP (HTTP) hợp lý: đi qua cả 5 phép sửa mà không đổi giá trị nào
    "PROTOCOL": 6, "L7_PROTO": 7.0, "IN_BYTES": 1357, "IN_PKTS": 14, "OUT_BYTES": 5042, "OUT_PKTS": 14,
    "TCP_FLAGS": 27, "CLIENT_TCP_FLAGS": 27, "SERVER_TCP_FLAGS": 26,
    "FLOW_DURATION_MILLISECONDS": 422, "DURATION_IN": 400, "DURATION_OUT": 410, "MIN_TTL": 64, "MAX_TTL": 64,
    "LONGEST_FLOW_PKT": 1500, "SHORTEST_FLOW_PKT": 40,
    "RETRANSMITTED_IN_BYTES": 0, "RETRANSMITTED_IN_PKTS": 0,
    "RETRANSMITTED_OUT_BYTES": 104, "RETRANSMITTED_OUT_PKTS": 2,
    "SRC_TO_DST_AVG_THROUGHPUT": 56000, "DST_TO_SRC_AVG_THROUGHPUT": 224000,
    "NUM_PKTS_UP_TO_128_BYTES": 20, "NUM_PKTS_128_TO_256_BYTES": 1, "NUM_PKTS_256_TO_512_BYTES": 2,
    "NUM_PKTS_512_TO_1024_BYTES": 1, "NUM_PKTS_1024_TO_1514_BYTES": 4,
    "TCP_WIN_MAX_IN": 29200, "TCP_WIN_MAX_OUT": 65535,
    "ICMP_TYPE": 0, "DNS_QUERY_TYPE": 0, "DNS_TTL_ANSWER": 0, "FTP_COMMAND_RET_CODE": 0,
}  # fmt: skip

assert tuple(RAW_BASE_ROW) == FEATURE_NAMES


def make_raw_frame(
    rows: Sequence[Mapping[str, Any]] | int = 1,
    *,
    drop: Sequence[str] = (),
    extra: Mapping[str, Sequence[Any]] | None = None,
) -> pd.DataFrame:
    """`rows`: số dòng (RAW_BASE_ROW lặp lại) hoặc danh sách ghi đè từng dòng; `extra`: cột thêm theo cột."""
    overrides = [{} for _ in range(rows)] if isinstance(rows, int) else list(rows)
    frame = pd.DataFrame(
        [{**RAW_BASE_ROW, **override} for override in overrides], columns=list(FEATURE_NAMES)
    )
    extras = {name: list(values) for name, values in (extra or {}).items()}
    return frame.assign(**extras).drop(columns=list(drop))


def make_raw_csv(rows: Sequence[Mapping[str, Any]] | int = 1, **kwargs: Any) -> bytes:
    buffer = io.StringIO()
    make_raw_frame(rows, **kwargs).to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


def read_as_strings(raw_csv: bytes | str) -> pd.DataFrame:
    """Đọc CSV như backend: mọi ô là chuỗi (không suy kiểu), ô trống là ""."""
    text = raw_csv.decode("utf-8") if isinstance(raw_csv, bytes) else raw_csv
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
