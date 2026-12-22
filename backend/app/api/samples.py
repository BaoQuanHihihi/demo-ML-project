"""F1, F4: `GET /api/samples` — một mẫu từ tập test, ngẫu nhiên hoặc theo `row_id`."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.api.deps import SamplesDep, SeedQuery
from app.errors import ApiError
from app.schemas.common import ClassName
from app.schemas.flow import RawFlowFeatures, SampleResponse
from app.services.catalog import CLASS_NAMES
from app.services.sample_service import Sample, SampleNotFoundError

router = APIRouter(prefix="/api", tags=["samples"])

ROW_ID_MAX = 2**63 - 1


def _to_response(sample: Sample) -> SampleResponse:
    return SampleResponse(
        row_id=sample.row_id,
        features=RawFlowFeatures(**sample.features),
        true_class=CLASS_NAMES[sample.true_class_id],
        flow_count=sample.flow_count,
    )


@router.get("/samples", response_model=SampleResponse)
def get_sample(
    samples: SamplesDep,
    cls: Annotated[ClassName | None, Query(description="Lọc theo lớp thật")] = None,
    misclassified: Annotated[bool, Query(description="Chỉ lấy mẫu model đoán sai")] = False,
    seed: SeedQuery = None,
) -> SampleResponse:
    class_id = None if cls is None else CLASS_NAMES.index(cls)
    try:
        sample = samples.draw(class_id=class_id, misclassified=misclassified, seed=seed)
    except SampleNotFoundError as exc:
        raise ApiError(404, "NOT_FOUND", "Không có mẫu test thỏa điều kiện", [str(exc)]) from exc
    return _to_response(sample)


@router.get("/samples/{row_id}", response_model=SampleResponse)
def get_sample_by_row_id(
    samples: SamplesDep,
    row_id: Annotated[int, Path(ge=0, le=ROW_ID_MAX, description="`row_id` của một dòng test")],
) -> SampleResponse:
    try:
        sample = samples.get(row_id)
    except SampleNotFoundError as exc:
        raise ApiError(404, "NOT_FOUND", "Không có mẫu test với row_id này", [str(exc)]) from exc
    return _to_response(sample)
