"""`report_service`: đọc `report.json` một lần lúc khởi động."""

import json

import pytest

from app.schemas.report import ReportResponse
from app.services.data_files import DataStartupError
from app.services.report_service import REPORT_SECTIONS, load_report


def _write(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_missing_file_fails_with_make_samples_hint(tmp_path):
    with pytest.raises(DataStartupError, match="make samples"):
        load_report(tmp_path / "report.json")


def test_missing_section_names_the_section(tmp_path):
    with pytest.raises(DataStartupError, match="training"):
        load_report(_write(tmp_path / "report.json", {"meta": {}, "headline": {}}))


def test_loads_payload_unchanged(tmp_path):
    payload = {key: [] for key in REPORT_SECTIONS}

    assert load_report(_write(tmp_path / "report.json", payload)) == payload


def test_required_sections_are_exactly_the_response_schema():
    assert set(REPORT_SECTIONS) == set(ReportResponse.model_fields)
