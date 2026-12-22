"""Nạp model LightGBM 33 đặc trưng của ML-project-20261, suy luận và giải thích TreeSHAP.

Đây là nơi duy nhất của backend chạm vào LightGBM. `model.txt` chỉ chứa cây tới vòng tốt nhất nên
`booster.predict` dùng hết số cây trong file. Mọi lời gọi nằm trong một `threading.Lock`
(docs/02-architecture.md mục 4.2, docs/03-model-and-data.md mục 7).
"""

import logging
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES

logger = logging.getLogger(__name__)

MODEL_FILENAME = "model.txt"
README_HINT = "backend/models/README.md"

EXPECTED_BEST_ITERATION = 139  # seed 0 của run 20261222-1054_lgbm_e9da166
DEFAULT_TOP_K = 8


class ModelStartupError(RuntimeError):
    """Model thiếu hoặc không khớp đặc tả → backend không được khởi động."""


def load_model(model_dir: Path) -> lgb.Booster:
    """Nạp `model.txt` từ `model_dir` rồi kiểm tra 33 đặc trưng, 10 lớp và số vòng boosting."""
    model_path = Path(model_dir) / MODEL_FILENAME
    if not model_path.is_file():
        raise ModelStartupError(
            f"Không tìm thấy {MODEL_FILENAME} tại {model_path}. "
            f"Hãy copy model LightGBM 33 đặc trưng từ ML-project-20261 — xem {README_HINT}."
        )

    try:
        booster = lgb.Booster(model_file=str(model_path))
    except Exception as exc:
        raise ModelStartupError(f"Không nạp được model {model_path}: {exc}. Xem {README_HINT}.") from exc

    _validate(booster, model_path)
    logger.info("Đã nạp model %s (best_iteration=%d)", model_path, booster.current_iteration())
    return booster


def _validate(booster: lgb.Booster, model_path: Path) -> None:
    names = booster.feature_name()
    if names != list(FEATURE_NAMES):
        raise ModelStartupError(
            f"Đặc trưng của {model_path} không khớp 33 đặc trưng theo đúng thứ tự "
            f"(docs/03-model-and-data.md). Nhận được {len(names)} đặc trưng: {names}. "
            f"Có thể bạn đã copy nhầm model (vd bản top-8) — xem {README_HINT}."
        )
    n_classes = booster.num_model_per_iteration()
    if n_classes != len(CLASS_NAMES):
        raise ModelStartupError(
            f"{model_path} có {n_classes} lớp, mong đợi {len(CLASS_NAMES)}. Xem {README_HINT}."
        )
    if booster.current_iteration() != EXPECTED_BEST_ITERATION:
        raise ModelStartupError(
            f"{model_path} có {booster.current_iteration()} vòng boosting, mong đợi "
            f"{EXPECTED_BEST_ITERATION} (seed 0). Có thể bạn đã copy nhầm seed. Xem {README_HINT}."
        )


# ------------------------------------------------------------------ suy luận + TreeSHAP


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
    """TreeSHAP cho một lớp, đơn vị logit: `bias + Σ top + others_contribution = raw_score`."""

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
    """Một hàng `pred_contrib` của lớp `class_id` (đóng góp từng đặc trưng + bias ở cuối) → top-k |đóng góp|.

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


class ModelService:
    """Bọc `lgb.Booster`: khóa quanh `booster.predict`, đầu vào là ma trận float64 đúng thứ tự model."""

    def __init__(self, booster: lgb.Booster) -> None:
        self._booster = booster
        self._feature_names = tuple(booster.feature_name())
        self._lock = threading.Lock()

    @property
    def best_iteration(self) -> int:
        return int(self._booster.current_iteration())

    @property
    def feature_names(self) -> tuple[str, ...]:
        return self._feature_names

    def _booster_predict(self, frame: pd.DataFrame, **kwargs: bool) -> np.ndarray:
        # float64 như lúc huấn luyện: L7_PROTO là số thực nên LightGBM đọc cả bảng thành float64.
        X = frame[list(self._feature_names)].to_numpy(np.float64)
        with self._lock:
            return np.asarray(self._booster.predict(X, **kwargs))

    def predict_proba(self, frame: pd.DataFrame) -> np.ndarray:
        """Xác suất `(n, 10)`."""
        return self._booster_predict(frame)

    def raw_scores(self, frame: pd.DataFrame) -> np.ndarray:
        """Raw margin (logit) `(n, 10)`."""
        return self._booster_predict(frame, raw_score=True)

    def contributions(self, frame: pd.DataFrame) -> np.ndarray:
        """TreeSHAP `(n, 10, 33 + 1)`: `[:, c, :33]` đóng góp, `[:, c, 33]` bias."""
        flat = self._booster_predict(frame, pred_contrib=True)
        return flat.reshape(len(frame), len(CLASS_NAMES), len(self._feature_names) + 1)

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
        values = [features[name] for name in self._feature_names]
        contrib_row = self.contributions(frame)[0, class_id]
        explanation = build_explanation(contrib_row, values, self._feature_names, class_id, top_k)
        return FlowPrediction(probabilities=probabilities, explanation=explanation)
