"""Nạp model Logistic regression 33 đặc trưng của ML-project-20261, suy luận và giải thích SHAP tuyến tính.

`model.json` do `make model` xuất từ `model.joblib`: chỉ có tham số (trung bình / độ lệch chuẩn của
StandardScaler, hệ số, bias), nên backend không mở pickle và không phụ thuộc phiên bản scikit-learn.
Mọi phép tính chỉ đọc mảng numpy bất biến nên không cần khóa (docs/02 mục 4.2, docs/03 mục 7).
"""

import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.flow_predictor import README_HINT, FlowPredictor, ModelStartupError, softmax

logger = logging.getLogger(__name__)

MODEL_FILENAME = "model.json"
MODEL_KIND = "logreg"
INPUT_TRANSFORM = "log1p"
EXPECTED_SOURCE = "runs/logreg/20261222-1051_logreg_e9da166/seed_0"


@dataclass(frozen=True)
class LogisticModel:
    """Tham số của pipeline log1p → StandardScaler → LogisticRegression (softmax 10 lớp)."""

    feature_names: tuple[str, ...]
    mean: np.ndarray  # (33,)
    scale: np.ndarray  # (33,)
    coef: np.ndarray  # (10, 33), trên giá trị đã chuẩn hóa
    intercept: np.ndarray  # (10,)
    n_iter: int  # số vòng lbfgs tới khi hội tụ


def load_model(model_dir: Path) -> LogisticModel:
    """Nạp `model.json` từ `model_dir` rồi kiểm tra nguồn, 33 đặc trưng, 10 lớp và các tham số."""
    model_path = Path(model_dir) / MODEL_FILENAME
    if not model_path.is_file():
        raise ModelStartupError(
            f"Không tìm thấy {MODEL_FILENAME} tại {model_path}. "
            f"Hãy tạo model Logistic regression bằng `make model` — xem {README_HINT}."
        )
    try:
        payload = json.loads(model_path.read_text(encoding="utf-8"))
        _validate_identity(payload, model_path)
        model = _parse(payload)
    except (KeyError, TypeError, ValueError) as exc:
        raise ModelStartupError(f"Không nạp được model {model_path}: {exc!r}. Xem {README_HINT}.") from exc
    _validate_parameters(model, model_path)
    logger.info("Đã nạp model %s (n_iter=%d)", model_path, model.n_iter)
    return model


def _parse(payload: Mapping[str, Any]) -> LogisticModel:
    return LogisticModel(
        feature_names=tuple(payload["feature_names"]),
        mean=_frozen_array(payload["scaler_mean"]),
        scale=_frozen_array(payload["scaler_scale"]),
        coef=_frozen_array(payload["coef"]),
        intercept=_frozen_array(payload["intercept"]),
        n_iter=int(payload["n_iter"]),
    )


def _frozen_array(values: Any) -> np.ndarray:
    array = np.array(values, dtype=np.float64)
    array.setflags(write=False)
    return array


def _validate_identity(payload: Mapping[str, Any], model_path: Path) -> None:
    if (payload["model"], payload["input_transform"]) != (MODEL_KIND, INPUT_TRANSFORM):
        raise ModelStartupError(
            f"{model_path} là model {payload['model']!r} với biến đổi {payload['input_transform']!r}, "
            f"mong đợi {MODEL_KIND!r} với {INPUT_TRANSFORM!r}. Xem {README_HINT}."
        )
    names = payload["feature_names"]
    if names != list(FEATURE_NAMES):
        raise ModelStartupError(
            f"Đặc trưng của {model_path} không khớp 33 đặc trưng theo đúng thứ tự "
            f"(docs/03-model-and-data.md). Nhận được {len(names)} đặc trưng: {names}. "
            f"Có thể bạn đã lấy nhầm model (vd bản top-8) — xem {README_HINT}."
        )
    if payload["source"] != EXPECTED_SOURCE:
        raise ModelStartupError(
            f"{model_path} lấy từ {payload['source']}, mong đợi {EXPECTED_SOURCE}. Xem {README_HINT}."
        )


def _validate_parameters(model: LogisticModel, model_path: Path) -> None:
    n_features, n_classes = len(FEATURE_NAMES), len(CLASS_NAMES)
    if len(model.coef) != n_classes:
        raise ModelStartupError(
            f"{model_path} có {len(model.coef)} lớp, mong đợi {n_classes}. Xem {README_HINT}."
        )
    expected = {
        "scaler_mean": (model.mean, (n_features,)),
        "scaler_scale": (model.scale, (n_features,)),
        "coef": (model.coef, (n_classes, n_features)),
        "intercept": (model.intercept, (n_classes,)),
    }
    for name, (array, shape) in expected.items():
        if array.shape != shape or not np.isfinite(array).all():
            raise ModelStartupError(
                f"{model_path}: {name} phải có kích thước {shape} và toàn số hữu hạn, "
                f"nhận {array.shape}. Xem {README_HINT}."
            )
    if not (model.scale > 0).all():
        raise ModelStartupError(f"{model_path}: scaler_scale phải > 0. Xem {README_HINT}.")


class ModelService(FlowPredictor):
    """Suy luận Logistic regression; đầu vào là bảng 33 đặc trưng đã sửa lỗi nProbe, cột theo tên."""

    def __init__(self, model: LogisticModel) -> None:
        self._model = model

    @property
    def n_iter(self) -> int:
        return self._model.n_iter

    @property
    def feature_names(self) -> tuple[str, ...]:
        return self._model.feature_names

    @property
    def coefficients(self) -> np.ndarray:
        """Hệ số `(10, 33)` trên giá trị đã chuẩn hóa (chỉ đọc)."""
        return self._model.coef

    def _standardize(self, frame: pd.DataFrame) -> np.ndarray:
        X = frame[list(self.feature_names)].to_numpy(np.float64)
        return (np.log1p(X) - self._model.mean) / self._model.scale

    def raw_scores(self, frame: pd.DataFrame) -> np.ndarray:
        return self._standardize(frame) @ self._model.coef.T + self._model.intercept

    def predict_proba(self, frame: pd.DataFrame) -> np.ndarray:
        return softmax(self.raw_scores(frame))

    def contributions(self, frame: pd.DataFrame) -> np.ndarray:
        per_feature = self._standardize(frame)[:, None, :] * self._model.coef[None, :, :]
        bias = np.broadcast_to(self._model.intercept[None, :, None], (*per_feature.shape[:2], 1))
        return np.concatenate([per_feature, bias], axis=2)
