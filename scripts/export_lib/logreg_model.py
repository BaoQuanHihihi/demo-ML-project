"""Mở pipeline Logistic regression đã lưu của ML-project-20261 và lấy ra các tham số cần để dự đoán."""

import sys
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Any

import joblib
import numpy as np
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.pipeline import Pipeline

from app.services.model_service import INPUT_TRANSFORM, MODEL_KIND

# model.joblib chỉ nhắc tới hàm log1p này theo tên. Import gói `src` thật sẽ kéo theo torch, nên thay
# bằng module rỗng; model lưu với hàm khác (vd bản đối chứng không log1p) sẽ không mở được, đúng ý muốn.
LOG1P_FUNCTION = "frame_log1p_nonnegative"
PICKLED_MODULES = ("src", "src.models", "src.models.preprocessing", "src.models.baseline")


def _log1p_placeholder(X: Any) -> Any:
    raise NotImplementedError("chỉ dùng để mở model.joblib; dự đoán bằng app.services.model_service")


@contextmanager
def _pickle_stubs() -> Iterator[None]:
    saved = {name: sys.modules.get(name) for name in PICKLED_MODULES}
    for name in PICKLED_MODULES:
        module = ModuleType(name)
        setattr(module, LOG1P_FUNCTION, _log1p_placeholder)
        sys.modules[name] = module
    try:
        yield
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def load_pipeline(path: Path) -> Pipeline:
    """Pipeline log1p → StandardScaler → LogisticRegression từ `model.joblib` (file tin cậy của đồ án)."""
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy {path}")
    with _pickle_stubs(), warnings.catch_warnings():
        # Chỉ đọc các mảng tham số, không gọi predict của sklearn, nên khác phiên bản không ảnh hưởng.
        warnings.simplefilter("ignore", InconsistentVersionWarning)
        try:
            pipeline = joblib.load(path)
        except AttributeError as exc:
            raise ValueError(f"{path} không dùng biến đổi log1p mong đợi: {exc}") from exc
    if getattr(pipeline.named_steps["transform"], "func", None) is not _log1p_placeholder:
        raise ValueError(f"{path} không dùng biến đổi log1p mong đợi")
    return pipeline


def model_payload(pipeline: Pipeline, source: str) -> dict[str, Any]:
    """Nội dung model.json: số thực ghi đủ chữ số nên đọc lại đúng từng bit."""
    scaler, clf = pipeline.named_steps["scaler"], pipeline.named_steps["clf"]
    if not np.array_equal(clf.classes_, np.arange(len(clf.classes_))):
        raise ValueError(f"Nhãn lớp phải là 0..K-1 theo thứ tự, nhận {clf.classes_.tolist()}")
    return {
        "model": MODEL_KIND,
        "source": source,
        "input_transform": INPUT_TRANSFORM,
        "solver": clf.solver,
        "C": float(clf.C),
        "max_iter": int(clf.max_iter),
        "n_iter": int(clf.n_iter_.max()),
        "feature_names": [str(name) for name in scaler.feature_names_in_],
        "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(),
        "coef": clf.coef_.tolist(),
        "intercept": clf.intercept_.tolist(),
    }
