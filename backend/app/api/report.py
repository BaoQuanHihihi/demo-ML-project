"""F2: `GET /api/report` — số liệu đánh giá đã sinh sẵn."""

from fastapi import APIRouter

from app.api.deps import ReportDep
from app.schemas.report import ReportResponse

router = APIRouter(prefix="/api", tags=["report"])


@router.get("/report", response_model=ReportResponse)
def get_report(report: ReportDep) -> ReportResponse:
    return ReportResponse.model_validate(report)
