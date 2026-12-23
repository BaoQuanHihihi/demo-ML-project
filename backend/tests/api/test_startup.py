import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.flow_predictor import ModelStartupError


def test_startup_fails_clearly_when_model_missing(tmp_path):
    app = create_app(Settings(_env_file=None, model_dir=str(tmp_path / "thieu-model")))

    with pytest.raises(ModelStartupError) as excinfo:
        with TestClient(app):
            pass

    message = str(excinfo.value)
    assert "model.json" in message
    assert "backend/models/README.md" in message


@pytest.mark.model
def test_startup_fails_clearly_when_data_missing(tmp_path):
    from app.services.data_files import DataStartupError

    app = create_app(Settings(_env_file=None, data_dir=str(tmp_path)))

    with pytest.raises(DataStartupError, match="make samples"):
        with TestClient(app):
            pass
