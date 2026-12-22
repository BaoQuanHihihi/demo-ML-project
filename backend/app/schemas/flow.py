"""Luồng NetFlow 33 đặc trưng (docs/03 mục 4) ở dạng raw, dạng đã sửa, và mẫu test (`GET /api/samples`)."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ClassName
from app.services.catalog import FEATURE_DESCRIPTIONS as DESC


def _raw(name: str):
    """Số hữu hạn; điều kiện còn lại (≥ 0, số nguyên, giới hạn trên) do `raw_netflow.convert_raw` kiểm tra."""
    return Annotated[float, Field(allow_inf_nan=False, description=DESC[name])]


class RawFlowFeatures(BaseModel):
    """Một luồng NetFlow gốc NF-ToN-IoT-v2 (33 cột, chưa sửa lỗi nProbe); trường thừa bị bỏ qua."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    PROTOCOL: _raw("PROTOCOL")
    L7_PROTO: _raw("L7_PROTO")
    IN_BYTES: _raw("IN_BYTES")
    IN_PKTS: _raw("IN_PKTS")
    OUT_BYTES: _raw("OUT_BYTES")
    OUT_PKTS: _raw("OUT_PKTS")
    TCP_FLAGS: _raw("TCP_FLAGS")
    CLIENT_TCP_FLAGS: _raw("CLIENT_TCP_FLAGS")
    SERVER_TCP_FLAGS: _raw("SERVER_TCP_FLAGS")
    FLOW_DURATION_MILLISECONDS: _raw("FLOW_DURATION_MILLISECONDS")
    DURATION_IN: _raw("DURATION_IN")
    DURATION_OUT: _raw("DURATION_OUT")
    MIN_TTL: _raw("MIN_TTL")
    MAX_TTL: _raw("MAX_TTL")
    LONGEST_FLOW_PKT: _raw("LONGEST_FLOW_PKT")
    SHORTEST_FLOW_PKT: _raw("SHORTEST_FLOW_PKT")
    RETRANSMITTED_IN_BYTES: _raw("RETRANSMITTED_IN_BYTES")
    RETRANSMITTED_IN_PKTS: _raw("RETRANSMITTED_IN_PKTS")
    RETRANSMITTED_OUT_BYTES: _raw("RETRANSMITTED_OUT_BYTES")
    RETRANSMITTED_OUT_PKTS: _raw("RETRANSMITTED_OUT_PKTS")
    SRC_TO_DST_AVG_THROUGHPUT: _raw("SRC_TO_DST_AVG_THROUGHPUT")
    DST_TO_SRC_AVG_THROUGHPUT: _raw("DST_TO_SRC_AVG_THROUGHPUT")
    NUM_PKTS_UP_TO_128_BYTES: _raw("NUM_PKTS_UP_TO_128_BYTES")
    NUM_PKTS_128_TO_256_BYTES: _raw("NUM_PKTS_128_TO_256_BYTES")
    NUM_PKTS_256_TO_512_BYTES: _raw("NUM_PKTS_256_TO_512_BYTES")
    NUM_PKTS_512_TO_1024_BYTES: _raw("NUM_PKTS_512_TO_1024_BYTES")
    NUM_PKTS_1024_TO_1514_BYTES: _raw("NUM_PKTS_1024_TO_1514_BYTES")
    TCP_WIN_MAX_IN: _raw("TCP_WIN_MAX_IN")
    TCP_WIN_MAX_OUT: _raw("TCP_WIN_MAX_OUT")
    ICMP_TYPE: _raw("ICMP_TYPE")
    DNS_QUERY_TYPE: _raw("DNS_QUERY_TYPE")
    DNS_TTL_ANSWER: _raw("DNS_TTL_ANSWER")
    FTP_COMMAND_RET_CODE: _raw("FTP_COMMAND_RET_CODE")


def _processed(name: str):
    return Field(description=DESC[name])


class ProcessedFeatures(BaseModel):
    """33 giá trị thực sự đưa vào LightGBM, sau 5 phép sửa nProbe, đúng thứ tự model."""

    PROTOCOL: int = _processed("PROTOCOL")
    L7_PROTO: float = _processed("L7_PROTO")
    IN_BYTES: int = _processed("IN_BYTES")
    IN_PKTS: int = _processed("IN_PKTS")
    OUT_BYTES: int = _processed("OUT_BYTES")
    OUT_PKTS: int = _processed("OUT_PKTS")
    TCP_FLAGS: int = _processed("TCP_FLAGS")
    CLIENT_TCP_FLAGS: int = _processed("CLIENT_TCP_FLAGS")
    SERVER_TCP_FLAGS: int = _processed("SERVER_TCP_FLAGS")
    FLOW_DURATION_MILLISECONDS: int = _processed("FLOW_DURATION_MILLISECONDS")
    DURATION_IN: int = _processed("DURATION_IN")
    DURATION_OUT: int = _processed("DURATION_OUT")
    MIN_TTL: int = _processed("MIN_TTL")
    MAX_TTL: int = _processed("MAX_TTL")
    LONGEST_FLOW_PKT: int = _processed("LONGEST_FLOW_PKT")
    SHORTEST_FLOW_PKT: int = _processed("SHORTEST_FLOW_PKT")
    RETRANSMITTED_IN_BYTES: int = _processed("RETRANSMITTED_IN_BYTES")
    RETRANSMITTED_IN_PKTS: int = _processed("RETRANSMITTED_IN_PKTS")
    RETRANSMITTED_OUT_BYTES: int = _processed("RETRANSMITTED_OUT_BYTES")
    RETRANSMITTED_OUT_PKTS: int = _processed("RETRANSMITTED_OUT_PKTS")
    SRC_TO_DST_AVG_THROUGHPUT: int = _processed("SRC_TO_DST_AVG_THROUGHPUT")
    DST_TO_SRC_AVG_THROUGHPUT: int = _processed("DST_TO_SRC_AVG_THROUGHPUT")
    NUM_PKTS_UP_TO_128_BYTES: int = _processed("NUM_PKTS_UP_TO_128_BYTES")
    NUM_PKTS_128_TO_256_BYTES: int = _processed("NUM_PKTS_128_TO_256_BYTES")
    NUM_PKTS_256_TO_512_BYTES: int = _processed("NUM_PKTS_256_TO_512_BYTES")
    NUM_PKTS_512_TO_1024_BYTES: int = _processed("NUM_PKTS_512_TO_1024_BYTES")
    NUM_PKTS_1024_TO_1514_BYTES: int = _processed("NUM_PKTS_1024_TO_1514_BYTES")
    TCP_WIN_MAX_IN: int = _processed("TCP_WIN_MAX_IN")
    TCP_WIN_MAX_OUT: int = _processed("TCP_WIN_MAX_OUT")
    ICMP_TYPE: int = _processed("ICMP_TYPE")
    DNS_QUERY_TYPE: int = _processed("DNS_QUERY_TYPE")
    DNS_TTL_ANSWER: int = _processed("DNS_TTL_ANSWER")
    FTP_COMMAND_RET_CODE: int = _processed("FTP_COMMAND_RET_CODE")


class SampleResponse(BaseModel):
    row_id: int  # `row_id` trong data/processed/dataset.parquet của ML-project-20261
    features: RawFlowFeatures  # đúng dòng của CSV gốc
    true_class: ClassName
    flow_count: int  # số dòng của CSV gốc trùng với mẫu này (đã gộp khi khử trùng lặp)
