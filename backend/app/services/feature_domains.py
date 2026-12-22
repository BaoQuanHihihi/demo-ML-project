"""Miền giá trị 33 đặc trưng lấy từ train (`feature_domains.json`, docs/03 mục 4.4 và 5)."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from app.services.catalog import CODE_FEATURES, FEATURE_NAMES, NUMERICAL_FEATURES
from app.services.data_files import require_file, require_keys

NUMERIC_RANGE_KEYS = ("min", "p1", "p50", "p99", "max")


@dataclass(frozen=True)
class FeatureDomains:
    source: str
    n_train_rows: int
    features: Mapping[str, Mapping[str, Any]]
    seen_codes: Mapping[str, frozenset[float]]

    def code_values(self, name: str) -> list[dict[str, Any]]:
        return [dict(item) for item in self.features[name]["values"]]

    def numeric_range(self, name: str) -> dict[str, float]:
        domain = self.features[name]
        return {key: float(domain[key]) for key in NUMERIC_RANGE_KEYS}

    def unseen_value_warnings(self, processed: Mapping[str, float]) -> list[str]:
        """Cảnh báo cho mã / cờ **đưa vào model** không có trong train (không chặn dự đoán)."""
        return [
            f"{name} = {processed[name]} chưa từng xuất hiện trong tập train; "
            "mô hình vẫn dự đoán nhưng kết quả có thể kém tin cậy"
            for name in CODE_FEATURES
            if float(processed[name]) not in self.seen_codes[name]
        ]


def load_feature_domains(path: Path) -> FeatureDomains:
    payload = json.loads(require_file(path).read_text(encoding="utf-8"))
    require_keys(payload, ("source", "n_rows", "features"), path)
    features = payload["features"]
    require_keys(features, FEATURE_NAMES, path)
    for name in CODE_FEATURES:
        require_keys(features[name], ("values",), f"{path} [{name}]")
    for name in NUMERICAL_FEATURES:
        require_keys(features[name], NUMERIC_RANGE_KEYS, f"{path} [{name}]")

    seen = {
        name: frozenset(float(item["value"]) for item in features[name]["values"]) for name in CODE_FEATURES
    }
    return FeatureDomains(
        source=str(payload["source"]),
        n_train_rows=int(payload["n_rows"]),
        features=MappingProxyType({name: features[name] for name in FEATURE_NAMES}),
        seen_codes=MappingProxyType(seen),
    )
