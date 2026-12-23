"""Dựng các phần của report.json từ các run của ML-project-20261 (docs/03 mục 6, docs/05 /api/report)."""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import numpy as np

from export_lib.sources import LOGREG_FULL, LOGREG_TOP

MODEL_LABEL = "Logistic regression"


def confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int) -> np.ndarray:
    """Ma trận nhầm lẫn: hàng = lớp thật, cột = lớp dự đoán."""
    y_true, y_pred = np.asarray(y_true, dtype=np.int64), np.asarray(y_pred, dtype=np.int64)
    if y_true.shape != y_pred.shape:
        raise ValueError(f"y_true {y_true.shape} và y_pred {y_pred.shape} phải cùng kích thước")
    cells = np.bincount(num_classes * y_true + y_pred, minlength=num_classes * num_classes)
    return cells.reshape(num_classes, num_classes)


def f1_recall(counts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """F1 và recall từng lớp từ ma trận nhầm lẫn; mẫu số 0 → 0."""
    counts = np.asarray(counts, dtype=np.float64)
    hits, actual, predicted = np.diag(counts), counts.sum(axis=1), counts.sum(axis=0)
    f1 = np.divide(2 * hits, actual + predicted, out=np.zeros_like(hits), where=actual + predicted > 0)
    recall = np.divide(hits, actual, out=np.zeros_like(hits), where=actual > 0)
    return f1, recall


def mean_std(values: Iterable[float]) -> dict[str, float]:
    """Trung bình và độ lệch chuẩn mẫu (ddof = 1), như `aggregate_seeds` của ML-project-20261."""
    data = np.asarray(list(values), dtype=np.float64)
    return {"mean": float(data.mean()), "std": float(data.std(ddof=1))}


def _seed_matrices(run: Mapping[str, Any]) -> list[np.ndarray]:
    return [np.asarray(seed["confusion_matrix"]) for seed in run["metrics"]["per_seed"].values()]


def _pick(stats: Mapping[str, float]) -> dict[str, float]:
    return {"mean": float(stats["mean"]), "std": float(stats["std"])}


def headline(run: Mapping[str, Any]) -> dict[str, Any]:
    summary = run["metrics"]["summary"]
    recalls = [f1_recall(matrix)[1].mean() for matrix in _seed_matrices(run)]
    return {
        "n_features": len(run["meta"]["features"]),
        "n_seeds": int(summary["n_seeds"]),
        "macro_f1": _pick(summary["macro_f1"]),
        "macro_recall": mean_std(recalls),
        "train_seconds": _pick(summary["train_seconds"]),
        "infer_seconds": _pick(summary["infer_seconds"]),
        "majority_macro_f1": float(run["metrics"]["reference_majority_class"]["macro_f1"]),
    }


def training_info(
    model: Mapping[str, Any], run: Mapping[str, Any], val_macro_f1: float, deployed_seed: int
) -> dict[str, Any]:
    """Cấu hình lấy từ model.json đang phục vụ; điểm val tính lại bằng chính model đó."""
    matrices = _seed_matrices(run)
    return {
        **{key: model[key] for key in ("input_transform", "solver", "C", "max_iter", "n_iter")},
        "val_macro_f1": float(val_macro_f1),
        "test_macro_f1": float(run["metrics"]["per_seed"][str(deployed_seed)]["macro_f1"]),
        "seeds_identical": all(np.array_equal(matrix, matrices[0]) for matrix in matrices),
    }


def comparison(full: Mapping[str, Any], top: Mapping[str, Any]) -> dict[str, Any]:
    """Macro-F1 test của Logistic regression: 33 đặc trưng và top-k."""
    row = {
        "model": MODEL_LABEL,
        "full": _pick(full["metrics"]["summary"]["macro_f1"]),
        "top": _pick(top["metrics"]["summary"]["macro_f1"]),
    }
    return {"top_features": list(top["meta"]["features"]), "rows": [row]}


def per_class_rows(
    full: Mapping[str, Any], top: Mapping[str, Any], class_names: Sequence[str]
) -> list[dict[str, Any]]:
    """F1 / recall từng lớp qua các seed, với 33 đặc trưng và với top-k."""
    full_scores = [f1_recall(matrix) for matrix in _seed_matrices(full)]
    top_scores = [f1_recall(matrix) for matrix in _seed_matrices(top)]
    support = _seed_matrices(full)[0].sum(axis=1)
    return [
        {
            "class_id": cls,
            "class_name": name,
            "n_rows": int(support[cls]),
            "f1_full": mean_std(f1[cls] for f1, _ in full_scores),
            "f1_top": mean_std(f1[cls] for f1, _ in top_scores),
            "recall_full": mean_std(recall[cls] for _, recall in full_scores),
            "recall_top": mean_std(recall[cls] for _, recall in top_scores),
        }
        for cls, name in enumerate(class_names)
    ]


def balanced_mean_abs_shap(contributions: Iterable[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    """mean |SHAP| từng đặc trưng từ các lô `(nhãn, SHAP (n, lớp, đặc trưng))`.

    Trung bình trong từng lớp thật trước rồi mới trung bình các lớp, để lớp đông không lấn át lớp hiếm.
    """
    sums: dict[int, np.ndarray] = {}
    rows: dict[int, int] = {}
    for target, values in contributions:
        per_row = np.abs(values).mean(axis=1)
        for cls in np.unique(target).tolist():
            mask = target == cls
            sums = {**sums, cls: sums.get(cls, 0.0) + per_row[mask].sum(axis=0)}
            rows = {**rows, cls: rows.get(cls, 0) + int(mask.sum())}
    return np.mean([sums[cls] / rows[cls] for cls in sorted(sums)], axis=0)


def shap_ranking(
    mean_abs_shap: np.ndarray, coef: np.ndarray, feature_names: Sequence[str], class_names: Sequence[str]
) -> list[dict[str, Any]]:
    """Đặc trưng theo mean |SHAP| giảm dần, kèm lớp có |hệ số| lớn nhất."""
    order = np.argsort(-mean_abs_shap, kind="stable")
    top_class = np.abs(coef).argmax(axis=0)
    return [
        {
            "rank": rank,
            "feature": str(feature_names[i]),
            "mean_abs_shap": float(mean_abs_shap[i]),
            "top_class": class_names[top_class[i]],
            "top_coefficient": float(coef[top_class[i], i]),
        }
        for rank, i in enumerate(order.tolist(), start=1)
    ]


def assemble_report(
    *,
    runs: Mapping[str, Mapping[str, Any]],
    training: Mapping[str, Any],
    ranking: Sequence[Mapping[str, Any]],
    prepare_summary: Mapping[str, Any],
    class_names: Sequence[str],
    deployed_seed: int,
    model_name: str,
    sources: Mapping[str, str],
) -> dict[str, Any]:
    """report.json theo docs/05. Số test lấy nguyên từ metrics.json."""
    full, top = runs[LOGREG_FULL], runs[LOGREG_TOP]
    folds = {name: sum(counts.values()) for name, counts in prepare_summary["fold_counts"].items()}
    deployed = full["metrics"]["per_seed"][str(deployed_seed)]
    return {
        "meta": {
            "model": model_name,
            "run": sources[LOGREG_FULL],
            "deployed_seed": deployed_seed,
            "class_names": list(class_names),
            "n_csv_rows": int(prepare_summary["rows_before_dedup"]),
            "n_train_rows": folds["train"],
            "n_val_rows": folds["val"],
            "n_test_rows": folds["test"],
            "sources": dict(sources),
        },
        "headline": headline(full),
        "training": dict(training),
        "comparison": comparison(full, top),
        "per_class": per_class_rows(full, top, class_names),
        "confusion_matrix": {"labels": list(class_names), "counts": deployed["confusion_matrix"]},
        "shap_ranking": [dict(row) for row in ranking],
    }
