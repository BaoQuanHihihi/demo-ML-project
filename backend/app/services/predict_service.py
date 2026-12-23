"""F1: phân loại một luồng raw → schema `PredictResponse` (docs/04-features.md F1, docs/03 mục 4)."""

import pandas as pd

from app.errors import VALIDATION_MESSAGE, ApiError
from app.schemas.flow import ProcessedFeatures
from app.schemas.prediction import (
    ClassProbability,
    PredictRequest,
    PredictResponse,
    ShapContribution,
    ShapExplanation,
    TransformInfo,
)
from app.services.catalog import BENIGN_CLASS, CLASS_NAMES
from app.services.feature_domains import FeatureDomains
from app.services.flow_predictor import Explanation
from app.services.model_service import ModelService
from app.services.raw_netflow import RawConversion, Transform, convert_raw


def _convert(raw: dict[str, float]) -> RawConversion:
    """Sửa lỗi nProbe cho một luồng raw; trường sai (số âm, vượt giới hạn…) → 422 liệt kê mọi trường lỗi."""
    conversion = convert_raw(pd.DataFrame([raw]))
    if conversion.rejected:
        details = [
            {"field": f"features.{issue.field}", "issue": issue.issue, "value": raw[issue.field]}
            for issue in conversion.rejected[0].issues
        ]
        raise ApiError(422, "VALIDATION_ERROR", VALIDATION_MESSAGE, details)
    return conversion


def _first_row(frame: pd.DataFrame) -> dict[str, int | float]:
    """Dòng đầu dưới dạng số Python; đọc theo cột để số nguyên không bị ép thành float."""
    return {str(name): column.iloc[0].item() for name, column in frame.items()}


def predict(model: ModelService, domains: FeatureDomains, request: PredictRequest) -> PredictResponse:
    raw_input = request.features.model_dump()
    conversion = _convert(raw_input)
    raw = _first_row(conversion.raw)
    processed = _first_row(conversion.processed)
    explain_class = None if request.explain_class is None else CLASS_NAMES.index(request.explain_class)
    result = model.predict_flow(
        processed, explain=request.explain, explain_class=explain_class, top_k=request.top_k
    )

    probabilities = sorted(
        (
            ClassProbability(class_id=i, class_name=CLASS_NAMES[i], probability=p)
            for i, p in enumerate(result.probabilities)
        ),
        key=lambda item: (-item.probability, item.class_id),
    )
    predicted = probabilities[0]
    return PredictResponse(
        predicted=predicted,
        is_attack=predicted.class_name != BENIGN_CLASS,
        probabilities=probabilities,
        warnings=domains.unseen_value_warnings(processed),
        processed_features=ProcessedFeatures(**processed),
        transforms=[_transform_info(t) for t in conversion.transforms[0]],
        explanation=None if result.explanation is None else _to_schema(result.explanation, raw),
    )


def _transform_info(transform: Transform) -> TransformInfo:
    return TransformInfo(
        feature=transform.feature,
        raw_value=transform.raw_value,
        processed_value=transform.processed_value,
        rule=transform.rule,
        reason=transform.reason,
    )


def _to_schema(explanation: Explanation, raw: dict[str, float]) -> ShapExplanation:
    """`Contribution.value` là giá trị processed; waterfall hiện giá trị raw kèm giá trị đã xử lý."""
    return ShapExplanation(
        class_name=CLASS_NAMES[explanation.class_id],
        bias=explanation.bias,
        raw_score=explanation.raw_score,
        top=[
            ShapContribution(
                feature=c.feature,
                value=raw[c.feature],
                processed_value=c.value,
                contribution=c.contribution,
            )
            for c in explanation.top
        ],
        others_contribution=explanation.others_contribution,
    )
