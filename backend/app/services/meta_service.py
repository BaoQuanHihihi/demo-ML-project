"""`GET /api/meta`: mô tả 33 đặc trưng (kèm miền giá trị train) và 10 lớp cho form F1."""

from app.schemas.common import ClassInfo, CodeValue, FeatureInfo, MetaResponse, NumericRange
from app.services.catalog import (
    BENIGN_CLASS,
    CLASS_COLORS,
    CLASS_NAMES,
    CODE_FEATURES,
    FEATURE_DESCRIPTIONS,
    FEATURE_NAMES,
    MAX_VALUES,
)
from app.services.feature_domains import FeatureDomains


def build_meta(model_name: str, best_iteration: int, domains: FeatureDomains) -> MetaResponse:
    return MetaResponse(
        model=model_name,
        best_iteration=best_iteration,
        domain_source=domains.source,
        n_train_rows=domains.n_train_rows,
        features=[_feature_info(name, domains) for name in FEATURE_NAMES],
        classes=[
            ClassInfo(id=i, name=name, color=CLASS_COLORS[name], is_attack=name != BENIGN_CLASS)
            for i, name in enumerate(CLASS_NAMES)
        ],
    )


def _feature_info(name: str, domains: FeatureDomains) -> FeatureInfo:
    is_code = name in CODE_FEATURES
    return FeatureInfo(
        name=name,
        kind="code" if is_code else "numerical",
        description=FEATURE_DESCRIPTIONS[name],
        max_value=MAX_VALUES[name],
        values=[CodeValue(**item) for item in domains.code_values(name)] if is_code else None,
        range=None if is_code else NumericRange(**domains.numeric_range(name)),
    )
