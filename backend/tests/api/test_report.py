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
    assert headline["macro_f1"]["mean"] == pytest.approx(0.7682, abs=5e-5)
    assert headline["macro_f1"]["std"] == pytest.approx(0.0020, abs=5e-5)
    assert headline["majority_macro_f1"] == pytest.approx(0.0421, abs=5e-5)


def test_comparison_matches_the_published_table(body):
    rows = {
        row["model"]: (round(row["full"]["mean"], 4), round(row["top"]["mean"], 4))
        for row in body["comparison"]["rows"]
    }

    assert rows == {
        "LightGBM": (0.7682, 0.7482),
        "Random Forest": (0.7503, 0.7433),
        "MLP": (0.7243, 0.6876),
        "Logistic regression": (0.5099, 0.3037),
    }
    assert len(body["comparison"]["top_features"]) == 8


def test_deployed_seed_is_marked_and_owns_the_confusion_matrix(body):
    (deployed,) = [seed for seed in body["seeds"] if seed["deployed"]]
    matrix = body["confusion_matrix"]

    assert (deployed["seed"], deployed["best_iteration"]) == (0, 139)
    assert body["meta"]["deployed_seed"] == 0
    assert sum(map(sum, matrix["counts"])) == body["meta"]["n_test_rows"] == N_TEST_ROWS
    assert len(matrix["labels"]) == len(matrix["counts"]) == 10


def test_rankings_cover_all_33_features(body):
    assert len(body["shap_ranking"]) == len(body["gain_importance"]) == 33
    assert [point["k"] for point in body["k_curve"]][-1] == 33
    assert sum(item["gain_pct"] for item in body["gain_importance"]) == pytest.approx(100)
