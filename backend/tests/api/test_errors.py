import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.config import Settings
from app.errors import ApiError
from app.main import create_app


class Item(BaseModel):
    IN_BYTES: float = Field(ge=0)


@pytest.fixture
def client():
    app = create_app(Settings(_env_file=None))

    @app.post("/api/_t/validate")
    def validate(item: Item):
        return item

    @app.get("/api/_t/api-error")
    def api_error():
        raise ApiError(404, "NOT_FOUND", "Không có mẫu", details=[{"field": "cls", "issue": "rỗng"}])

    @app.get("/api/_t/http-error")
    def http_error():
        raise HTTPException(status_code=400, detail="Tham số sai")

    @app.get("/api/_t/boom")
    def boom():
        raise RuntimeError("chi tiết nội bộ bí mật")

    # Không dùng context manager → không chạy lifespan, không cần model.
    return TestClient(app, raise_server_exceptions=False)


def test_validation_error_uses_common_format(client):
    response = client.post("/api/_t/validate", json={"IN_BYTES": -5})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Dữ liệu đầu vào không hợp lệ"
    detail = error["details"][0]
    assert detail["field"] == "IN_BYTES"
    assert detail["value"] == -5
    assert detail["issue"]


def test_missing_field_reports_field_name(client):
    response = client.post("/api/_t/validate", json={})

    detail = response.json()["error"]["details"][0]
    assert detail["field"] == "IN_BYTES"


def test_api_error_is_rendered(client):
    response = client.get("/api/_t/api-error")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Không có mẫu",
            "details": [{"field": "cls", "issue": "rỗng"}],
        }
    }


def test_http_exception_is_mapped_to_common_format(client):
    response = client.get("/api/_t/http-error")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"
    assert response.json()["error"]["message"] == "Tham số sai"


def test_unknown_route_returns_not_found_format(client):
    response = client.get("/api/khong-ton-tai")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_unexpected_error_hides_internals_and_is_logged(client, caplog):
    with caplog.at_level("ERROR"):
        response = client.get("/api/_t/boom")

    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "bí mật" not in response.text
    assert "Traceback" not in response.text
    assert "chi tiết nội bộ bí mật" in caplog.text


class Payload(BaseModel):
    item: Item


def test_non_finite_values_nested_in_input_are_echoed_as_strings(client):
    app = client.app

    @app.post("/api/_t/nested")
    def nested(payload: Payload):
        return payload

    response = client.post(
        "/api/_t/nested",
        content='{"item": [NaN, {"x": Infinity}]}',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["value"] == ["nan", {"x": "inf"}]


def test_unknown_error_type_keeps_pydantic_message(client):
    app = client.app

    @app.post("/api/_t/strict")
    def strict(payload: dict[str, int]):
        return payload

    response = client.post("/api/_t/strict", json=["không phải dict"])

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["issue"]


def test_issue_template_without_needed_context_falls_back_to_pydantic_message():
    from app.errors import _issue

    assert _issue({"type": "greater_than_equal", "msg": "Input should be >= 0", "ctx": {}}) == (
        "Input should be >= 0"
    )
