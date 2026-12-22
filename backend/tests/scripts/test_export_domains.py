"""Test miền giá trị đặc trưng (scripts/export_lib/domains.py)."""

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import CODE_FEATURES, FEATURE_NAMES
from export_lib.domains import (
    DNS_QUERY_TYPE_LABELS,
    PROTOCOL_LABELS,
    build_feature_domains,
    code_domain,
    ftp_code_label,
    icmp_type_label,
    numerical_domain,
    tcp_flags_label,
)
from tests.raw_helpers import make_raw_frame


class TestLabels:
    @pytest.mark.parametrize(
        ("value", "label"),
        [
            (0, "Không có cờ"),
            (2, "SYN"),
            (18, "SYN|ACK"),
            (27, "FIN|SYN|PSH|ACK"),
            (194, "SYN|ECE|CWR"),
            (0x102, "SYN|0x100"),
        ],
    )
    def test_tcp_flags(self, value, label):
        assert tcp_flags_label(value) == label

    @pytest.mark.parametrize(
        ("value", "label"),
        [
            (0, "Không có / echo reply"),
            (2048, "loại 8, mã 0"),
            (771, "loại 3, mã 3"),
            (34304, "loại 134, mã 0"),
        ],
    )
    def test_icmp_type_is_split_into_type_and_code(self, value, label):
        assert icmp_type_label(value) == label

    def test_ftp_only_names_the_empty_value(self):
        assert ftp_code_label(0) == "Không phải FTP"
        assert ftp_code_label(331) is None

    def test_every_value_in_the_dataset_has_a_protocol_and_dns_name(self):
        assert {1, 2, 6, 17, 44, 58} <= set(PROTOCOL_LABELS)
        assert {0, 1, 2, 6, 12, 16, 28, 33, 43, 48, 252, 255} <= set(DNS_QUERY_TYPE_LABELS)


class TestCodeDomain:
    def test_values_ascend_with_counts_and_labels(self):
        domain = code_domain("PROTOCOL", pd.Series([17, 6, 6, 99]))

        assert domain == {
            "kind": "code",
            "n_values": 3,
            "values": [
                {"value": 6, "label": "TCP", "count": 2},
                {"value": 17, "label": "UDP", "count": 1},
                {"value": 99, "label": None, "count": 1},
            ],
        }

    def test_l7_keeps_ndpi_decimals_and_has_no_label(self):
        domain = code_domain("L7_PROTO", pd.Series([7.178, 7.0]))

        assert domain["values"] == [
            {"value": 7.0, "label": None, "count": 1},
            {"value": 7.178, "label": None, "count": 1},
        ]


def test_numerical_domain_has_min_max_and_interpolated_percentiles():
    domain = numerical_domain(pd.Series(np.arange(101)))

    assert domain == {"kind": "numerical", "min": 0.0, "p1": 1.0, "p50": 50.0, "p99": 99.0, "max": 100.0}


class TestBuildFeatureDomains:
    def test_one_entry_per_feature_in_model_order(self):
        domains = build_feature_domains(make_raw_frame(3), "nguồn")

        assert (domains["source"], domains["n_rows"]) == ("nguồn", 3)
        assert tuple(domains["features"]) == FEATURE_NAMES
        assert [n for n, d in domains["features"].items() if d["kind"] == "code"] == list(CODE_FEATURES)

    def test_float_noise_from_pandas_csv_parsing_is_removed(self):
        noisy = np.nextafter(5.203, 6)

        domains = build_feature_domains(make_raw_frame([{"L7_PROTO": noisy}, {"L7_PROTO": 5.203}]), "x")

        assert domains["features"]["L7_PROTO"]["values"] == [{"value": 5.203, "label": None, "count": 2}]

    def test_missing_column_is_named(self):
        with pytest.raises(KeyError, match="IN_PKTS"):
            build_feature_domains(make_raw_frame(1, drop=["IN_PKTS"]), "x")
