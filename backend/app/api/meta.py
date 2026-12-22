"""Thông tin hệ thống: `/api/health`, `/api/meta`."""

from fastapi import APIRouter, Request

from app.api.deps import DomainsDep, ModelDep
from app.errors import ApiError
from app.schemas.common import HealthResponse, MetaResponse
from app.services.meta_service import build_meta

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    model = getattr(request.app.state, "model", None)
    if model is None:
        raise ApiError(503, "MODEL_NOT_READY", "Model chưa được nạp xong")
    return HealthResponse(
        status="ok",
        model_loaded=True,
        model=request.app.state.settings.resolved_model_dir.name,
        best_iteration=model.best_iteration,
        n_features=len(model.feature_names),
    )


@router.get("/meta", response_model=MetaResponse)
def meta(request: Request, model: ModelDep, domains: DomainsDep) -> MetaResponse:
    """33 đặc trưng (kiểu, mô tả, miền giá trị ở train) và 10 lớp cho form phân loại."""
    model_name = request.app.state.settings.resolved_model_dir.name
    return build_meta(model_name, model.best_iteration, domains)
