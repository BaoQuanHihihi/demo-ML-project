"""Dựng các phần của report.json từ các run của ML-project-20261 (docs/03 mục 6, docs/05 /api/report)."""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd

from export_lib.sources import LGBM_FULL, LGBM_TOP

MODEL_LABELS = {"lgbm": "LightGBM", "rf": "Random Forest", "mlp": "MLP", "logreg": "Logistic regression"}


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


def seed_rows(
    run: Mapping[str, Any], summaries: Mapping[int, Mapping[str, Any]], deployed_seed: int
) -> list[dict[str, Any]]:
    return [
        {
            "seed": int(seed),
            "best_iteration": int(summaries[int(seed)]["best_iteration"]),
            "val_macro_f1": float(summaries[int(seed)]["val_macro_f1_best_iteration"]),
            "test_macro_f1": float(result["macro_f1"]),
            "deployed": int(seed) == deployed_seed,
        }
        for seed, result in run["metrics"]["per_seed"].items()
    ]


def comparison(runs: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Macro-F1 test của 4 mô hình: 33 đặc trưng và top-k TreeSHAP."""
    top_features = runs[LGBM_TOP]["meta"]["features"]
    rows = []
    for key, label in MODEL_LABELS.items():
        full, top = runs[f"{key}_full"], runs[f"{key}_top"]
        if sorted(top["meta"]["features"]) != sorted(top_features):
            raise ValueError(f"{label}: run top-k dùng bộ đặc trưng khác LightGBM")
        rows.append(
            {
                "model": label,
                "full": _pick(full["metrics"]["summary"]["macro_f1"]),
                "top": _pick(top["metrics"]["summary"]["macro_f1"]),
            }
        )
    rows.sort(key=lambda row: -row["full"]["mean"])
    return {"top_features": list(top_features), "rows": rows}


def per_class_rows(
    full: Mapping[str, Any], top: Mapping[str, Any], class_names: Sequence[str]
) -> list[dict[str, Any]]:
    """F1 / recall từng lớp của LightGBM qua các seed, với 33 đặc trưng và với top-k."""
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


def k_curve(table: pd.DataFrame) -> list[dict[str, Any]]:
    """Macro-F1 val theo số đặc trưng k (thứ hạng TreeSHAP), k tăng dần."""
    ordered = table.sort_values("k")
    return [
        {"k": int(row.k), "macro_f1": {"mean": float(row.macro_f1_mean), "std": float(row.macro_f1_std)}}
        for row in ordered.itertuples(index=False)
    ]


def shap_ranking(table: pd.DataFrame) -> list[dict[str, Any]]:
    ordered = table.sort_values("rank")
    return [
        {"rank": int(row.rank), "feature": str(row.feature), "mean_abs_shap": float(row.mean_abs_shap)}
        for row in ordered.itertuples(index=False)
    ]


def gain_importance(summary: Mapping[str, Any]) -> list[dict[str, Any]]:
    """% gain của model đang phục vụ, giảm dần."""
    gains = summary["feature_importance_gain"]
    total = sum(gains.values())
    ordered = sorted(gains.items(), key=lambda item: -item[1])
    return [{"feature": name, "gain_pct": 100 * float(gain) / total} for name, gain in ordered]


def assemble_report(
    *,
    runs: Mapping[str, Mapping[str, Any]],
    seed_summaries: Mapping[int, Mapping[str, Any]],
    prepare_summary: Mapping[str, Any],
    k_curve_table: pd.DataFrame,
    shap_table: pd.DataFrame,
    class_names: Sequence[str],
    deployed_seed: int,
    model_name: str,
    sources: Mapping[str, str],
) -> dict[str, Any]:
    """report.json theo docs/05. Số test lấy nguyên từ metrics.json; đường cong k là số val."""
    full = runs[LGBM_FULL]
    folds = {name: sum(counts.values()) for name, counts in prepare_summary["fold_counts"].items()}
    deployed = full["metrics"]["per_seed"][str(deployed_seed)]
    return {
        "meta": {
            "model": model_name,
            "run": sources[LGBM_FULL],
            "deployed_seed": deployed_seed,
            "class_names": list(class_names),
            "n_csv_rows": int(prepare_summary["rows_before_dedup"]),
            "n_train_rows": folds["train"],
            "n_val_rows": folds["val"],
            "n_test_rows": folds["test"],
            "sources": dict(sources),
        },
        "headline": headline(full),
        "seeds": seed_rows(full, seed_summaries, deployed_seed),
        "comparison": comparison(runs),
        "per_class": per_class_rows(full, runs[LGBM_TOP], class_names),
        "confusion_matrix": {"labels": list(class_names), "counts": deployed["confusion_matrix"]},
        "k_curve": k_curve(k_curve_table),
        "shap_ranking": shap_ranking(shap_table),
        "gain_importance": gain_importance(seed_summaries[deployed_seed]),
    }
