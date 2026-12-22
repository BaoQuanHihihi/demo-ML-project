"""F3: `POST /api/batch` (CSV tải lên) và `POST /api/batch/sample/{name}` (file mẫu có sẵn)."""

from typing import Annotated, Literal

from fastapi import APIRouter, File, Path, UploadFile

from app.api.deps import ModelDep, SettingsDep
from app.errors import ApiError
from app.schemas.batch import BatchResponse
from app.services import batch_service

router = APIRouter(prefix="/api", tags=["batch"])

BYTES_PER_MB = 1024 * 1024
SAMPLES_SUBDIR = "samples"
SampleName = Literal["batch_small", "batch_mixed"]  # whitelist — không bao giờ ghép tên bất kỳ vào đường dẫn


@router.post("/batch", response_model=BatchResponse)
def batch(
    model: ModelDep,
    settings: SettingsDep,
    file: Annotated[UploadFile, File(description="CSV NetFlow gốc, cần đủ 33 cột đặc trưng")],
) -> BatchResponse:
    """Phân loại cả file CSV raw (xử lý trong bộ nhớ); thiếu cột → 422 trước khi đọc dữ liệu."""
    limit = settings.max_upload_mb * BYTES_PER_MB
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise ApiError(413, "PAYLOAD_TOO_LARGE", f"File vượt quá {settings.max_upload_mb} MB")
    return batch_service.run_batch(model, content, max_rows=settings.max_batch_rows)


@router.post("/batch/sample/{name}", response_model=BatchResponse)
def batch_sample(
    name: Annotated[SampleName, Path(description="File mẫu trong backend/data/samples/")],
    model: ModelDep,
    settings: SettingsDep,
) -> BatchResponse:
    """Chạy cùng luồng xử lý như `/api/batch` trên file mẫu có sẵn."""
    path = settings.resolved_data_dir / SAMPLES_SUBDIR / f"{name}.csv"
    return batch_service.run_batch(model, path.read_bytes(), max_rows=settings.max_batch_rows)
