"""Lấy một mẫu từ tập test (`test_samples.parquet`, docs/05 `GET /api/samples`), dạng raw của CSV gốc."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from app.services.catalog import FEATURE_NAMES
from app.services.data_files import require_file, require_keys

REQUIRED_COLUMNS: tuple[str, ...] = ("row_id", *FEATURE_NAMES, "target", "flow_count", "pred")


class SampleNotFoundError(LookupError):
    """Không có mẫu test thỏa điều kiện lọc."""


@dataclass(frozen=True)
class Sample:
    row_id: int
    features: dict[str, int | float]  # 33 cột như CSV gốc, chưa sửa lỗi nProbe
    true_class_id: int
    predicted_class_id: int
    flow_count: int


class SampleService:
    """Giữ tập test trong bộ nhớ và chọn mẫu theo (lớp, bị đoán sai)."""

    def __init__(self, frame: pd.DataFrame) -> None:
        require_keys(frame.columns, REQUIRED_COLUMNS, "test_samples.parquet")
        self._frame = frame.reset_index(drop=True)
        self._targets = self._frame["target"].to_numpy()
        self._wrong = self._frame["pred"].to_numpy() != self._targets

    @classmethod
    def from_parquet(cls, path: Path) -> SampleService:
        return cls(pd.read_parquet(require_file(path), columns=list(REQUIRED_COLUMNS)))

    @property
    def frame(self) -> pd.DataFrame:
        """Cả tập test, dùng chung với `StreamService`; chỉ đọc."""
        return self._frame

    @property
    def n_rows(self) -> int:
        return len(self._frame)

    def _candidates(self, class_id: int | None, misclassified: bool) -> np.ndarray:
        mask = np.ones(len(self._frame), dtype=bool)
        if class_id is not None:
            mask &= self._targets == class_id
        if misclassified:
            mask &= self._wrong
        return np.flatnonzero(mask)

    def draw(
        self, class_id: int | None = None, misclassified: bool = False, seed: int | None = None
    ) -> Sample:
        """Mẫu ngẫu nhiên (đều) trong các mẫu thỏa điều kiện; cùng `seed` → cùng mẫu."""
        candidates = self._candidates(class_id, misclassified)
        if candidates.size == 0:
            raise SampleNotFoundError(
                f"Không có mẫu test thỏa điều kiện (class_id={class_id}, misclassified={misclassified})"
            )
        position = candidates[np.random.default_rng(seed).integers(candidates.size)]
        return self._to_sample(position)

    def get(self, row_id: int) -> Sample:
        """Đúng dòng test có `row_id` này (vd một sự kiện của `/api/stream`)."""
        positions = np.flatnonzero(self._frame["row_id"].to_numpy() == row_id)
        if positions.size == 0:
            raise SampleNotFoundError(f"Không có dòng test nào có row_id={row_id}")
        return self._to_sample(positions[0])

    def _to_sample(self, position: int) -> Sample:
        # Đọc theo cột: lấy cả dòng sẽ ép mọi số nguyên thành float vì L7_PROTO là float.
        row = {name: self._frame[name].iloc[position].item() for name in REQUIRED_COLUMNS}
        return Sample(
            row_id=row["row_id"],
            features={name: row[name] for name in FEATURE_NAMES},
            true_class_id=row["target"],
            predicted_class_id=row["pred"],
            flow_count=row["flow_count"],
        )
