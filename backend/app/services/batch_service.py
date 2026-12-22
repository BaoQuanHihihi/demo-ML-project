"""F3: phân loại hàng loạt từ CSV raw (docs/04 F3, docs/05 `/api/batch`).

Không ghi gì xuống đĩa; cả lô dự đoán bằng một lần gọi `ModelService.predict_proba`.
"""

import time

import numpy as np

from app.schemas.batch import BatchResponse, BatchRow
from app.services.batch_metrics import compute_metrics
from app.services.batch_parse import ParsedBatch, parse_batch
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.model_service import ModelService


def _distribution(pred_ids: np.ndarray) -> dict[str, int]:
    counts = np.bincount(pred_ids, minlength=len(CLASS_NAMES))
    return {CLASS_NAMES[i]: int(n) for i, n in enumerate(counts) if n > 0}


def _rows(parsed: ParsedBatch, probabilities: np.ndarray, pred_ids: np.ndarray) -> list[BatchRow]:
    true_ids = parsed.label_ids
    # Gom theo cột để giữ kiểu: số nguyên ra int, chỉ L7_PROTO ra float.
    raw_values = list(zip(*(parsed.raw[name].tolist() for name in FEATURE_NAMES), strict=True))
    return [
        BatchRow(
            row=int(parsed.row_numbers[i]),
            pred_class=CLASS_NAMES[pred_ids[i]],
            confidence=float(probabilities[i, pred_ids[i]]),
            true_class=None if true_ids is None else CLASS_NAMES[true_ids[i]],
            probabilities=probabilities[i].tolist(),
            features=list(raw_values[i]),
        )
        for i in range(parsed.n_valid)
    ]


def run_batch(model: ModelService, raw: bytes, *, max_rows: int) -> BatchResponse:
    started = time.perf_counter()
    parsed = parse_batch(raw, max_rows=max_rows)
    probabilities = model.predict_proba(parsed.features)
    pred_ids = probabilities.argmax(axis=1)
    metrics = None if parsed.label_ids is None else compute_metrics(parsed.label_ids, pred_ids)
    rows = _rows(parsed, probabilities, pred_ids)
    return BatchResponse(
        n_rows=parsed.n_rows,
        n_valid=parsed.n_valid,
        n_rejected=parsed.n_rejected,
        rejected=list(parsed.rejected),
        elapsed_ms=int((time.perf_counter() - started) * 1000),
        class_distribution=_distribution(pred_ids),
        metrics=metrics,
        rows=rows,
    )
