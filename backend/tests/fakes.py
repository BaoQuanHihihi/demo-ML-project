"""Model và miền giá trị giả cho test API/meta không cần model thật."""

from types import MappingProxyType

import numpy as np
import pandas as pd

from app.services.catalog import CLASS_NAMES, CODE_FEATURES, FEATURE_NAMES, NUMERICAL_FEATURES
from app.services.feature_domains import FeatureDomains
from app.services.flow_predictor import DEFAULT_TOP_K, FlowPrediction, build_explanation
from app.services.model_service import EXPECTED_SOURCE, INPUT_TRANSFORM, MODEL_KIND

PREDICTED_ID = 3  # DDoS
SEEN_CODES = {
    "PROTOCOL": (6, 17),
    "L7_PROTO": (0.0, 7.0),
    "TCP_FLAGS": (0, 27),
    "CLIENT_TCP_FLAGS": (0, 2, 27),
    "SERVER_TCP_FLAGS": (0, 26, 27),
    "ICMP_TYPE": (0, 2048),
    "DNS_QUERY_TYPE": (0, 1),
    "FTP_COMMAND_RET_CODE": (0, 331),
}


class FakeFlowModel:
    """Thay `ModelService`: ghi lại đặc trưng nhận được; luôn đoán DDoS (xác suất 0.91)."""

    n_iter = 314
    feature_names = FEATURE_NAMES

    def __init__(self) -> None:
        self.flows: list[dict[str, float]] = []

    def predict_flow(
        self, features, *, explain=True, explain_class=None, top_k=DEFAULT_TOP_K
    ) -> FlowPrediction:
        self.flows.append(dict(features))
        probabilities = tuple(0.91 if i == PREDICTED_ID else 0.01 for i in range(len(CLASS_NAMES)))
        if not explain:
            return FlowPrediction(probabilities, None)
        class_id = PREDICTED_ID if explain_class is None else explain_class
        contrib = np.arange(len(FEATURE_NAMES) + 1, dtype=float)[::-1] / 10  # đóng góp giảm dần, bias cuối
        values = [features[name] for name in FEATURE_NAMES]
        return FlowPrediction(
            probabilities, build_explanation(contrib, values, FEATURE_NAMES, class_id, top_k)
        )

    def predict_proba(self, frame: pd.DataFrame) -> np.ndarray:
        """Lớp dự đoán = `OUT_BYTES` mod 10 (cột không bị phép sửa nào đổi), xác suất 0.91."""
        probs = np.full((len(frame), len(CLASS_NAMES)), 0.01)
        probs[np.arange(len(frame)), (frame["OUT_BYTES"].to_numpy() % 10).astype(int)] = 0.91
        return probs


def logreg_payload() -> dict:
    """`model.json` hợp lệ với tham số ngẫu nhiên cố định (không phải model thật)."""
    rng = np.random.default_rng(0)
    n_features, n_classes = len(FEATURE_NAMES), len(CLASS_NAMES)
    return {
        "model": MODEL_KIND,
        "source": EXPECTED_SOURCE,
        "input_transform": INPUT_TRANSFORM,
        "n_iter": 7,
        "feature_names": list(FEATURE_NAMES),
        "scaler_mean": rng.uniform(0, 5, n_features).tolist(),
        "scaler_scale": rng.uniform(0.5, 3, n_features).tolist(),
        "coef": rng.normal(size=(n_classes, n_features)).tolist(),
        "intercept": rng.normal(size=n_classes).tolist(),
    }


def fake_domains() -> FeatureDomains:
    codes = {
        name: {"values": [{"value": c, "label": f"nhãn {c}", "count": 10 + int(c)} for c in SEEN_CODES[name]]}
        for name in CODE_FEATURES
    }
    ranges = {
        name: {"min": 0.0, "p1": 1.0, "p50": 2.0, "p99": 3.0, "max": 4.0} for name in NUMERICAL_FEATURES
    }
    return FeatureDomains(
        source="dataset.parquet (train)",
        n_train_rows=8,
        features=MappingProxyType({**codes, **ranges}),
        seen_codes=MappingProxyType({n: frozenset(map(float, c)) for n, c in SEEN_CODES.items()}),
    )
