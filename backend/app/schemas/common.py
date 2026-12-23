"""Schema dùng chung: tên lớp, /api/health, /api/meta."""

from typing import Literal

from pydantic import BaseModel

# Trùng `catalog.CLASS_NAMES` (có test đối chiếu); viết tường minh để OpenAPI sinh enum cho frontend.
ClassName = Literal[
    "Benign", "Scanning", "XSS", "DDoS", "Password", "DoS", "Injection", "Backdoor", "MITM", "Ransomware"
]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model: str
    n_iter: int  # số vòng lbfgs của Logistic regression
    n_features: int


class CodeValue(BaseModel):
    value: int | float  # L7_PROTO là số thập phân nDPI (7.178), còn lại là số nguyên
    label: str | None  # PROTOCOL: "TCP"; cờ TCP: "SYN|ACK"; DNS: "A"…; không có tên thì null
    count: int  # số dòng train có giá trị này


class NumericRange(BaseModel):
    min: float
    p1: float
    p50: float
    p99: float
    max: float


class FeatureInfo(BaseModel):
    name: str
    kind: Literal["code", "numerical"]  # code: mã / cờ, form gợi ý giá trị; với model thì cả hai đều là số
    description: str
    max_value: int  # giới hạn trên khi kiểm tra đầu vào (theo bề rộng trường NetFlow)
    values: list[CodeValue] | None  # code: các giá trị đã thấy ở train, tăng dần
    range: NumericRange | None  # numerical: min, p1, p50, p99, max của train


class ClassInfo(BaseModel):
    id: int
    name: ClassName
    color: str  # màu gợi ý, trùng frontend/src/lib/classColors.ts
    is_attack: bool


class MetaResponse(BaseModel):
    model: str
    n_iter: int
    domain_source: str  # tập sinh ra miền giá trị (phần train của dataset.parquet)
    n_train_rows: int
    features: list[FeatureInfo]  # 33 đặc trưng theo thứ tự model
    classes: list[ClassInfo]  # theo class_id
