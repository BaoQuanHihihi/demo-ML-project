"""`POST /api/predict`: yêu cầu, dự đoán và giải thích SHAP (docs/05-api.md)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ClassName
from app.schemas.flow import ProcessedFeatures, RawFlowFeatures
from app.services.catalog import FEATURE_NAMES
from app.services.flow_predictor import DEFAULT_TOP_K
from app.services.repair import RepairRule


class PredictRequest(BaseModel):
    features: RawFlowFeatures
    explain: bool = True
    explain_class: ClassName | None = None  # null → giải thích lớp dự đoán
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=len(FEATURE_NAMES))


class ClassProbability(BaseModel):
    class_id: int
    class_name: ClassName
    probability: float


class ShapContribution(BaseModel):
    feature: str
    value: float  # giá trị raw như gửi lên
    processed_value: float  # giá trị đã xử lý đưa vào model (khác `value` khi có transform)
    contribution: float  # logit


class ShapExplanation(BaseModel):
    class_name: ClassName  # lớp được giải thích
    unit: Literal["logit"] = "logit"
    bias: float  # giá trị nền của lớp
    raw_score: float  # = bias + Σ contribution
    top: list[ShapContribution]  # sắp theo |contribution| giảm dần
    others_contribution: float  # tổng các đặc trưng ngoài top


class Prediction(BaseModel):
    predicted: ClassProbability  # lớp có xác suất cao nhất
    is_attack: bool  # predicted ≠ Benign
    probabilities: list[ClassProbability]  # 10 phần tử, sắp giảm dần
    warnings: list[str]  # vd mã / cờ chưa thấy ở train


class TransformInfo(BaseModel):
    """Một trường bị phép sửa nProbe đổi giá trị."""

    feature: str
    raw_value: float
    processed_value: float
    rule: RepairRule
    reason: str  # tiếng Việt, vd "PROTOCOL=6, không phải ICMP / ICMPv6"


class PredictResponse(Prediction):
    processed_features: ProcessedFeatures  # đúng thứ tự model
    transforms: list[TransformInfo]  # theo thứ tự đặc trưng của model; trống nếu không trường nào đổi
    explanation: ShapExplanation | None
