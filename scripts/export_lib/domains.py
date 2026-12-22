"""Miền giá trị của 33 đặc trưng trên phần train → feature_domains.json (docs/03 mục 4.4, 5)."""

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from app.services.catalog import CODE_FEATURES, FEATURE_NAMES, L7_COLUMN
from export_lib.raw_rows import canonical

Labeler = Callable[[int], str | None]

# Bit cờ TCP theo thứ tự trên gói tin (RFC 793 / 3168)
TCP_FLAG_BITS = ((1, "FIN"), (2, "SYN"), (4, "RST"), (8, "PSH"), (16, "ACK"), (32, "URG"), (64, "ECE"),
                 (128, "CWR"))  # fmt: skip
TCP_FLAG_MASK = 0xFF

PROTOCOL_LABELS = {1: "ICMP", 2: "IGMP", 6: "TCP", 17: "UDP", 44: "IPv6-Frag", 58: "ICMPv6"}

# Loại bản ghi DNS (IANA): đủ các giá trị có trong train, cộng vài loại phổ biến
DNS_QUERY_TYPE_LABELS = {
    0: "Không phải DNS", 1: "A", 2: "NS", 5: "CNAME", 6: "SOA", 12: "PTR", 15: "MX", 16: "TXT", 28: "AAAA",
    33: "SRV", 43: "DS", 48: "DNSKEY", 252: "AXFR", 255: "ANY",
}  # fmt: skip

ICMP_CODE_BASE = 256
FTP_NONE_LABEL = "Không phải FTP"

PERCENTILES = (("p1", 1), ("p50", 50), ("p99", 99))


def tcp_flags_label(value: int) -> str:
    """OR các cờ TCP → `SYN|ACK`; bit ngoài 8 cờ chuẩn ghi dạng hex."""
    names = [name for bit, name in TCP_FLAG_BITS if value & bit]
    if value & ~TCP_FLAG_MASK:
        names.append(hex(value & ~TCP_FLAG_MASK))
    return "|".join(names) if names else "Không có cờ"


def icmp_type_label(value: int) -> str:
    """nProbe ghi ICMP_TYPE = loại × 256 + mã; 0 là luồng không phải ICMP (hoặc echo reply)."""
    if value == 0:
        return "Không có / echo reply"
    icmp_type, code = divmod(value, ICMP_CODE_BASE)
    return f"loại {icmp_type}, mã {code}"


def ftp_code_label(value: int) -> str | None:
    return FTP_NONE_LABEL if value == 0 else None


_LABELERS: dict[str, Labeler] = {
    "PROTOCOL": PROTOCOL_LABELS.get,
    "TCP_FLAGS": tcp_flags_label,
    "CLIENT_TCP_FLAGS": tcp_flags_label,
    "SERVER_TCP_FLAGS": tcp_flags_label,
    "ICMP_TYPE": icmp_type_label,
    "DNS_QUERY_TYPE": DNS_QUERY_TYPE_LABELS.get,
    "FTP_COMMAND_RET_CODE": ftp_code_label,
}


def code_domain(name: str, values: pd.Series) -> dict[str, Any]:
    """Giá trị đã thấy (tăng dần) kèm số dòng và nhãn dễ đọc (None nếu không có)."""
    counts = values.value_counts().sort_index()
    labeler = _LABELERS.get(name)
    entries = [
        {"value": float(v) if name == L7_COLUMN else int(v), "label": labeler(int(v)) if labeler else None,
         "count": int(n)}
        for v, n in counts.items()
    ]  # fmt: skip
    return {"kind": "code", "n_values": len(entries), "values": entries}


def numerical_domain(values: pd.Series) -> dict[str, Any]:
    """min, p1, p50, p99, max (nội suy tuyến tính của numpy)."""
    data = values.to_numpy(np.float64)
    quantiles = {name: float(np.percentile(data, q)) for name, q in PERCENTILES}
    return {"kind": "numerical", "min": float(data.min()), **quantiles, "max": float(data.max())}


def build_feature_domains(train: pd.DataFrame, source: str) -> dict[str, Any]:
    """Một mục cho mỗi đặc trưng, đúng thứ tự của model; `train` là giá trị đã sửa."""
    missing = [name for name in FEATURE_NAMES if name not in train.columns]
    if missing:
        raise KeyError(f"Dữ liệu train thiếu cột đặc trưng: {missing}")
    typed = canonical(train)
    domains = {
        name: code_domain(name, typed[name]) if name in CODE_FEATURES else numerical_domain(typed[name])
        for name in FEATURE_NAMES
    }
    return {"source": source, "n_rows": len(train), "features": domains}
