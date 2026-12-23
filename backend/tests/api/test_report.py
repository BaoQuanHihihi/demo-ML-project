"""`GET /api/report` (docs/05-api.md; AC2.1–AC2.2): số phải trùng bảng kết quả của ML-project-20261."""

import pytest

N_TEST_ROWS = 207_620


@pytest.fixture(scope="module")
def report(data_dir):
    import json

    return json.loads((data_dir / "report.json").read_text(encoding="utf-8"))


@pytest.fixture
def body(stub_client, report) -> dict:
    response = stub_client(report=report).get("/api/report")
    assert response.status_code == 200, response.text
    return response.json()


def test_report_returns_503_when_not_loaded(stub_client):
    assert stub_client(report=None).get("/api/report").status_code == 503


def test_headline_is_the_five_seed_result_on_33_features(body):
    headline = body["headline"]

    assert (headline["n_features"], headline["n_seeds"]) == (33, 5)
    assert headline["macro_f1"]["mean"] == pytest.approx(0.5099, abs=5e-5)
    assert headline["macro_f1"]["std"] == pytest.approx(0, abs=1e-9)
    assert headline["majority_macro_f1"] == pytest.approx(0.0421, abs=5e-5)


def test_only_logistic_regression_is_reported_with_the_published_scores(body):
    (row,) = body["comparison"]["rows"]

    assert row["model"] == "Logistic regression"
    assert (round(row["full"]["mean"], 4), round(row["top"]["mean"], 4)) == (0.5099, 0.3037)
    assert len(body["comparison"]["top_features"]) == 8
    assert set(body["meta"]["sources"]) == {"logreg_full", "logreg_top", "prepare_summary"}


def test_training_describes_the_deployed_model(body):
    training = body["training"]

    assert (training["input_transform"], training["solver"], training["C"]) == ("log1p", "lbfgs", 10)
    assert (training["n_iter"], training["max_iter"]) == (314, 1000)
    assert training["val_macro_f1"] == pytest.approx(0.5128, abs=5e-5)
    assert training["test_macro_f1"] == pytest.approx(body["headline"]["macro_f1"]["mean"])
    assert training["seeds_identical"] is True


def test_confusion_matrix_covers_the_whole_test_split(body):
    matrix = body["confusion_matrix"]

    assert body["meta"]["deployed_seed"] == 0
    assert sum(map(sum, matrix["counts"])) == body["meta"]["n_test_rows"] == N_TEST_ROWS
    assert len(matrix["labels"]) == len(matrix["counts"]) == 10


def test_ranking_covers_all_33_features_in_descending_order(body):
    ranking = body["shap_ranking"]
    scores = [item["mean_abs_shap"] for item in ranking]

    assert [item["rank"] for item in ranking] == list(range(1, 34))
    assert scores == sorted(scores, reverse=True)
    assert all(item["top_class"] in body["meta"]["class_names"] for item in ranking)
