"""Chỉ số F3 theo luồng: accuracy, macro-F1, confusion matrix (docs/04 F3)."""

import numpy as np
import pytest
from sklearn.metrics import f1_score

from app.services.batch_metrics import compute_metrics
from app.services.catalog import CLASS_NAMES

TRUE = np.array([0, 0, 1, 1, 3, 3, 3])
PRED = np.array([0, 1, 1, 1, 3, 0, 3])


def test_accuracy_and_macro_f1_match_sklearn():
    metrics = compute_metrics(TRUE, PRED)

    assert metrics.has_labels is True
    assert metrics.accuracy == pytest.approx(5 / 7)
    assert metrics.macro_f1 == pytest.approx(f1_score(TRUE, PRED, average="macro"))


def test_metrics_have_no_flow_weighted_fields():
    fields = set(type(compute_metrics(TRUE, PRED)).model_fields)

    assert fields == {"has_labels", "accuracy", "macro_f1", "per_class", "confusion_matrix"}


def test_per_class_covers_only_classes_seen_and_orders_by_id():
    metrics = compute_metrics(TRUE, PRED)

    assert [item.class_name for item in metrics.per_class] == ["Benign", "Scanning", "DDoS"]
    benign = metrics.per_class[0]
    assert (benign.support, benign.precision, benign.recall) == (2, 0.5, 0.5)


def test_class_only_predicted_is_listed_with_zero_support():
    metrics = compute_metrics(np.array([0, 0]), np.array([0, 5]))

    dos = next(item for item in metrics.per_class if item.class_name == "DoS")
    assert (dos.support, dos.recall, dos.f1) == (0, 0.0, 0.0)


def test_class_absent_everywhere_does_not_drag_macro_f1_down():
    metrics = compute_metrics(np.array([0, 1]), np.array([0, 1]))

    assert metrics.macro_f1 == 1.0


def test_confusion_matrix_is_full_10x10_rows_true_cols_pred():
    matrix = compute_metrics(TRUE, PRED).confusion_matrix

    assert matrix.labels == list(CLASS_NAMES)
    assert len(matrix.counts) == 10 and all(len(row) == 10 for row in matrix.counts)
    assert matrix.counts[0][1] == 1  # Benign thật, đoán Scanning
    assert matrix.counts[3][0] == 1  # DDoS thật, đoán Benign
    assert sum(map(sum, matrix.counts)) == len(TRUE)
