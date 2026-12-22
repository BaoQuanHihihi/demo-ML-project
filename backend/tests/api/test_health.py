from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.catalog import FEATURE_NAMES


def _client_with_model(model) -> TestClient:
    app = create_app(Settings(_env_file=None, model_dir="models/lightgbm-33"))
    app.state.model = model
    return TestClient(app)


def test_health_reports_loaded_model():
    fake = SimpleNamespace(best_iteration=139, feature_names=list(FEATURE_NAMES))

    response = _client_with_model(fake).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_loaded": True,
        "model": "lightgbm-33",
        "best_iteration": 139,
        "n_features": 33,
    }


def test_health_returns_503_when_model_not_loaded():
    response = _client_with_model(None).get("/api/health")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "MODEL_NOT_READY"


def test_openapi_documents_health():
    response = _client_with_model(None).get("/openapi.json")

    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]


@pytest.mark.model
def test_health_with_real_model_via_lifespan():
    app = create_app(Settings())

    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["model_loaded"] is True
    assert body["best_iteration"] == 139
    assert body["n_features"] == 33
