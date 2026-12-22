"""Dependency lấy service đã nạp trong lifespan (`app.state`); chưa nạp → 503 MODEL_NOT_READY."""

from typing import Annotated, Any

from fastapi import Depends, Query, Request

from app.config import Settings
from app.errors import ApiError
from app.services.feature_domains import FeatureDomains
from app.services.model_service import ModelService
from app.services.sample_service import SampleService
from app.services.stream_service import StreamService

SEED_MAX = 2**63 - 1


def _state(request: Request, name: str) -> Any:
    value = getattr(request.app.state, name, None)
    if value is None:
        raise ApiError(503, "MODEL_NOT_READY", "Model chưa được nạp xong")
    return value


def get_model_service(request: Request) -> ModelService:
    return _state(request, "model")


def get_feature_domains(request: Request) -> FeatureDomains:
    return _state(request, "domains")


def get_report(request: Request) -> dict[str, Any]:
    return _state(request, "report")


def get_sample_service(request: Request) -> SampleService:
    return _state(request, "samples")


def get_stream_service(request: Request) -> StreamService:
    return _state(request, "stream")


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


ModelDep = Annotated[ModelService, Depends(get_model_service)]
DomainsDep = Annotated[FeatureDomains, Depends(get_feature_domains)]
ReportDep = Annotated[dict[str, Any], Depends(get_report)]
SamplesDep = Annotated[SampleService, Depends(get_sample_service)]
StreamDep = Annotated[StreamService, Depends(get_stream_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
SeedQuery = Annotated[int | None, Query(ge=0, le=SEED_MAX, description="Để tái lập")]
