"""F3: schema `POST /api/batch` (docs/05-api.md)."""

from pydantic import BaseModel

from app.schemas.common import ClassName


class RejectedRow(BaseModel):
    row: int  # vị trí dòng dữ liệu trong file, tính từ 0 (không kể dòng tiêu đề)
    reason: str


class BatchClassMetrics(BaseModel):
    class_name: ClassName
    precision: float
    recall: float
    f1: float
    support: int  # số dòng có nhãn thật là lớp này


class BatchConfusionMatrix(BaseModel):
    labels: list[ClassName]  # đủ 10 lớp, theo class_id
    counts: list[list[int]]  # hàng = lớp thật, cột = lớp dự đoán


class BatchMetrics(BaseModel):
    has_labels: bool
    accuracy: float  # theo luồng: mỗi dòng raw là một luồng
    macro_f1: float
    per_class: list[BatchClassMetrics]  # lớp xuất hiện trong nhãn thật hoặc dự đoán
    confusion_matrix: BatchConfusionMatrix


class BatchRow(BaseModel):
    row: int  # như `RejectedRow.row`
    pred_class: ClassName
    confidence: float
    true_class: ClassName | None
    probabilities: list[float]  # theo class_id
    features: list[int | float]  # 33 giá trị raw (chưa sửa) theo thứ tự FEATURE_NAMES


class BatchResponse(BaseModel):
    n_rows: int
    n_valid: int
    n_rejected: int
    rejected: list[RejectedRow]  # tối đa 20 dòng lỗi đầu tiên
    elapsed_ms: int
    class_distribution: dict[ClassName, int]  # số dòng theo lớp dự đoán, bỏ lớp 0 dòng
    metrics: BatchMetrics | None  # null khi file không có cột `Attack`
    rows: list[BatchRow]
