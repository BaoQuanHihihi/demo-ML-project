"""F4: sự kiện của `GET /api/stream` (docs/05-api.md)."""

from typing import Literal

from pydantic import BaseModel

from app.schemas.common import ClassName

StreamMode = Literal["traffic", "balanced"]


class FlowEvent(BaseModel):
    """`event: flow` — một luồng vừa được phân loại."""

    seq: int  # thứ tự trong lần phát này, từ 1
    ts: str  # lúc phát, ISO 8601 UTC tới mili giây (không phải thời gian của luồng gốc)
    row_id: int
    pred_class: ClassName
    confidence: float
    true_class: ClassName
    is_attack: bool  # pred_class ≠ Benign
