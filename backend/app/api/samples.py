"""F1: `GET /api/samples` — một mẫu từ tập test."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import SamplesDep
from app.errors import ApiError
from app.schemas.common import ClassName
from app.schemas.flow import RawFlowFeatures, SampleResponse
from app.services.catalog import CLASS_NAMES
from app.services.sample_service import SampleNotFoundError

router = APIRouter(prefix="/api", tags=["samples"])

SEED_MAX = 2**63 - 1


@router.get("/samples", response_model=SampleResponse)
def get_sample(
    samples: SamplesDep,
    cls: Annotated[ClassName | None, Query(description="Lọc theo lớp thật")] = None,
    misclassified: Annotated[bool, Query(description="Chỉ lấy mẫu model đoán sai")] = False,
    seed: Annotated[int | None, Query(ge=0, le=SEED_MAX, description="Để tái lập")] = None,
) -> SampleResponse:
    class_id = None if cls is None else CLASS_NAMES.index(cls)
    try:
        sample = samples.draw(class_id=class_id, misclassified=misclassified, seed=seed)
    except SampleNotFoundError as exc:
        raise ApiError(404, "NOT_FOUND", "Không có mẫu test thỏa điều kiện", [str(exc)]) from exc
    return SampleResponse(
        row_id=sample.row_id,
        features=RawFlowFeatures(**sample.features),
        true_class=CLASS_NAMES[sample.true_class_id],
        flow_count=sample.flow_count,
    )
