"""Client cho test API: app có state giả (không chạy lifespan) hoặc app thật (có model)."""

from collections.abc import Callable
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def stub_client() -> Callable[..., TestClient]:
    """Tạo client với `app.state` tự đặt; mặc định mọi service là đối tượng rỗng (không None)."""

    def make(**state) -> TestClient:
        app = create_app(Settings(_env_file=None))
        for name in ("model", "domains", "samples", "report", "stream"):
            setattr(app.state, name, state.get(name, SimpleNamespace()))
        return TestClient(app, raise_server_exceptions=False)

    return make


@pytest.fixture(scope="session")
def real_client():
    """App đầy đủ qua lifespan: model thật + dữ liệu backend/data/ (chỉ dùng trong test `model`)."""
    with TestClient(create_app(Settings())) as client:
        yield client
