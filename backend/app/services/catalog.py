"""Hằng số về 33 đặc trưng và 10 lớp của ML-project-20261 (docs/03-model-and-data.md mục 2, 3, 4)."""

from types import MappingProxyType

UINT8_MAX = 2**8 - 1
UINT16_MAX = 2**16 - 1
INT32_MAX = 2**31 - 1
UINT32_MAX = 2**32 - 1

CLASS_NAMES: tuple[str, ...] = (
    "Benign",
    "Scanning",
    "XSS",
    "DDoS",
    "Password",
    "DoS",
    "Injection",
    "Backdoor",
    "MITM",
    "Ransomware",
)
BENIGN_CLASS = "Benign"

# Trùng `frontend/src/lib/classColors.ts` (có test đối chiếu) — chỉ là màu gợi ý trong /api/meta.
CLASS_COLORS = MappingProxyType(
    {
        "Benign": "#7fb08a",
        "Scanning": "#e69f00",
        "XSS": "#d55e00",
        "DDoS": "#cc2936",
        "Password": "#9b5de5",
        "DoS": "#0072b2",
        "Injection": "#e056a0",
        "Backdoor": "#1b1b3a",
        "MITM": "#00a6a6",
        "Ransomware": "#8c564b",
    }
)

# 33 đặc trưng, đúng thứ tự trong `model.txt` (= thứ tự cột của CSV gốc NF-ToN-IoT-v2 sau khi bỏ IP, cổng và
# các cột định danh). Đầu vào raw và đầu vào model cùng bộ cột này; chỉ khác ở các phép sửa của `repair.py`.
FEATURE_NAMES: tuple[str, ...] = (
    "PROTOCOL",
    "L7_PROTO",
    "IN_BYTES",
    "IN_PKTS",
    "OUT_BYTES",
    "OUT_PKTS",
    "TCP_FLAGS",
    "CLIENT_TCP_FLAGS",
    "SERVER_TCP_FLAGS",
    "FLOW_DURATION_MILLISECONDS",
    "DURATION_IN",
    "DURATION_OUT",
    "MIN_TTL",
    "MAX_TTL",
    "LONGEST_FLOW_PKT",
    "SHORTEST_FLOW_PKT",
    "RETRANSMITTED_IN_BYTES",
    "RETRANSMITTED_IN_PKTS",
    "RETRANSMITTED_OUT_BYTES",
    "RETRANSMITTED_OUT_PKTS",
    "SRC_TO_DST_AVG_THROUGHPUT",
    "DST_TO_SRC_AVG_THROUGHPUT",
    "NUM_PKTS_UP_TO_128_BYTES",
    "NUM_PKTS_128_TO_256_BYTES",
    "NUM_PKTS_256_TO_512_BYTES",
    "NUM_PKTS_512_TO_1024_BYTES",
    "NUM_PKTS_1024_TO_1514_BYTES",
    "TCP_WIN_MAX_IN",
    "TCP_WIN_MAX_OUT",
    "ICMP_TYPE",
    "DNS_QUERY_TYPE",
    "DNS_TTL_ANSWER",
    "FTP_COMMAND_RET_CODE",
)

# Đặc trưng mang mã hoặc cờ: form hiện danh sách giá trị đã thấy ở train. Với model thì cả 33 đều là số,
# không có đặc trưng categorical.
CODE_FEATURES: tuple[str, ...] = (
    "PROTOCOL",
    "L7_PROTO",
    "TCP_FLAGS",
    "CLIENT_TCP_FLAGS",
    "SERVER_TCP_FLAGS",
    "ICMP_TYPE",
    "DNS_QUERY_TYPE",
    "FTP_COMMAND_RET_CODE",
)
NUMERICAL_FEATURES: tuple[str, ...] = tuple(name for name in FEATURE_NAMES if name not in CODE_FEATURES)

L7_COLUMN = "L7_PROTO"  # số thập phân nDPI master.app, là cột duy nhất không phải số nguyên
INTEGER_FEATURES: tuple[str, ...] = tuple(name for name in FEATURE_NAMES if name != L7_COLUMN)

_UINT8_FEATURES = ("PROTOCOL", "TCP_FLAGS", "CLIENT_TCP_FLAGS", "SERVER_TCP_FLAGS", "MIN_TTL", "MAX_TTL")
_UINT16_FEATURES = (
    "L7_PROTO",
    "LONGEST_FLOW_PKT",
    "SHORTEST_FLOW_PKT",
    "TCP_WIN_MAX_IN",
    "TCP_WIN_MAX_OUT",
    "ICMP_TYPE",
    "DNS_QUERY_TYPE",
    "FTP_COMMAND_RET_CODE",
)
# Số gói chặn ở int32 để phép co histogram (bin × tổng số gói) không tràn int64.
_PACKET_COUNT_FEATURES = (
    "IN_PKTS",
    "OUT_PKTS",
    "RETRANSMITTED_IN_PKTS",
    "RETRANSMITTED_OUT_PKTS",
    "NUM_PKTS_UP_TO_128_BYTES",
    "NUM_PKTS_128_TO_256_BYTES",
    "NUM_PKTS_256_TO_512_BYTES",
    "NUM_PKTS_512_TO_1024_BYTES",
    "NUM_PKTS_1024_TO_1514_BYTES",
)


def _max_value(name: str) -> int:
    if name in _UINT8_FEATURES:
        return UINT8_MAX
    if name in _UINT16_FEATURES:
        return UINT16_MAX
    return INT32_MAX if name in _PACKET_COUNT_FEATURES else UINT32_MAX


# Giới hạn trên khi nhận dữ liệu, theo bề rộng trường NetFlow. Toàn bộ CSV gốc nằm trong các giới hạn này.
MAX_VALUES = MappingProxyType({name: _max_value(name) for name in FEATURE_NAMES})

FEATURE_DESCRIPTIONS = MappingProxyType(
    {
        "PROTOCOL": "Số giao thức IP (6 = TCP, 17 = UDP, 1 = ICMP…)",
        "L7_PROTO": "Giao thức tầng ứng dụng theo nDPI, số thập phân master.app (vd 7.178)",
        "IN_BYTES": "Số byte chiều src → dst; nâng lên cận dưới khi nhỏ hơn mức số gói cho phép",
        "IN_PKTS": "Số gói chiều src → dst",
        "OUT_BYTES": "Số byte chiều dst → src",
        "OUT_PKTS": "Số gói chiều dst → src",
        "TCP_FLAGS": "OR tích lũy các cờ TCP của cả hai chiều",
        "CLIENT_TCP_FLAGS": "OR tích lũy các cờ TCP phía client",
        "SERVER_TCP_FLAGS": "OR tích lũy các cờ TCP phía server",
        "FLOW_DURATION_MILLISECONDS": "Thời lượng luồng (ms); giá trị tràn uint32 được sửa khi tiền xử lý",
        "DURATION_IN": "Thời lượng chiều src → dst (ms)",
        "DURATION_OUT": "Thời lượng chiều dst → src (ms)",
        "MIN_TTL": "TTL nhỏ nhất của các gói trong luồng",
        "MAX_TTL": "TTL lớn nhất của các gói trong luồng",
        "LONGEST_FLOW_PKT": "Kích thước gói lớn nhất (byte)",
        "SHORTEST_FLOW_PKT": "Kích thước gói nhỏ nhất (byte)",
        "RETRANSMITTED_IN_BYTES": "Số byte truyền lại chiều src → dst",
        "RETRANSMITTED_IN_PKTS": "Số gói truyền lại chiều src → dst",
        "RETRANSMITTED_OUT_BYTES": "Số byte truyền lại chiều dst → src",
        "RETRANSMITTED_OUT_PKTS": "Số gói truyền lại chiều dst → src",
        "SRC_TO_DST_AVG_THROUGHPUT": "Thông lượng src → dst (bps); sửa tràn uint32 khi thời lượng = 0",
        "DST_TO_SRC_AVG_THROUGHPUT": "Thông lượng dst → src (bps); sửa tràn uint32 khi thời lượng = 0",
        "NUM_PKTS_UP_TO_128_BYTES": "Số gói ≤ 128 byte",
        "NUM_PKTS_128_TO_256_BYTES": "Số gói 128–256 byte",
        "NUM_PKTS_256_TO_512_BYTES": "Số gói 256–512 byte",
        "NUM_PKTS_512_TO_1024_BYTES": "Số gói 512–1024 byte",
        "NUM_PKTS_1024_TO_1514_BYTES": "Số gói 1024–1514 byte",
        "TCP_WIN_MAX_IN": "Cửa sổ TCP lớn nhất chiều src → dst",
        "TCP_WIN_MAX_OUT": "Cửa sổ TCP lớn nhất chiều dst → src",
        "ICMP_TYPE": "Loại × 256 + mã ICMP (2048 = echo request); đưa về 0 khi luồng không phải ICMP",
        "DNS_QUERY_TYPE": "Loại truy vấn DNS (1=A, 28=AAAA, 12=PTR…; 0 = không phải DNS)",
        "DNS_TTL_ANSWER": "TTL của bản ghi DNS trả lời",
        "FTP_COMMAND_RET_CODE": "Mã trả về của lệnh FTP (331, 530…; 0 = không phải FTP)",
    }
)
