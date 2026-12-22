"""Test dựng report.json (scripts/export_lib/report.py) từ run giả."""

import numpy as np
import pandas as pd
import pytest

from export_lib.report import (
    assemble_report,
    comparison,
    confusion_matrix,
    f1_recall,
    gain_importance,
    headline,
    k_curve,
    mean_std,
    per_class_rows,
    seed_rows,
    shap_ranking,
)

CLASSES = ["Benign", "DDoS"]
SEED_0 = [[8, 2], [1, 9]]
SEED_1 = [[10, 0], [5, 5]]


def _run(features: list[str], matrices=(SEED_0, SEED_1)) -> dict:
    f1s = [f1_recall(np.array(m))[0].mean() for m in matrices]
    return {
        "meta": {"features": features},
        "metrics": {
            "summary": {
                "n_seeds": len(matrices),
                "macro_f1": mean_std(f1s),
                "train_seconds": {"mean": 80.0, "std": 8.0},
                "infer_seconds": {"mean": 4.0, "std": 1.0},
            },
            "reference_majority_class": {"macro_f1": 0.33},
            "per_seed": {
                str(i): {"macro_f1": f1, "confusion_matrix": m}
                for i, (f1, m) in enumerate(zip(f1s, matrices, strict=True))
            },
        },
    }


@pytest.fixture
def runs() -> dict[str, dict]:
    keys = ("lgbm", "rf", "mlp", "logreg")
    return {f"{k}_full": _run(["A", "B", "C"]) for k in keys} | {f"{k}_top": _run(["B", "A"]) for k in keys}


@pytest.fixture
def summaries() -> dict[int, dict]:
    return {
        0: {"best_iteration": 139, "val_macro_f1_best_iteration": 0.79,
            "feature_importance_gain": {"A": 1.0, "B": 3.0}},
        1: {"best_iteration": 96, "val_macro_f1_best_iteration": 0.78,
            "feature_importance_gain": {"A": 9.0, "B": 1.0}},
    }  # fmt: skip


class TestConfusionMatrix:
    def test_rows_are_true_classes(self):
        assert confusion_matrix([0, 0, 1], [0, 1, 1], 2).tolist() == [[1, 1], [0, 1]]

    def test_absent_classes_still_have_a_row(self):
        assert confusion_matrix([0], [0], 3).shape == (3, 3)

    def test_length_mismatch_is_an_error(self):
        with pytest.raises(ValueError, match="cùng kích thước"):
            confusion_matrix([0, 1], [0], 2)


class TestScores:
    def test_f1_and_recall_per_class(self):
        f1, recall = f1_recall(np.array(SEED_0))

        assert f1.tolist() == pytest.approx([16 / 19, 18 / 21])
        assert recall.tolist() == pytest.approx([0.8, 0.9])

    def test_class_never_seen_nor_predicted_scores_zero(self):
        f1, recall = f1_recall(np.array([[3, 0], [0, 0]]))

        assert (f1[1], recall[1]) == (0.0, 0.0)

    def test_std_is_the_sample_standard_deviation(self):
        assert mean_std([1.0, 3.0]) == {"mean": 2.0, "std": pytest.approx(2**0.5)}


def test_headline_reads_the_run_summary(runs):
    result = headline(runs["lgbm_full"])

    assert (result["n_features"], result["n_seeds"], result["majority_macro_f1"]) == (3, 2, 0.33)
    assert result["macro_f1"] == runs["lgbm_full"]["metrics"]["summary"]["macro_f1"]
    assert result["macro_recall"]["mean"] == pytest.approx((0.85 + 0.75) / 2)


def test_seed_rows_mark_only_the_deployed_seed(runs, summaries):
    rows = seed_rows(runs["lgbm_full"], summaries, deployed_seed=1)

    assert [(r["seed"], r["best_iteration"], r["deployed"]) for r in rows] == [(0, 139, False), (1, 96, True)]


class TestComparison:
    def test_models_are_sorted_by_full_feature_score(self, runs):
        better = _run(["A", "B", "C"], matrices=([[10, 0], [0, 10]], [[10, 0], [0, 10]]))

        result = comparison({**runs, "rf_full": better})

        assert result["rows"][0]["model"] == "Random Forest"
        assert len(result["rows"]) == 4
        assert result["top_features"] == ["B", "A"]

    def test_all_top_runs_must_share_one_feature_set(self, runs):
        with pytest.raises(ValueError, match="MLP"):
            comparison({**runs, "mlp_top": _run(["A", "C"])})


def test_per_class_rows_aggregate_over_seeds(runs):
    rows = per_class_rows(runs["lgbm_full"], runs["lgbm_top"], CLASSES)

    assert [(r["class_id"], r["class_name"], r["n_rows"]) for r in rows] == [
        (0, "Benign", 10),
        (1, "DDoS", 10),
    ]
    assert rows[1]["recall_full"]["mean"] == pytest.approx(0.7)
    assert rows[1]["recall_full"]["std"] == pytest.approx(np.std([0.9, 0.5], ddof=1))


def test_k_curve_ascends_by_k():
    table = pd.DataFrame({"k": [33, 8], "macro_f1_mean": [0.785, 0.776], "macro_f1_std": [0.002, 0.004]})

    assert k_curve(table) == [
        {"k": 8, "macro_f1": {"mean": 0.776, "std": 0.004}},
        {"k": 33, "macro_f1": {"mean": 0.785, "std": 0.002}},
    ]


def test_shap_ranking_follows_rank():
    table = pd.DataFrame({"rank": [2, 1], "feature": ["B", "A"], "mean_abs_shap": [0.1, 0.5]})

    assert [row["feature"] for row in shap_ranking(table)] == ["A", "B"]


def test_gain_is_a_descending_percentage(summaries):
    assert gain_importance(summaries[0]) == [
        {"feature": "B", "gain_pct": 75.0},
        {"feature": "A", "gain_pct": 25.0},
    ]


def test_assembled_report_uses_the_deployed_seed_for_matrix_and_gain(runs, summaries):
    folds = {name: {"Benign": n, "ddos": 1} for name, n in (("train", 5), ("val", 3), ("test", 19))}

    report = assemble_report(
        runs=runs,
        seed_summaries=summaries,
        prepare_summary={"rows_before_dedup": 99, "fold_counts": folds},
        k_curve_table=pd.DataFrame({"k": [3], "macro_f1_mean": [0.5], "macro_f1_std": [0.1]}),
        shap_table=pd.DataFrame({"rank": [1], "feature": ["A"], "mean_abs_shap": [0.5]}),
        class_names=CLASSES,
        deployed_seed=1,
        model_name="lightgbm-33",
        sources={"lgbm_full": "runs/lgbm/x"},
    )

    assert report["confusion_matrix"] == {"labels": CLASSES, "counts": SEED_1}
    assert report["gain_importance"][0]["feature"] == "A"
    assert report["meta"] == {
        "model": "lightgbm-33", "run": "runs/lgbm/x", "deployed_seed": 1, "class_names": CLASSES,
        "n_csv_rows": 99, "n_train_rows": 6, "n_val_rows": 4, "n_test_rows": 20,
        "sources": {"lgbm_full": "runs/lgbm/x"},
    }  # fmt: skip
