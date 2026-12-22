"""`POST /api/batch` và `POST /api/batch/sample/{name}` nhận raw (docs/05; AC3.1–AC3.4, 413, dòng lỗi)."""

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.metrics import accuracy_score, f1_score

from app.config import Settings
from app.main import create_app
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.raw_netflow import attack_class_ids, convert_raw
from tests.fakes import FakeFlowModel
from tests.raw_helpers import make_raw_csv

MB = 1024 * 1024
TOL = 1e-9


class CountingModel(FakeFlowModel):
    """`predict_proba` đếm số lần gọi: lớp dự đoán = `OUT_BYTES` mod 10."""

    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def predict_proba(self, frame):
        self.calls += 1
        return super().predict_proba(frame)


def _upload(client: TestClient, raw: bytes, **data):
    return client.post("/api/batch", files={"file": ("flows.csv", raw, "text/csv")}, data=data)


@pytest.fixture
def model() -> CountingModel:
    return CountingModel()


@pytest.fixture
def client(stub_client, model):
    return stub_client(model=model)


def test_valid_file_predicts_whole_batch_with_one_model_call(client, model):
    raw = make_raw_csv([{"OUT_BYTES": 3}, {"OUT_BYTES": 7}, {"OUT_BYTES": 12}])

    response = _upload(client, raw)

    assert response.status_code == 200, response.text
    body = response.json()
    assert model.calls == 1
    assert (body["n_rows"], body["n_valid"], body["n_rejected"]) == (3, 3, 0)
    assert body["rejected"] == [] and body["metrics"] is None
    assert [r["pred_class"] for r in body["rows"]] == ["DDoS", "Backdoor", "XSS"]
    assert body["rows"][0]["confidence"] == pytest.approx(0.91)
    assert len(body["rows"][0]["probabilities"]) == 10
    assert body["class_distribution"] == {"XSS": 1, "DDoS": 1, "Backdoor": 1}
    assert isinstance(body["elapsed_ms"], int) and body["elapsed_ms"] >= 0
    assert all(r["true_class"] is None for r in body["rows"])


def test_response_has_no_format_concept(client):
    body = _upload(client, make_raw_csv(1)).json()

    assert "format_detected" not in body


def test_format_form_field_from_old_clients_is_ignored(client):
    assert _upload(client, make_raw_csv(2), format="processed").status_code == 200


def test_extra_columns_of_the_original_csv_are_ignored(client):
    raw = make_raw_csv(
        2, extra={"IPV4_SRC_ADDR": ["1.1.1.1", "2.2.2.2"], "DNS_QUERY_ID": [0, 0], "Label": [1, 1]}
    )

    body = _upload(client, raw).json()

    assert (body["n_valid"], body["n_rejected"]) == (2, 0)
    assert body["metrics"] is None  # chỉ cột `Attack` mới là nhãn


def test_raw_values_go_through_preprocessing_before_the_model(stub_client):
    seen = []

    class Spy(CountingModel):
        def predict_proba(self, frame):
            seen.append(frame)
            return super().predict_proba(frame)

    raw = make_raw_csv([{"ICMP_TYPE": 32256, "L7_PROTO": 7.178, "OUT_BYTES": 4}])

    assert _upload(stub_client(model=Spy()), raw).status_code == 200

    assert seen[0].loc[0, ["L7_PROTO", "ICMP_TYPE"]].tolist() == [7.178, 0]  # ICMP_TYPE rác của TCP → 0


def test_rows_carry_the_33_raw_values_in_feature_order_before_repair(client):
    raw = make_raw_csv([{"OUT_BYTES": "x"}, {"ICMP_TYPE": 32256, "L7_PROTO": 7.178}, {}])

    rows = _upload(client, raw).json()["rows"]

    first = dict(zip(FEATURE_NAMES, rows[0]["features"], strict=True))
    assert rows[0]["row"] == 1  # dòng lỗi phía trước không làm lệch giá trị
    assert (first["ICMP_TYPE"], first["L7_PROTO"]) == (32256, 7.178)  # giá trị gốc, chưa sửa
    assert isinstance(first["IN_BYTES"], int)


def test_rejected_rows_are_reported_and_row_numbers_keep_original_position(client):
    raw = make_raw_csv(
        [{"OUT_BYTES": 1}, {"OUT_BYTES": "abc"}, {"OUT_BYTES": 2}, {"PROTOCOL": 500}, {"OUT_BYTES": 3}]
    )

    body = _upload(client, raw).json()

    assert (body["n_rows"], body["n_valid"], body["n_rejected"]) == (5, 3, 2)
    assert body["rejected"] == [
        {"row": 1, "reason": "OUT_BYTES không phải số"},
        {"row": 3, "reason": "PROTOCOL phải ≤ 255"},
    ]
    assert [r["row"] for r in body["rows"]] == [0, 2, 4]


def test_at_most_twenty_rejection_reasons_are_returned(client):
    body = _upload(client, make_raw_csv([{"OUT_BYTES": "x"}] * 30 + [{}] * 70)).json()

    assert body["n_rejected"] == 30
    assert len(body["rejected"]) == 20


def test_more_than_half_rejected_is_422_with_reasons(client):
    response = _upload(client, make_raw_csv([{"OUT_BYTES": "x"}] * 3 + [{}]))

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0] == {"row": 0, "reason": "OUT_BYTES không phải số"}


def test_ac3_4_missing_columns_are_all_listed_before_any_data_is_read(client, model):
    broken_row = b"1,2,3\n"  # dòng dữ liệu sai số ô: nếu bị đọc trước thì sẽ báo "không phải CSV"
    raw = make_raw_csv(2, drop=["OUT_BYTES", "TCP_WIN_MAX_OUT"]) + broken_row

    response = _upload(client, raw)

    assert response.status_code == 422
    error = response.json()["error"]
    assert [d["field"] for d in error["details"]] == ["OUT_BYTES", "TCP_WIN_MAX_OUT"]
    assert "OUT_BYTES" in error["message"] and "TCP_WIN_MAX_OUT" in error["message"]
    assert model.calls == 0


def test_a_file_without_protocol_is_missing_a_required_column(client):
    response = _upload(client, make_raw_csv(2, drop=["PROTOCOL"]))

    assert response.status_code == 422
    assert [d["field"] for d in response.json()["error"]["details"]] == ["PROTOCOL"]


def test_missing_file_field_is_422(client):
    response = client.post("/api/batch", data={})

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "file"


def test_attack_labels_give_flow_metrics_matching_sklearn(client):
    # OUT_BYTES mod 10 là lớp dự đoán: [0, 1, 1, 3, 3, 0]; nhãn thật: [0, 1, 2, 3, 3, 3]
    in_bytes = [10, 11, 21, 3, 13, 20]
    truth = [0, 1, 2, 3, 3, 3]
    attacks = [CLASS_NAMES[i] for i in truth]
    raw = make_raw_csv([{"OUT_BYTES": value} for value in in_bytes], extra={"Attack": attacks})

    metrics = _upload(client, raw).json()["metrics"]

    pred = [v % 10 for v in in_bytes]
    assert set(metrics) == {"has_labels", "accuracy", "macro_f1", "per_class", "confusion_matrix"}
    assert metrics["has_labels"] is True
    assert metrics["accuracy"] == pytest.approx(accuracy_score(truth, pred), abs=TOL)
    assert metrics["macro_f1"] == pytest.approx(f1_score(truth, pred, average="macro"), abs=TOL)
    assert metrics["confusion_matrix"]["labels"] == list(CLASS_NAMES)
    assert metrics["confusion_matrix"]["counts"][3][0] == 1
    assert {item["class_name"] for item in metrics["per_class"]} == {"Benign", "Scanning", "XSS", "DDoS"}


def test_attack_names_are_normalised_and_rows_carry_true_class(client):
    raw = make_raw_csv([{"OUT_BYTES": 3}, {"OUT_BYTES": 3}], extra={"Attack": ["ddos", " Benign "]})

    body = _upload(client, raw).json()

    assert [r["true_class"] for r in body["rows"]] == ["DDoS", "Benign"]
    assert body["metrics"]["has_labels"] is True


def test_bad_attack_label_rejects_only_that_row_and_metrics_use_the_rest(client):
    raw = make_raw_csv(
        [{"OUT_BYTES": 3}, {"OUT_BYTES": 9}, {"OUT_BYTES": 4}], extra={"Attack": ["DDoS", "Worm", "Password"]}
    )

    body = _upload(client, raw).json()

    assert body["rejected"] == [{"row": 1, "reason": "Attack không phải tên lớp hợp lệ"}]
    assert [r["row"] for r in body["rows"]] == [0, 2]
    assert body["metrics"]["accuracy"] == 1.0
    assert sum(sum(row) for row in body["metrics"]["confusion_matrix"]["counts"]) == 2


# ------------------------------------------------------------------ giới hạn (413)


def _limited_client(model, **limits) -> TestClient:
    app = create_app(Settings(_env_file=None, **limits))
    for name in ("domains", "samples", "report"):
        setattr(app.state, name, object())
    app.state.model = model
    return TestClient(app, raise_server_exceptions=False)


def test_file_over_max_upload_mb_is_413(model):
    client = _limited_client(model, max_upload_mb=1)
    raw = make_raw_csv(1) + b"#" * (MB + 1)

    response = _upload(client, raw)

    assert response.status_code == 413
    error = response.json()["error"]
    assert error["code"] == "PAYLOAD_TOO_LARGE"
    assert "1 MB" in error["message"]
    assert model.calls == 0


def test_file_at_the_upload_limit_is_not_413(model):
    client = _limited_client(model, max_upload_mb=1)
    raw = make_raw_csv(1)
    raw = raw + b"\n" * (MB - len(raw))

    assert _upload(client, raw).status_code == 200


def test_too_many_rows_is_413(model):
    client = _limited_client(model, max_batch_rows=5)

    assert _upload(client, make_raw_csv(5)).status_code == 200
    response = _upload(client, make_raw_csv(6))

    assert response.status_code == 413
    assert "5" in response.json()["error"]["message"]


def test_returns_503_when_model_not_loaded(stub_client):
    assert _upload(stub_client(model=None), make_raw_csv(1)).status_code == 503


# ------------------------------------------------------------------ file mẫu


def test_sample_name_is_whitelisted(client):
    for name in ("batch_raw", "..%2Fmodels", "other"):
        response = client.post(f"/api/batch/sample/{name}")
        assert response.status_code in (404, 422), (name, response.status_code)

    error = client.post("/api/batch/sample/batch_raw").json()["error"]
    assert "batch_small" in error["details"][0]["issue"]


@pytest.mark.parametrize("name", ["batch_small", "batch_mixed"])
def test_sample_endpoint_runs_the_same_pipeline_on_raw_files(stub_client, model, name):
    body = stub_client(model=model).post(f"/api/batch/sample/{name}").json()

    expected_rows = {"batch_small": 1000, "batch_mixed": 5000}[name]
    assert (body["n_rows"], body["n_valid"], body["n_rejected"]) == (expected_rows, expected_rows, 0)
    assert body["metrics"]["has_labels"] is True
    assert model.calls == 1


@pytest.mark.parametrize("name", ["batch_small", "batch_mixed"])
def test_sample_files_are_raw_with_the_33_required_columns(data_dir, name):
    header = pd.read_csv(data_dir / "samples" / f"{name}.csv", nrows=0).columns

    assert set(FEATURE_NAMES) <= set(header) and {"Attack", "Label"} <= set(header)
    assert not {"target", "flow_count"} & set(header)


# ------------------------------------------------------------------ model thật


def _independent_scores(real_service, name: str, data_dir):
    """Tính lại từ file mẫu bằng đường khác (pandas + `convert_raw` + `predict_proba` + sklearn)."""
    frame = pd.read_csv(data_dir / "samples" / f"{name}.csv", dtype=str, keep_default_na=False)
    conversion = convert_raw(frame)
    assert conversion.n_rejected == 0
    pred = real_service.predict_proba(conversion.processed).argmax(axis=1)
    true = attack_class_ids(frame["Attack"]).to_numpy(dtype=int)
    return {"accuracy": accuracy_score(true, pred), "macro_f1": f1_score(true, pred, average="macro")}


@pytest.mark.model
@pytest.mark.parametrize("name", ["batch_small", "batch_mixed"])
def test_ac3_1_sample_metrics_match_independent_predict_proba(real_client, real_service, data_dir, name):
    body = real_client.post(f"/api/batch/sample/{name}").json()

    expected = _independent_scores(real_service, name, data_dir)
    metrics = body["metrics"]
    assert metrics["macro_f1"] == pytest.approx(expected["macro_f1"], abs=1e-9)
    assert metrics["accuracy"] == pytest.approx(expected["accuracy"], abs=1e-9)
    assert (body["n_valid"], body["n_rejected"]) == ({"batch_small": 1000, "batch_mixed": 5000}[name], 0)


@pytest.mark.model
@pytest.mark.parametrize("name", ["batch_small", "batch_mixed"])
def test_ac3_2_sample_rows_reproduce_the_exported_test_predictions(real_client, data_dir, test_frame, name):
    """Đường raw → sửa → model cho đúng dự đoán đã xuất (`pred` của test_samples.parquet) từng dòng."""
    body = real_client.post(f"/api/batch/sample/{name}").json()
    sample = pd.read_csv(data_dir / "samples" / f"{name}.csv", usecols=["row_id"])
    exported = test_frame.set_index("row_id")["pred"]

    expected = [CLASS_NAMES[exported[row_id]] for row_id in sample["row_id"]]

    assert [r["pred_class"] for r in body["rows"]] == expected


@pytest.mark.model
def test_ac3_1_uploaded_small_file_equals_sample_endpoint(real_client, data_dir):
    raw = (data_dir / "samples" / "batch_small.csv").read_bytes()

    uploaded = _upload(real_client, raw).json()
    sample = real_client.post("/api/batch/sample/batch_small").json()

    assert uploaded["metrics"] == sample["metrics"]
    assert uploaded["class_distribution"] == sample["class_distribution"]
    assert sum(uploaded["class_distribution"].values()) == 1000


@pytest.mark.model
def test_ac3_3_5000_rows_under_5_seconds(real_client):
    body = real_client.post("/api/batch/sample/batch_mixed").json()

    assert body["elapsed_ms"] < 5000


@pytest.mark.model
def test_row_features_sent_to_predict_reproduce_the_batch_probabilities(real_client):
    rows = real_client.post("/api/batch/sample/batch_small").json()["rows"]

    for row in rows[:20]:
        features = dict(zip(FEATURE_NAMES, row["features"], strict=True))
        predicted = real_client.post("/api/predict", json={"features": features, "explain": False}).json()
        by_id = sorted(predicted["probabilities"], key=lambda item: item["class_id"])
        assert [item["probability"] for item in by_id] == pytest.approx(row["probabilities"], abs=TOL)
