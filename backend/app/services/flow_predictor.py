"""Phần dùng chung của mọi model: softmax, giải thích một lớp (SHAP) và dự đoán một luồng.

Không chạm thư viện ML nào. `model_service` (Logistic regression, đang chạy) và `lightgbm_service` (tạm cất)
kế thừa `FlowPredictor` và chỉ cài phần tính điểm.
"""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES

README_HINT = "backend/models/README.md"
DEFAULT_TOP_K = 8


class ModelStartupError(RuntimeError):
    """Model thiếu hoặc không khớp đặc tả → backend không được khởi động."""


def softmax(raw: np.ndarray) -> np.ndarray:
    """Softmax theo hàng, ổn định số học (trừ max trước khi lấy mũ)."""
    shifted = np.exp(raw - raw.max(axis=-1, keepdims=True))
    return shifted / shifted.sum(axis=-1, keepdims=True)


@dataclass(frozen=True)
class Contribution:
    feature: str
    value: float
    contribution: float


@dataclass(frozen=True)
class Explanation:
    """SHAP cho một lớp, đơn vị logit: `bias + Σ top + others_contribution = raw_score`."""

    class_id: int
    bias: float
    raw_score: float
    top: tuple[Contribution, ...]
    others_contribution: float


@dataclass(frozen=True)
class FlowPrediction:
    probabilities: tuple[float, ...]  # theo class_id
    explanation: Explanation | None

    @property
    def predicted_id(self) -> int:
        return int(np.argmax(self.probabilities))


def build_explanation(
    contrib_row: np.ndarray,
    values: Sequence[float],
    feature_names: Sequence[str],
    class_id: int,
    top_k: int,
) -> Explanation:
    """Một hàng đóng góp của lớp `class_id` (đóng góp từng đặc trưng + bias ở cuối) → top-k |đóng góp|.

    Bằng nhau về |đóng góp| thì giữ thứ tự đặc trưng (sắp xếp ổn định).
    """
    n_features = len(feature_names)
    if not 1 <= top_k <= n_features:
        raise ValueError(f"top_k phải trong [1, {n_features}], nhận {top_k}")
    contributions = np.asarray(contrib_row[:n_features], dtype=np.float64)
    order = np.argsort(-np.abs(contributions), kind="stable")
    top_idx, rest_idx = order[:top_k], order[top_k:]
    top = tuple(Contribution(feature_names[i], float(values[i]), float(contributions[i])) for i in top_idx)
    return Explanation(
        class_id=class_id,
        bias=float(contrib_row[n_features]),
        raw_score=float(np.sum(contrib_row[: n_features + 1])),
        top=top,
        others_contribution=float(contributions[rest_idx].sum()) if len(rest_idx) else 0.0,
    )


class FlowPredictor(ABC):
    """Model 33 đặc trưng, 10 lớp: lớp con cài `feature_names`, `predict_proba` và `contributions`."""

    @property
    @abstractmethod
    def feature_names(self) -> tuple[str, ...]: ...

    @abstractmethod
    def predict_proba(self, frame: pd.DataFrame) -> np.ndarray:
        """Xác suất `(n, 10)`."""

    @abstractmethod
    def contributions(self, frame: pd.DataFrame) -> np.ndarray:
        """SHAP `(n, 10, 33 + 1)`: `[:, c, :33]` đóng góp, `[:, c, 33]` bias."""

    def predict_flow(
        self,
        features: Mapping[str, float],
        *,
        explain: bool = True,
        explain_class: int | None = None,
        top_k: int = DEFAULT_TOP_K,
    ) -> FlowPrediction:
        """Dự đoán một luồng; `explain_class=None` → giải thích lớp dự đoán."""
        if explain_class is not None and not 0 <= explain_class < len(CLASS_NAMES):
            raise ValueError(f"explain_class phải trong [0, {len(CLASS_NAMES) - 1}], nhận {explain_class}")
        frame = pd.DataFrame([dict(features)])
        probabilities = tuple(float(p) for p in self.predict_proba(frame)[0])
        prediction = FlowPrediction(probabilities=probabilities, explanation=None)
        if not explain:
            return prediction

        class_id = prediction.predicted_id if explain_class is None else explain_class
        values = [features[name] for name in self.feature_names]
        contrib_row = self.contributions(frame)[0, class_id]
        explanation = build_explanation(contrib_row, values, self.feature_names, class_id, top_k)
        return FlowPrediction(probabilities=probabilities, explanation=explanation)
