"""F1: `POST /api/predict`."""

from fastapi import APIRouter

from app.api.deps import DomainsDep, ModelDep
from app.schemas.prediction import PredictRequest, PredictResponse
from app.services import predict_service

router = APIRouter(prefix="/api", tags=["predict"])


@router.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest, model: ModelDep, domains: DomainsDep) -> PredictResponse:
    """Phân loại một luồng; kèm giải thích TreeSHAP (logit) khi `explain = true`."""
    return predict_service.predict(model, domains, request)
