"""Đọc CSV raw, kiểm tra header trước dữ liệu và nhãn `Attack` (docs/03 mục 4.1, 4.3; docs/04 F3)."""

import pytest

from app.errors import ApiError
from app.services.batch_parse import MAX_REPORTED_REJECTIONS, parse_batch, read_csv
from app.services.catalog import FEATURE_NAMES
from tests.raw_helpers import make_raw_csv

MAX_ROWS = 50_000
TOO_MANY_CELLS = b",".join([b"1"] * 40) + b"\n"  # dòng dữ liệu thừa ô so với header


def parse(raw: bytes, max_rows: int = MAX_ROWS):
    return parse_batch(raw, max_rows=max_rows)


def _error(raw: bytes, **kwargs) -> ApiError:
    with pytest.raises(ApiError) as caught:
        parse(raw, **kwargs)
    return caught.value


def test_valid_file_gives_features_in_model_order():
    parsed = parse(make_raw_csv(3))

    assert (parsed.n_rows, parsed.n_rejected) == (3, 0)
    assert tuple(parsed.features.columns) == FEATURE_NAMES
    assert parsed.features["L7_PROTO"].tolist() == [7.0, 7.0, 7.0]
    assert parsed.row_numbers.tolist() == [0, 1, 2]
    assert parsed.label_ids is None


def test_extra_columns_are_ignored_whatever_their_content():
    raw = make_raw_csv(
        2, extra={"IPV4_SRC_ADDR": ["10.0.0.1", "10.0.0.2"], "Label": [1, 0], "ghi_chu": ["a", ""]}
    )

    assert parse(raw).n_rejected == 0


def test_column_order_does_not_matter():
    shuffled = make_raw_csv(2).decode().splitlines()
    header = shuffled[0].split(",")[::-1]
    rows = [line.split(",")[::-1] for line in shuffled[1:]]
    raw = "\n".join([",".join(header), *(",".join(row) for row in rows)]).encode()

    assert parse(raw).features["IN_BYTES"].tolist() == [1357, 1357]


def test_bom_and_padded_header_are_accepted():
    raw = b"\xef\xbb\xbf" + make_raw_csv(1).replace(b",IN_BYTES,", b", IN_BYTES ,")

    assert parse(raw).n_rejected == 0


def test_missing_columns_are_all_listed_in_model_order():
    error = _error(make_raw_csv(2, drop=["DNS_TTL_ANSWER", "PROTOCOL", "IN_BYTES"]))

    assert (error.status_code, error.code) == (422, "VALIDATION_ERROR")
    assert [d["field"] for d in error.details] == ["PROTOCOL", "IN_BYTES", "DNS_TTL_ANSWER"]
    assert all(d["issue"] == "thiếu cột" for d in error.details)
    assert error.message.startswith("Thiếu 3 cột: PROTOCOL, IN_BYTES, DNS_TTL_ANSWER")


def test_protocol_column_is_required():
    assert [d["field"] for d in _error(make_raw_csv(1, drop=["PROTOCOL"])).details] == ["PROTOCOL"]


def test_header_is_checked_before_the_data_rows_are_read():
    # dòng dữ liệu hỏng (số ô sai) sẽ làm đọc CSV thất bại; thiếu cột phải được báo trước đó
    broken = make_raw_csv(1, drop=["IN_BYTES"]) + TOO_MANY_CELLS

    error = _error(broken)

    assert error.message.startswith("Thiếu 1 cột: IN_BYTES")
    with pytest.raises(ApiError, match="không phải CSV"):
        read_csv(make_raw_csv(1) + TOO_MANY_CELLS)


def test_rows_with_more_cells_than_the_header_are_rejected_instead_of_shifting_columns():
    # dấu phẩy thừa cuối mỗi dòng: pandas lấy cột đầu làm index, mọi giá trị lệch sang cột bên cạnh
    header, *rows = make_raw_csv(3, extra={"Label": [1, 1, 1]}).decode().splitlines()
    raw = "\n".join([header, *(f"{row}," for row in rows)]).encode()

    error = _error(raw)

    assert (error.status_code, error.code) == (422, "VALIDATION_ERROR")
    assert "nhiều ô hơn dòng tiêu đề" in error.message


@pytest.mark.parametrize("name", ["IN_BYTES", "Attack"])
def test_columns_that_only_differ_by_spaces_are_reported_as_repeated(name):
    raw = make_raw_csv(2, extra={f" {name}": ["1", "1"], "Attack": ["ddos", "ddos"]})

    error = _error(raw)

    assert (error.status_code, error.code) == (422, "VALIDATION_ERROR")
    assert error.details == [{"field": name, "issue": "cột bị lặp"}]


@pytest.mark.parametrize("name", ["IN_BYTES", "Attack"])
def test_columns_with_the_same_name_are_reported_as_repeated(name):
    """pandas tự đổi cột trùng thành `IN_BYTES.1`, nên phải kiểm tra trên dòng tiêu đề gốc."""
    header, row = make_raw_csv(1, extra={"Attack": ["ddos"]}).decode().splitlines()

    error = _error(f"{header},{name}\n{row},1\n".encode())

    assert (error.status_code, error.code) == (422, "VALIDATION_ERROR")
    assert error.details == [{"field": name, "issue": "cột bị lặp"}]


def test_repeated_extra_columns_do_not_matter():
    raw = make_raw_csv(1, extra={"ghi_chu": ["a"], " ghi_chu": ["b"]})

    assert parse(raw).n_rejected == 0


@pytest.mark.parametrize("raw", [b"", b"\n"])
def test_empty_file_is_rejected(raw):
    assert _error(raw).status_code == 422


def test_header_only_file_with_all_columns_has_no_data_rows():
    error = _error((",".join(FEATURE_NAMES) + "\n").encode())

    assert error.status_code == 422
    assert "không có dòng dữ liệu" in error.message


def test_header_only_file_missing_columns_reports_the_columns():
    assert _error(b"L7_PROTO,IN_BYTES\n").message.startswith("Thiếu 31 cột")


def test_non_csv_binary_is_422():
    assert _error(b"\xff\xfe\x00\x00" * 50).status_code == 422


@pytest.mark.parametrize(
    ("override", "reason"),
    [
        ({"IN_BYTES": "abc"}, "IN_BYTES không phải số"),
        ({"IN_BYTES": ""}, "IN_BYTES không phải số"),
        ({"OUT_BYTES": "inf"}, "OUT_BYTES không hữu hạn"),
        ({"IN_BYTES": -1}, "IN_BYTES phải ≥ 0"),
        ({"CLIENT_TCP_FLAGS": 1.5}, "CLIENT_TCP_FLAGS phải là số nguyên"),
        ({"PROTOCOL": 256}, "PROTOCOL phải ≤ 255"),
        ({"L7_PROTO": 70_000}, "L7_PROTO phải ≤ 65535"),
        ({"IN_BYTES": 2**32}, "IN_BYTES phải ≤ 4294967295"),
    ],
)
def test_bad_row_is_rejected_alone_with_reason(override, reason):
    parsed = parse(make_raw_csv([{}, override, {}, {}]))

    assert parsed.n_rows == 4
    assert [(r.row, r.reason) for r in parsed.rejected] == [(1, reason)]
    assert parsed.row_numbers.tolist() == [0, 2, 3]
    assert len(parsed.features) == 3


def test_row_with_several_problems_reports_the_first_column_only():
    parsed = parse(make_raw_csv([{}, {}, {"IN_BYTES": "x", "L7_PROTO": -1}]))

    assert [r.reason.split(" ")[0] for r in parsed.rejected] == ["L7_PROTO"]


def test_nprobe_errors_are_repaired_not_rejected():
    parsed = parse(make_raw_csv([{"FLOW_DURATION_MILLISECONDS": 4_294_474, "ICMP_TYPE": 32256}]))

    assert parsed.n_rejected == 0
    assert parsed.features.loc[0, ["FLOW_DURATION_MILLISECONDS", "ICMP_TYPE"]].tolist() == [493, 0]


def test_more_than_half_rejected_is_422():
    error = _error(make_raw_csv([{"IN_BYTES": "x"}, {"IN_BYTES": "x"}, {}]))

    assert (error.status_code, error.code) == (422, "VALIDATION_ERROR")
    assert "2/3" in error.message and "50%" in error.message
    assert error.details[0] == {"row": 0, "reason": "IN_BYTES không phải số"}


def test_exactly_half_rejected_is_still_accepted():
    parsed = parse(make_raw_csv([{"IN_BYTES": "x"}, {}]))

    assert (parsed.n_valid, parsed.n_rejected) == (1, 1)


def test_rejections_are_capped_at_twenty_but_counted_fully():
    parsed = parse(make_raw_csv([{"IN_BYTES": "x"}] * 30 + [{}] * 70))

    assert parsed.n_rejected == 30
    assert len(parsed.rejected) == MAX_REPORTED_REJECTIONS == 20
    assert [r.row for r in parsed.rejected] == list(range(20))


def test_too_many_rows_is_413():
    error = _error(make_raw_csv(6), max_rows=5)

    assert (error.status_code, error.code) == (413, "PAYLOAD_TOO_LARGE")
    assert "5" in error.message


# ------------------------------------------------------------------ nhãn `Attack`


def test_attack_column_is_case_insensitive_and_trimmed():
    parsed = parse(make_raw_csv(3, extra={"Attack": ["ddos", " Benign ", "RANSOMWARE"]}))

    assert parsed.label_ids.tolist() == [3, 0, 9]


def test_no_attack_column_means_no_labels():
    assert parse(make_raw_csv(2, extra={"Label": [0, 1]})).label_ids is None


@pytest.mark.parametrize("target_like", ["target", "flow_count"])
def test_target_and_flow_count_are_just_extra_columns(target_like):
    parsed = parse(make_raw_csv(2, extra={target_like: ["x", "-3"]}))

    assert parsed.n_rejected == 0 and parsed.label_ids is None


@pytest.mark.parametrize("bad", ["Worm", "", "3"])
def test_unknown_attack_name_rejects_only_that_row(bad):
    parsed = parse(make_raw_csv(3, extra={"Attack": ["DDoS", bad, "XSS"]}))

    assert [(r.row, r.reason) for r in parsed.rejected] == [(1, "Attack không phải tên lớp hợp lệ")]
    assert parsed.label_ids.tolist() == [3, 2]
    assert parsed.row_numbers.tolist() == [0, 2]
    assert len(parsed.features) == 2


def test_feature_problem_wins_over_attack_problem_and_rejections_are_ordered():
    overrides = [{}, {"IN_BYTES": "x"}, {}, {"IN_BYTES": "y"}, {}, {}, {}]
    attacks = ["Worm", "Worm", "DDoS", "Worm", "XSS", "Benign", "DoS"]

    parsed = parse(make_raw_csv(overrides, extra={"Attack": attacks}))

    assert [(r.row, r.reason) for r in parsed.rejected] == [
        (0, "Attack không phải tên lớp hợp lệ"),
        (1, "IN_BYTES không phải số"),
        (3, "IN_BYTES không phải số"),
    ]
    assert parsed.n_rejected == 3
    assert parsed.row_numbers.tolist() == [2, 4, 5, 6]
    assert parsed.label_ids.tolist() == [3, 2, 0, 5]
