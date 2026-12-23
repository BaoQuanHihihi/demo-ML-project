"""`POST /api/predict` nhận raw (docs/05-api.md; AC1.2, AC1.3, AC1.5, AC1.6)."""

import statistics
import time

import pandas as pd
import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from tests.fakes import FakeFlowModel, fake_domains
from tests.raw_helpers import RAW_BASE_ROW

TOL = 1e-6
# Luồng TCP có hai lỗi nProbe hay gặp: thời lượng tràn uint32 và ICMP_TYPE rác.
CHANGED_BY_REPAIR = {
    "FLOW_DURATION_MILLISECONDS": (4_294_474, 493, "flow_duration_wraparound"),
    "ICMP_TYPE": (32256, 0, "icmp_type_non_icmp"),
}
SAMPLE_RAW = {**RAW_BASE_ROW, **{name: raw for name, (raw, _, _) in CHANGED_BY_REPAIR.items()}}


def _body(features=None, **extra):
    return {"features": dict(SAMPLE_RAW if features is None else features), **extra}


def _details(response) -> dict[str, dict]:
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    return {detail["field"]: detail for detail in error["details"]}


@pytest.fixture
def model() -> FakeFlowModel:
    return FakeFlowModel()


@pytest.fixture
def client(stub_client, model):
    return stub_client(model=model, domains=fake_domains())


# ------------------------------------------------------- AC1.6 validate (không cần model thật)


def test_every_missing_raw_field_is_listed_including_protocol(client):
    features = {k: v for k, v in SAMPLE_RAW.items() if k not in ("PROTOCOL", "IN_BYTES", "DNS_TTL_ANSWER")}

    details = _details(client.post("/api/predict", json=_body(features)))

    assert set(details) == {"features.PROTOCOL", "features.IN_BYTES", "features.DNS_TTL_ANSWER"}
    assert details["features.PROTOCOL"] == {
        "field": "features.PROTOCOL",
        "issue": "thiếu trường bắt buộc",
        "value": None,
    }


def test_all_33_fields_missing_lists_all_33(client):
    assert len(_details(client.post("/api/predict", json={"features": {}}))) == len(FEATURE_NAMES) == 33


def test_extra_fields_are_ignored(client, model):
    features = {**SAMPLE_RAW, "IPV4_SRC_ADDR": "10.0.0.1", "Label": 1, "Attack": "DDoS"}

    assert client.post("/api/predict", json=_body(features)).status_code == 200
    assert len(model.flows) == 1


def test_negative_number_is_rejected_with_field_and_value(client):
    details = _details(client.post("/api/predict", json=_body({**SAMPLE_RAW, "IN_BYTES": -5})))

    assert details["features.IN_BYTES"] == {"field": "features.IN_BYTES", "issue": "phải ≥ 0", "value": -5}


@pytest.mark.parametrize(
    ("field", "value", "issue"),
    [
        ("OUT_BYTES", "abc", "phải là số"),
        ("CLIENT_TCP_FLAGS", 1.5, "phải là số nguyên"),
        ("CLIENT_TCP_FLAGS", "x", "phải là số"),
        ("DNS_QUERY_TYPE", -1, "phải ≥ 0"),
        ("PROTOCOL", 256, "phải ≤ 255"),
        ("PROTOCOL", 6.5, "phải là số nguyên"),
        ("L7_PROTO", 70_000, "phải ≤ 65535"),
        ("IN_BYTES", 2**32, "phải ≤ 4294967295"),
    ],
)
def test_wrong_type_or_range_names_the_field(client, model, field, value, issue):
    details = _details(client.post("/api/predict", json=_body({**SAMPLE_RAW, field: value})))

    assert list(details) == [f"features.{field}"]
    assert details[f"features.{field}"]["issue"] == issue
    assert details[f"features.{field}"]["value"] == value
    assert model.flows == []


@pytest.mark.parametrize("literal", ["NaN", "Infinity"])
def test_non_finite_numbers_are_rejected(client, literal):
    fields = ", ".join(f'"{k}": {v}' for k, v in SAMPLE_RAW.items() if k != "DNS_TTL_ANSWER")
    payload = '{"features": {%s, "DNS_TTL_ANSWER": %s}}' % (fields, literal)  # noqa: UP031 — JSON tay để gửi NaN

    response = client.post("/api/predict", content=payload, headers={"content-type": "application/json"})

    assert "features.DNS_TTL_ANSWER" in _details(response)


def test_every_semantically_invalid_field_is_listed(client):
    features = {**SAMPLE_RAW, "IN_BYTES": -1, "OUT_BYTES": -2, "L7_PROTO": -7.5}

    details = _details(client.post("/api/predict", json=_body(features)))

    assert list(details) == [
        "features.L7_PROTO",
        "features.IN_BYTES",
        "features.OUT_BYTES",
    ]  # theo thứ tự đặc trưng


@pytest.mark.parametrize("top_k", [0, 34])
def test_top_k_out_of_range(client, top_k):
    assert "top_k" in _details(client.post("/api/predict", json=_body(top_k=top_k)))


def test_unknown_explain_class(client):
    assert "explain_class" in _details(client.post("/api/predict", json=_body(explain_class="Worm")))


def test_missing_features_object(client):
    assert "features" in _details(client.post("/api/predict", json={"explain": True}))


def test_predict_returns_503_when_model_not_loaded(stub_client):
    response = stub_client(model=None).post("/api/predict", json=_body())

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "MODEL_NOT_READY"


# ------------------------------------------------------- hợp đồng response (model giả)


def test_response_carries_processed_features_and_transforms(client, model):
    body = client.post("/api/predict", json=_body()).json()

    assert list(body["processed_features"]) == list(FEATURE_NAMES)
    assert model.flows[0] == body["processed_features"]
    assert {
        t["feature"]: (t["raw_value"], t["processed_value"], t["rule"]) for t in body["transforms"]
    } == CHANGED_BY_REPAIR
    assert body["transforms"][1]["reason"] == "PROTOCOL=6, không phải ICMP / ICMPv6"


def test_flow_without_nprobe_errors_has_no_transforms(client, model):
    body = client.post("/api/predict", json=_body(RAW_BASE_ROW)).json()

    assert body["transforms"] == []
    assert model.flows[0] == RAW_BASE_ROW


def test_waterfall_shows_raw_value_with_processed_value_alongside(client):
    top = client.post("/api/predict", json=_body(top_k=33)).json()["explanation"]["top"]

    shown = {item["feature"]: (item["value"], item["processed_value"]) for item in top}
    assert set(shown) == set(FEATURE_NAMES)
    assert shown["ICMP_TYPE"] == (32256, 0)
    assert shown["IN_BYTES"] == (1357, 1357)


def test_explain_false_still_returns_processed_features(client):
    body = client.post("/api/predict", json=_body(explain=False)).json()

    assert body["explanation"] is None
    assert len(body["processed_features"]) == 33 and body["transforms"]


def test_unseen_codes_warn_but_still_predict(client):
    features = {**SAMPLE_RAW, "L7_PROTO": 7.178, "CLIENT_TCP_FLAGS": 255}

    warnings = client.post("/api/predict", json=_body(features)).json()["warnings"]

    assert len(warnings) == 2
    assert warnings[0].startswith("L7_PROTO = 7.178 chưa từng")
    assert warnings[1].startswith("CLIENT_TCP_FLAGS = 255 chưa từng")


def test_garbage_icmp_type_does_not_warn_because_the_model_sees_zero(client):
    assert client.post("/api/predict", json=_body()).json()["warnings"] == []


# ---------------------------------------------------------- model thật


def _assert_explanation_invariant(explanation):
    total = explanation["bias"] + sum(t["contribution"] for t in explanation["top"])
    assert abs(total + explanation["others_contribution"] - explanation["raw_score"]) <= TOL


@pytest.mark.model
def test_predict_returns_prediction_and_explanation(real_client, real_service):
    response = real_client.post("/api/predict", json=_body())

    assert response.status_code == 200, response.text
    body = response.json()
    probabilities = body["probabilities"]
    values = [p["probability"] for p in probabilities]
    assert len(probabilities) == len(CLASS_NAMES)
    assert values == sorted(values, reverse=True)
    assert abs(sum(values) - 1.0) <= TOL
    repaired = {**SAMPLE_RAW, **{name: after for name, (_, after, _) in CHANGED_BY_REPAIR.items()}}
    expected = real_service.predict_proba(pd.DataFrame([repaired]))[0]  # không qua bước sửa của API
    for item in probabilities:
        assert CLASS_NAMES[item["class_id"]] == item["class_name"]
        assert abs(item["probability"] - expected[item["class_id"]]) <= TOL
    assert body["predicted"] == probabilities[0]
    assert body["warnings"] == []

    explanation = body["explanation"]
    assert explanation["class_name"] == body["predicted"]["class_name"]
    assert explanation["unit"] == "logit"
    assert len(explanation["top"]) == 8
    for item in explanation["top"]:
        assert item["value"] == SAMPLE_RAW[item["feature"]]
        assert item["processed_value"] == repaired[item["feature"]]
    _assert_explanation_invariant(explanation)


@pytest.mark.model
def test_predict_without_explanation(real_client):
    body = real_client.post("/api/predict", json=_body(explain=False)).json()

    assert body["explanation"] is None


@pytest.mark.model
def test_predict_explains_requested_class(real_client):
    body = real_client.post("/api/predict", json=_body(explain_class="Backdoor", top_k=33)).json()

    explanation = body["explanation"]
    assert body["predicted"]["class_name"] != "Backdoor"
    assert explanation["class_name"] == "Backdoor"
    assert len(explanation["top"]) == 33
    assert explanation["others_contribution"] == 0.0
    _assert_explanation_invariant(explanation)


@pytest.mark.model
@pytest.mark.parametrize("class_name", CLASS_NAMES)
def test_samples_reproduce_the_exported_prediction(real_client, test_frame, class_name):
    """Mẫu test → form → /api/predict phải ra đúng lớp đã xuất trong test_samples.parquet."""
    for seed in range(5):
        sample = real_client.get("/api/samples", params={"cls": class_name, "seed": seed}).json()

        body = real_client.post("/api/predict", json=_body(sample["features"], explain=False)).json()

        exported = test_frame.loc[test_frame["row_id"] == sample["row_id"], "pred"].iloc[0]
        assert body["predicted"]["class_name"] == CLASS_NAMES[exported]
        assert body["is_attack"] is (body["predicted"]["class_name"] != "Benign")


@pytest.mark.model
def test_ac1_5_single_flow_latency_under_300ms(real_client):
    real_client.post("/api/predict", json=_body())  # làm nóng
    durations = []
    for _ in range(20):
        start = time.perf_counter()
        response = real_client.post("/api/predict", json=_body())
        durations.append(time.perf_counter() - start)
        assert response.status_code == 200

    assert statistics.median(durations) < 0.3
