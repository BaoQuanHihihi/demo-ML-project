"""`GET /api/samples` (docs/05-api.md; AC1.1, AC1.4)."""

import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.sample_service import SampleNotFoundError


class EmptySamples:
    def draw(self, class_id=None, misclassified=False, seed=None):
        raise SampleNotFoundError("không có mẫu")


def test_unknown_class_is_bad_request(stub_client):
    response = stub_client().get("/api/samples", params={"cls": "Worm"})

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "BAD_REQUEST"
    assert error["details"][0]["field"] == "cls"
    assert error["details"][0]["value"] == "Worm"


@pytest.mark.parametrize("params", [{"seed": -1}, {"seed": "abc"}, {"misclassified": "maybe"}])
def test_invalid_query_is_bad_request(stub_client, params):
    response = stub_client().get("/api/samples", params=params)

    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == next(iter(params))


def test_no_matching_row_is_not_found(stub_client):
    response = stub_client(samples=EmptySamples()).get(
        "/api/samples", params={"cls": "Backdoor", "misclassified": True}
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_returns_503_when_samples_not_loaded(stub_client):
    response = stub_client(samples=None).get("/api/samples")

    assert response.status_code == 503


@pytest.mark.model
@pytest.mark.parametrize("class_name", CLASS_NAMES)
def test_ac1_1_sample_by_class_returns_the_33_original_values(real_client, test_frame, class_name):
    body = real_client.get("/api/samples", params={"cls": class_name}).json()

    row = test_frame[test_frame["row_id"] == body["row_id"]]
    assert body["true_class"] == class_name == CLASS_NAMES[int(row["target"].iloc[0])]
    assert list(body["features"]) == list(FEATURE_NAMES)
    assert body["features"] == {name: row[name].iloc[0].item() for name in FEATURE_NAMES}
    assert body["flow_count"] == int(row["flow_count"].iloc[0])


@pytest.mark.model
@pytest.mark.parametrize("class_name", [None, "DDoS", "Backdoor"])
def test_ac1_4_misclassified_sample_is_predicted_wrong_by_model(real_client, class_name):
    params = {"misclassified": True, **({"cls": class_name} if class_name else {})}
    sample = real_client.get("/api/samples", params=params).json()

    prediction = real_client.post("/api/predict", json={"features": sample["features"], "explain": False})

    assert prediction.json()["predicted"]["class_name"] != sample["true_class"]
    if class_name:
        assert sample["true_class"] == class_name


@pytest.mark.model
def test_seed_makes_sample_reproducible(real_client):
    first = real_client.get("/api/samples", params={"seed": 7}).json()
    second = real_client.get("/api/samples", params={"seed": 7}).json()

    assert first == second
