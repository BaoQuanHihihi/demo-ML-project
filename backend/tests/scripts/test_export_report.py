"""Test dựng report.json (scripts/export_lib/report.py) từ run giả."""

import numpy as np
import pytest

from export_lib.report import (
    assemble_report,
    balanced_mean_abs_shap,
    comparison,
    confusion_matrix,
    f1_recall,
    headline,
    mean_std,
    per_class_rows,
    shap_ranking,
    training_info,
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


MODEL = {
    "input_transform": "log1p",
    "solver": "lbfgs",
    "C": 10.0,
    "max_iter": 1000,
    "n_iter": 314,
    "coef": [[1.0]],
}


@pytest.fixture
def runs() -> dict[str, dict]:
    return {"logreg_full": _run(["A", "B", "C"]), "logreg_top": _run(["B", "A"])}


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
    result = headline(runs["logreg_full"])

    assert (result["n_features"], result["n_seeds"], result["majority_macro_f1"]) == (3, 2, 0.33)
    assert result["macro_f1"] == runs["logreg_full"]["metrics"]["summary"]["macro_f1"]
    assert result["macro_recall"]["mean"] == pytest.approx((0.85 + 0.75) / 2)


class TestTrainingInfo:
    def test_combines_model_config_with_the_scores_of_the_deployed_seed(self, runs):
        info = training_info(MODEL, runs["logreg_full"], val_macro_f1=0.51, deployed_seed=1)

        assert info == {
            "input_transform": "log1p", "solver": "lbfgs", "C": 10.0, "max_iter": 1000, "n_iter": 314,
            "val_macro_f1": 0.51,
            "test_macro_f1": runs["logreg_full"]["metrics"]["per_seed"]["1"]["macro_f1"],
            "seeds_identical": False,
        }  # fmt: skip

    def test_says_when_every_seed_gives_the_same_matrix(self):
        run = _run(["A"], matrices=(SEED_0, SEED_0))

        assert training_info(MODEL, run, 0.5, 0)["seeds_identical"] is True


def test_comparison_holds_one_row_for_logistic_regression(runs):
    result = comparison(runs["logreg_full"], runs["logreg_top"])

    assert [row["model"] for row in result["rows"]] == ["Logistic regression"]
    assert result["top_features"] == ["B", "A"]


def test_per_class_rows_aggregate_over_seeds(runs):
    rows = per_class_rows(runs["logreg_full"], runs["logreg_top"], CLASSES)

    assert [(r["class_id"], r["class_name"], r["n_rows"]) for r in rows] == [
        (0, "Benign", 10),
        (1, "DDoS", 10),
    ]
    assert rows[1]["recall_full"]["mean"] == pytest.approx(0.7)
    assert rows[1]["recall_full"]["std"] == pytest.approx(np.std([0.9, 0.5], ddof=1))


class TestShapRanking:
    # 2 lớp đầu ra, 2 đặc trưng; |SHAP| trung bình theo lớp đầu ra của mỗi dòng: [1, 0], [3, 0], [0, 4]
    TARGET = np.array([0, 0, 1])
    SHAP = np.array([[[1, 0], [-1, 0]], [[3, 0], [3, 0]], [[0, 4], [0, -4]]], dtype=float)

    def test_every_true_class_weighs_the_same(self):
        assert balanced_mean_abs_shap([(self.TARGET, self.SHAP)]).tolist() == [1.0, 2.0]

    def test_chunks_do_not_change_the_result(self):
        chunks = [(self.TARGET[:1], self.SHAP[:1]), (self.TARGET[1:], self.SHAP[1:])]

        assert balanced_mean_abs_shap(chunks).tolist() == [1.0, 2.0]

    def test_ranks_descend_and_name_the_class_with_the_largest_coefficient(self):
        coef = np.array([[0.5, -3.0], [-0.7, 2.0]])

        assert shap_ranking(np.array([1.0, 2.0]), coef, ["A", "B"], CLASSES) == [
            {"rank": 1, "feature": "B", "mean_abs_shap": 2.0, "top_class": "Benign", "top_coefficient": -3.0},
            {"rank": 2, "feature": "A", "mean_abs_shap": 1.0, "top_class": "DDoS", "top_coefficient": -0.7},
        ]


def test_assembled_report_uses_the_deployed_seed_for_the_matrix(runs):
    folds = {name: {"Benign": n, "ddos": 1} for name, n in (("train", 5), ("val", 3), ("test", 19))}

    report = assemble_report(
        runs=runs,
        training={"n_iter": 314},
        ranking=[{"feature": "A"}],
        prepare_summary={"rows_before_dedup": 99, "fold_counts": folds},
        class_names=CLASSES,
        deployed_seed=1,
        model_name="logreg-33",
        sources={"logreg_full": "runs/logreg/x"},
    )

    assert report["confusion_matrix"] == {"labels": CLASSES, "counts": SEED_1}
    assert (report["training"], report["shap_ranking"]) == ({"n_iter": 314}, [{"feature": "A"}])
    assert report["meta"] == {
        "model": "logreg-33", "run": "runs/logreg/x", "deployed_seed": 1, "class_names": CLASSES,
        "n_csv_rows": 99, "n_train_rows": 6, "n_val_rows": 4, "n_test_rows": 20,
        "sources": {"logreg_full": "runs/logreg/x"},
    }  # fmt: skip
