"""Fixture dùng chung và quy tắc skip cho test cần model thật."""

from pathlib import Path

import pandas as pd
import pytest

from app.config import Settings
from app.services.catalog import FEATURE_NAMES
from app.services.model_service import MODEL_FILENAME, ModelService, load_model
from app.services.raw_netflow import repair_frame
from export_samples import default_ml_project

TEST_PARQUET = "test_samples.parquet"


def _real_model_exists() -> bool:
    return (Settings().resolved_model_dir / MODEL_FILENAME).is_file()


def pytest_collection_modifyitems(config, items):
    if _real_model_exists():
        return
    skip_model = pytest.mark.skip(reason="thiếu model.txt — xem backend/models/README.md")
    for item in items:
        if "model" in item.keywords:
            item.add_marker(skip_model)


@pytest.fixture(scope="session")
def ml_project() -> Path:
    """Thư mục ML-project-20261 trên máy; không có thì skip test đối chiếu."""
    path = default_ml_project()
    if not (path / "src/repair.py").is_file():
        pytest.skip("không có ML-project-20261 trên máy")
    return path


@pytest.fixture(scope="session")
def data_dir() -> Path:
    return Settings().resolved_data_dir


@pytest.fixture(scope="session")
def test_frame(data_dir) -> pd.DataFrame:
    """Toàn bộ 207,620 dòng test ở dạng raw (backend/data/test_samples.parquet, có commit)."""
    return pd.read_parquet(data_dir / TEST_PARQUET)


@pytest.fixture(scope="session")
def repaired_frame(test_frame) -> pd.DataFrame:
    """`test_frame` với 33 đặc trưng đã sửa lỗi nProbe, tức là đúng cái đưa vào model."""
    return test_frame.assign(**repair_frame(test_frame[list(FEATURE_NAMES)]))


@pytest.fixture(scope="session")
def real_booster():
    """Nạp model thật một lần cho cả phiên test (chỉ dùng trong test `@pytest.mark.model`)."""
    return load_model(Settings().resolved_model_dir)


@pytest.fixture(scope="session")
def real_service(real_booster) -> ModelService:
    return ModelService(real_booster)
