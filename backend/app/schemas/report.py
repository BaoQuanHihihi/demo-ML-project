"""Schema `GET /api/report` (docs/05-api.md): số liệu đánh giá đọc từ `report.json`."""

from pydantic import BaseModel

from app.schemas.common import ClassName


class MeanStd(BaseModel):
    """Trung bình và độ lệch chuẩn mẫu (ddof = 1) qua các seed."""

    mean: float
    std: float


class ReportMeta(BaseModel):
    model: str
    run: str  # thư mục run của model đang phục vụ, trong ML-project-20261
    deployed_seed: int
    class_names: list[ClassName]
    n_csv_rows: int  # số dòng CSV gốc, trước khi khử trùng lặp
    n_train_rows: int
    n_val_rows: int
    n_test_rows: int
    sources: dict[str, str]


class Headline(BaseModel):
    """LightGBM 33 đặc trưng trên tập test, gộp qua các seed."""

    n_features: int
    n_seeds: int
    macro_f1: MeanStd
    macro_recall: MeanStd
    train_seconds: MeanStd
    infer_seconds: MeanStd  # thời gian dự đoán cả tập test
    majority_macro_f1: float  # mức sàn: luôn đoán lớp đông nhất


class SeedResult(BaseModel):
    seed: int
    best_iteration: int
    val_macro_f1: float
    test_macro_f1: float
    deployed: bool


class ModelComparison(BaseModel):
    model: str
    full: MeanStd  # macro-F1 test với 33 đặc trưng
    top: MeanStd  # macro-F1 test với top-k TreeSHAP


class Comparison(BaseModel):
    top_features: list[str]  # theo hạng TreeSHAP
    rows: list[ModelComparison]  # macro-F1 giảm dần


class PerClassMetrics(BaseModel):
    """LightGBM trên tập test, gộp qua các seed."""

    class_id: int
    class_name: ClassName
    n_rows: int
    f1_full: MeanStd
    f1_top: MeanStd
    recall_full: MeanStd
    recall_top: MeanStd


class ConfusionMatrix(BaseModel):
    """Của đúng model đang phục vụ (một seed)."""

    labels: list[ClassName]
    counts: list[list[int]]  # hàng = lớp thật, cột = lớp dự đoán


class KCurvePoint(BaseModel):
    k: int
    macro_f1: MeanStd  # trên tập val


class ShapRankingItem(BaseModel):
    rank: int
    feature: str
    mean_abs_shap: float


class GainItem(BaseModel):
    feature: str
    gain_pct: float


class ReportResponse(BaseModel):
    meta: ReportMeta
    headline: Headline
    seeds: list[SeedResult]
    comparison: Comparison
    per_class: list[PerClassMetrics]
    confusion_matrix: ConfusionMatrix
    k_curve: list[KCurvePoint]
    shap_ranking: list[ShapRankingItem]
    gain_importance: list[GainItem]
