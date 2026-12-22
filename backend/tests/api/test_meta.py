"""`GET /api/meta` (docs/05-api.md): thông tin cho form F1."""

import pytest

from app.services.catalog import CLASS_COLORS, CLASS_NAMES, CODE_FEATURES, FEATURE_NAMES, MAX_VALUES


def test_meta_returns_503_when_domains_not_loaded(stub_client):
    response = stub_client(domains=None).get("/api/meta")

    assert response.status_code == 503


@pytest.mark.model
def test_meta_describes_33_features_and_10_classes(real_client):
    response = real_client.get("/api/meta")

    assert response.status_code == 200
    body = response.json()
    assert (body["model"], body["best_iteration"]) == ("lightgbm-33", 139)
    assert body["n_train_rows"] == 622_857

    assert [f["name"] for f in body["features"]] == list(FEATURE_NAMES)
    for feature in body["features"]:
        assert feature["description"] and feature["max_value"] == MAX_VALUES[feature["name"]]
        if feature["name"] in CODE_FEATURES:
            assert feature["kind"] == "code"
            assert feature["values"] and feature["range"] is None
        else:
            assert feature["kind"] == "numerical" and feature["values"] is None
            assert set(feature["range"]) == {"min", "p1", "p50", "p99", "max"}

    assert body["classes"] == [
        {"id": i, "name": name, "color": CLASS_COLORS[name], "is_attack": name != "Benign"}
        for i, name in enumerate(CLASS_NAMES)
    ]


@pytest.mark.model
def test_meta_labels_protocols_and_keeps_ndpi_decimals(real_client):
    features = {f["name"]: f for f in real_client.get("/api/meta").json()["features"]}

    protocols = {v["value"]: v["label"] for v in features["PROTOCOL"]["values"]}
    assert protocols[6] == "TCP" and protocols[17] == "UDP"
    ndpi = [v["value"] for v in features["L7_PROTO"]["values"]]
    assert ndpi == sorted(ndpi) and {7.0, 7.178, 5.203} <= set(ndpi)
