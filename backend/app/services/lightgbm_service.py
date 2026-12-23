"""Nạp model LightGBM 33 đặc trưng của ML-project-20261, suy luận và giải thích TreeSHAP.

ĐANG TẠM CẤT: web chạy Logistic regression (`model_service.py`), không module nào của `app` import file này.
Test vẫn chạy để code không hỏng; cách dùng lại: backend/models/README.md.

`model.txt` chỉ chứa cây tới vòng tốt nhất nên `booster.predict` dùng hết số cây trong file. Mọi lời gọi nằm
trong một `threading.Lock`.
"""

import logging
import threading
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.flow_predictor import README_HINT, FlowPredictor, ModelStartupError

logger = logging.getLogger(__name__)

MODEL_FILENAME = "model.txt"
EXPECTED_BEST_ITERATION = 139  # seed 0 của run 20261222-1054_lgbm_e9da166


def load_model(model_dir: Path) -> lgb.Booster:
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


class LightGbmModelService(FlowPredictor):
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
