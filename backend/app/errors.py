"""Lỗi theo định dạng chung `{"error": {"code", "message", "details"}}` (docs/05-api.md)."""

import logging
import math
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

_CODE_BY_STATUS = {
    400: "BAD_REQUEST",
    404: "NOT_FOUND",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    503: "MODEL_NOT_READY",
}
VALIDATION_MESSAGE = "Dữ liệu đầu vào không hợp lệ"
_INTERNAL_MESSAGE = "Lỗi máy chủ nội bộ"


class ApiError(Exception):
    """Lỗi nghiệp vụ có mã HTTP và `code` theo bảng trong docs/05-api.md."""

    def __init__(self, status_code: int, code: str, message: str, details: list[Any] | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


def error_response(
    status_code: int, code: str, message: str, details: list[Any] | None = None
) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details or []}}
    return JSONResponse(status_code=status_code, content=body)


async def _handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


async def _handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = _CODE_BY_STATUS.get(exc.status_code, "INTERNAL_ERROR" if exc.status_code >= 500 else "BAD_REQUEST")
    return error_response(exc.status_code, code, str(exc.detail))


# Thông điệp tiếng Việt theo `type` của Pydantic (giao diện hiện ngay dưới ô nhập).
# Loại không có trong bảng giữ nguyên `msg` của Pydantic.
_ISSUES = {
    "missing": "thiếu trường bắt buộc",
    "int_type": "phải là số nguyên",
    "int_parsing": "phải là số nguyên",
    "int_from_float": "phải là số nguyên",
    "float_type": "phải là số",
    "float_parsing": "phải là số",
    "finite_number": "phải là số hữu hạn (không NaN/inf)",
    "greater_than_equal": "phải ≥ {ge}",
    "less_than_equal": "phải ≤ {le}",
    "bool_type": "phải là true/false",
    "bool_parsing": "phải là true/false",
    "literal_error": "phải là một trong: {expected}",
    "model_type": "phải là object",
    "model_attributes_type": "phải là object",
    "json_invalid": "JSON không hợp lệ",
}
_QUERY_MESSAGE = "Tham số truy vấn không hợp lệ"


def _compact(value: Any) -> Any:
    """0.0 → 0 trong thông điệp; giữ nguyên số không nguyên."""
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _json_safe(value: Any) -> Any:
    """NaN/inf không biểu diễn được trong JSON chuẩn → trả dạng chuỗi ("nan", "inf"), kể cả khi lồng nhau."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_json_safe(item) for item in value]
    return value


def _issue(err: dict[str, Any]) -> str:
    template = _ISSUES.get(err["type"])
    if template is None:
        return err["msg"]
    try:
        return template.format(**{k: _compact(v) for k, v in err.get("ctx", {}).items()})
    except KeyError:
        return err["msg"]


def _detail(err: dict[str, Any]) -> dict[str, Any]:
    # loc = ("body"|"query"|…, *đường dẫn); field = đường dẫn chấm, vd "features.IN_BYTES".
    value = None if err["type"] == "missing" else _json_safe(err.get("input"))
    return {
        "field": ".".join(str(part) for part in err["loc"][1:]) or str(err["loc"][0]),
        "issue": _issue(err),
        "value": jsonable_encoder(value, custom_encoder={bytes: repr}),
    }


async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    details = [_detail(err) for err in errors]
    if errors and all(err["loc"][0] == "query" for err in errors):
        return error_response(400, "BAD_REQUEST", _QUERY_MESSAGE, details)
    return error_response(422, "VALIDATION_ERROR", VALIDATION_MESSAGE, details)


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Lỗi không lường trước tại %s %s", request.method, request.url.path, exc_info=exc)
    return error_response(500, "INTERNAL_ERROR", _INTERNAL_MESSAGE)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _handle_api_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected)
