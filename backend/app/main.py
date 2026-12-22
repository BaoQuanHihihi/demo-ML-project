"""Tạo ứng dụng FastAPI: CORS, lifespan nạp model, handler lỗi, router."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.formparsers import MultiPartParser

from app.api import batch, meta, predict, report, samples, stream
from app.config import Settings, get_settings
from app.errors import register_exception_handlers
from app.services.feature_domains import load_feature_domains
from app.services.model_service import ModelService, load_model
from app.services.report_service import load_report
from app.services.sample_service import SampleService
from app.services.stream_service import StreamService

logger = logging.getLogger(__name__)

FEATURE_DOMAINS_FILE = "feature_domains.json"
TEST_SAMPLES_FILE = "test_samples.parquet"
REPORT_FILE = "report.json"
STATE_NAMES = ("model", "domains", "samples", "report", "stream")


def _clear_state(app: FastAPI) -> None:
    """Chưa nạp hoặc đã tắt: mọi service là None → dependency trả 503."""
    for name in STATE_NAMES:
        setattr(app.state, name, None)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Thiếu/lệch model → ModelStartupError; thiếu dữ liệu sinh sẵn → DataStartupError → uvicorn dừng.
    settings: Settings = app.state.settings
    model = ModelService(load_model(settings.resolved_model_dir))
    data_dir = settings.resolved_data_dir
    domains = load_feature_domains(data_dir / FEATURE_DOMAINS_FILE)
    test_samples = SampleService.from_parquet(data_dir / TEST_SAMPLES_FILE)
    app.state.model, app.state.domains, app.state.samples = model, domains, test_samples
    app.state.report = load_report(data_dir / REPORT_FILE)
    app.state.stream = StreamService(test_samples.frame, model, settings.stream_max_rate)
    logger.info("Đã nạp %d mẫu test và miền giá trị từ %s", test_samples.n_rows, data_dir)
    yield
    _clear_state(app)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="demo-ML-project API", version="0.1.0", lifespan=_lifespan)
    app.state.settings = settings
    # Starlette mặc định đẩy upload > 1 MiB xuống file tạm trên đĩa; docs/04 F3 yêu cầu xử lý trong bộ nhớ.
    MultiPartParser.spool_max_size = settings.max_upload_mb * 1024 * 1024 + 1
    _clear_state(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    for module in (meta, samples, predict, batch, report, stream):
        app.include_router(module.router)
    return app


app = create_app()
