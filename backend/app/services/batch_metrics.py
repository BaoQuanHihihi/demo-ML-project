"""F3: chỉ số đánh giá cho CSV có nhãn `Attack` (sklearn), tính theo **luồng** (mỗi dòng raw = một luồng).

Macro-F1 lấy trung bình trên các lớp có trong nhãn thật hoặc dự đoán (mặc định của sklearn) — lớp không
xuất hiện ở đâu thì không kéo điểm xuống 0.
"""

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

from app.schemas.batch import BatchClassMetrics, BatchConfusionMatrix, BatchMetrics
from app.services.catalog import CLASS_NAMES

ALL_CLASS_IDS = list(range(len(CLASS_NAMES)))


def _per_class(true_ids: np.ndarray, pred_ids: np.ndarray) -> list[BatchClassMetrics]:
    present = sorted(set(true_ids.tolist()) | set(pred_ids.tolist()))
    precision, recall, f1, support = precision_recall_fscore_support(
        true_ids, pred_ids, labels=present, average=None, zero_division=0
    )
    return [
        BatchClassMetrics(
            class_name=CLASS_NAMES[class_id],
            precision=float(precision[i]),
            recall=float(recall[i]),
            f1=float(f1[i]),
            support=int(support[i]),
        )
        for i, class_id in enumerate(present)
    ]


def compute_metrics(true_ids: np.ndarray, pred_ids: np.ndarray) -> BatchMetrics:
    counts = confusion_matrix(true_ids, pred_ids, labels=ALL_CLASS_IDS)
    return BatchMetrics(
        has_labels=True,
        accuracy=float(accuracy_score(true_ids, pred_ids)),
        macro_f1=float(f1_score(true_ids, pred_ids, average="macro", zero_division=0)),
        per_class=_per_class(true_ids, pred_ids),
        confusion_matrix=BatchConfusionMatrix(labels=list(CLASS_NAMES), counts=counts.tolist()),
    )
