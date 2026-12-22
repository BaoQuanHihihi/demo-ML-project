"""Cấu hình ứng dụng (docs/02-architecture.md, mục 4.3)."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Đọc từ biến môi trường / `backend/.env`. Đường dẫn tương đối tính từ `backend/`."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    model_dir: Path = Path("models/lightgbm-33")
    data_dir: Path = Path("data")
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    max_upload_mb: int = 20
    max_batch_rows: int = 50_000
    stream_max_rate: int = Field(default=50, ge=1)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def resolved_model_dir(self) -> Path:
        return _resolve(self.model_dir)

    @property
    def resolved_data_dir(self) -> Path:
        return _resolve(self.data_dir)


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else BACKEND_DIR / path


@lru_cache
def get_settings() -> Settings:
    return Settings()
