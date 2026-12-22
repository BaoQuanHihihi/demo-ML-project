from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import BACKEND_DIR, Settings

SETTING_ENV_VARS = (
    "MODEL_DIR",
    "DATA_DIR",
    "CORS_ORIGINS",
    "MAX_UPLOAD_MB",
    "MAX_BATCH_ROWS",
    "STREAM_MAX_RATE",
)


def test_defaults_match_architecture_table(monkeypatch):
    for name in SETTING_ENV_VARS:
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.model_dir == Path("models/lightgbm-33")
    assert settings.data_dir == Path("data")
    assert settings.cors_origins == ["http://localhost:5173"]
    assert settings.max_upload_mb == 20
    assert settings.max_batch_rows == 50_000
    assert settings.stream_max_rate == 50


def test_relative_paths_resolve_from_backend_dir():
    settings = Settings(_env_file=None, model_dir="models/x", data_dir="data")

    assert settings.resolved_model_dir == BACKEND_DIR / "models/x"
    assert settings.resolved_data_dir == BACKEND_DIR / "data"


def test_absolute_paths_are_kept(tmp_path):
    settings = Settings(_env_file=None, model_dir=str(tmp_path))

    assert settings.resolved_model_dir == tmp_path


def test_environment_overrides_defaults(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MB", "5")
    monkeypatch.setenv("STREAM_MAX_RATE", "10")

    settings = Settings(_env_file=None)

    assert settings.max_upload_mb == 5
    assert settings.stream_max_rate == 10


def test_stream_max_rate_below_one_is_rejected_at_startup():
    with pytest.raises(ValidationError, match="stream_max_rate"):
        Settings(_env_file=None, stream_max_rate=0)


def test_cors_origins_accepts_comma_separated_string(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test ,")

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_settings_are_immutable():
    settings = Settings(_env_file=None)

    try:
        settings.max_upload_mb = 1
    except Exception as exc:  # pydantic ValidationError cho model frozen
        assert "frozen" in str(exc).lower()
    else:
        raise AssertionError("Settings phải bất biến")
