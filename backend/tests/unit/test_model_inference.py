"""Suy luận + SHAP tuyến tính của model_service (AC1.2, AC1.3; docs/03-model-and-data.md mục 7).

Phần đầu dùng model nhỏ tự đặt tham số; phần `@pytest.mark.model` đối chiếu với model thật.
"""

import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import confusion_matrix

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.flow_predictor import Explanation, softmax
from app.services.model_service import EXPECTED_SOURCE, MODEL_FILENAME, ModelService, load_model
from export_lib.logreg_model import load_pipeline
from tests.fakes import logreg_payload

N_FEATURES = len(FEATURE_NAMES)
N_CLASSES = len(CLASS_NAMES)
TOL = 1e-6


# ------------------------------------------------------- model tự đặt tham số


@pytest.fixture
def service(tmp_path) -> ModelService:
    (tmp_path / MODEL_FILENAME).write_text(json.dumps(logreg_payload()), encoding="utf-8")
    return ModelService(load_model(tmp_path))


def _features(**overrides) -> dict[str, float]:
    return {name: overrides.get(name, 1.0) for name in FEATURE_NAMES}


def test_service_exposes_model_identity(service):
    assert service.n_iter == logreg_payload()["n_iter"]
    assert service.feature_names == FEATURE_NAMES
    assert service.coefficients.shape == (N_CLASSES, N_FEATURES)


def test_scores_follow_log1p_scaling_and_coefficients(service):
    payload = logreg_payload()
    values = np.arange(N_FEATURES, dtype=float)
    shuffled = dict(reversed(dict(zip(FEATURE_NAMES, values.tolist(), strict=True)).items()))

    raw = service.raw_scores(pd.DataFrame([shuffled]))[0]

    scaled = (np.log1p(values) - payload["scaler_mean"]) / payload["scaler_scale"]
    expected = [np.dot(c, scaled) + b for c, b in zip(payload["coef"], payload["intercept"], strict=True)]
    np.testing.assert_allclose(raw, expected)
    np.testing.assert_allclose(service.predict_proba(pd.DataFrame([shuffled]))[0], softmax(raw))


def test_an_average_flow_has_no_contributions_only_bias(service):
    average = np.expm1(logreg_payload()["scaler_mean"])

    contrib = service.contributions(pd.DataFrame([average], columns=list(FEATURE_NAMES)))[0]

    np.testing.assert_allclose(contrib[:, :N_FEATURES], 0.0, atol=1e-12)
    np.testing.assert_allclose(contrib[:, N_FEATURES], logreg_payload()["intercept"])


def test_predict_flow_explains_predicted_class_by_default(service):
    result = service.predict_flow(_features(), explain=True)

    raw = service.raw_scores(pd.DataFrame([_features()]))[0]
    assert result.explanation.class_id == result.predicted_id == int(np.argmax(raw))
    assert result.explanation.raw_score == pytest.approx(raw.max())


def test_predict_flow_explains_requested_class(service):
    result = service.predict_flow(_features(), explain=True, explain_class=2, top_k=1)

    assert result.explanation.class_id == 2
    assert result.explanation.raw_score == pytest.approx(
        service.raw_scores(pd.DataFrame([_features()]))[0, 2]
    )
    assert len(result.explanation.top) == 1


def test_predict_flow_without_explain_skips_contributions(service, monkeypatch):
    monkeypatch.setattr(service, "contributions", lambda _frame: pytest.fail("không được tính SHAP"))

    assert service.predict_flow(_features(), explain=False).explanation is None


def test_predict_flow_reports_the_input_values(service):
    result = service.predict_flow(_features(IN_BYTES=0.1), explain=True, top_k=N_FEATURES)

    by_feature = {c.feature: c.value for c in result.explanation.top}
    assert by_feature["IN_BYTES"] == 0.1


def test_predict_flow_rejects_unknown_explain_class(service):
    with pytest.raises(ValueError, match="explain_class"):
        service.predict_flow(_features(), explain=True, explain_class=N_CLASSES)


# ------------------------------------------------------------ model thật


@pytest.fixture(scope="module")
def stratified_rows(repaired_frame) -> pd.DataFrame:
    """≤ 30 dòng test mỗi lớp (seed 42) → đủ 10 lớp, gồm Backdoor (24 dòng)."""
    parts = [
        group.sample(n=min(30, len(group)), random_state=42) for _, group in repaired_frame.groupby("target")
    ]
    return pd.concat(parts, ignore_index=True)


@pytest.mark.model
def test_probabilities_match_the_original_sklearn_pipeline(real_service, stratified_rows, ml_project):
    """Đối chiếu với đúng scaler và bộ phân lớp trong model.joblib của ML-project-20261."""
    path = ml_project / EXPECTED_SOURCE / "model.joblib"
    if not path.is_file():
        pytest.skip("không có thư mục runs/ của ML-project-20261")
    steps = load_pipeline(path).named_steps
    logged = np.log1p(stratified_rows[list(FEATURE_NAMES)].astype(float))

    proba = real_service.predict_proba(stratified_rows)

    expected = steps["clf"].predict_proba(steps["scaler"].transform(logged))
    assert proba.shape == (len(stratified_rows), N_CLASSES)
    np.testing.assert_allclose(proba, expected, rtol=0, atol=TOL)
    np.testing.assert_allclose(proba.sum(axis=1), 1.0, rtol=0, atol=TOL)


@pytest.mark.model
def test_predictions_match_exported_pred_column(real_service, stratified_rows):
    proba = real_service.predict_proba(stratified_rows)

    np.testing.assert_array_equal(proba.argmax(axis=1), stratified_rows["pred"].to_numpy())


@pytest.mark.model
def test_whole_test_split_reproduces_the_reported_confusion_matrix(real_service, repaired_frame, data_dir):
    """Đường raw → sửa → model của backend phải ra đúng ma trận mà ML-project-20261 báo cáo cho seed 0."""
    report = json.loads((data_dir / "report.json").read_text(encoding="utf-8"))

    pred = real_service.predict_proba(repaired_frame).argmax(axis=1)

    actual = confusion_matrix(repaired_frame["target"], pred, labels=range(N_CLASSES))
    assert actual.tolist() == report["confusion_matrix"]["counts"]


@pytest.mark.model
def test_bias_plus_contributions_equal_raw_score(real_service, stratified_rows):
    contrib = real_service.contributions(stratified_rows)
    raw = real_service.raw_scores(stratified_rows)

    assert contrib.shape == (len(stratified_rows), N_CLASSES, N_FEATURES + 1)
    np.testing.assert_allclose(contrib.sum(axis=2), raw, rtol=0, atol=TOL)


@pytest.mark.model
def test_softmax_of_raw_score_equals_probabilities(real_service, stratified_rows):
    raw = real_service.raw_scores(stratified_rows)

    np.testing.assert_allclose(softmax(raw), real_service.predict_proba(stratified_rows), rtol=0, atol=TOL)


def _row_features(frame: pd.DataFrame) -> dict[str, float]:
    return {name: frame[name].iloc[0].item() for name in FEATURE_NAMES}


def _assert_explanation_invariant(explanation: Explanation) -> None:
    total = explanation.bias + sum(c.contribution for c in explanation.top) + explanation.others_contribution
    assert abs(total - explanation.raw_score) <= TOL


@pytest.mark.model
def test_predict_flow_matches_batch_inference(real_service, stratified_rows):
    batch = real_service.predict_proba(stratified_rows)
    for i in range(0, len(stratified_rows), 25):
        frame = stratified_rows.iloc[[i]]
        result = real_service.predict_flow(_row_features(frame), explain=True)

        expected = batch[i]
        np.testing.assert_allclose(result.probabilities, expected, rtol=0, atol=TOL)
        assert sum(result.probabilities) == pytest.approx(1.0, abs=TOL)
        assert result.explanation.class_id == int(np.argmax(expected))
        raw = real_service.raw_scores(frame)[0]
        assert abs(result.explanation.raw_score - raw[result.explanation.class_id]) <= TOL
        _assert_explanation_invariant(result.explanation)


@pytest.mark.model
def test_explain_class_other_than_predicted(real_service, repaired_frame):
    row = repaired_frame[repaired_frame["pred"] != repaired_frame["target"]].iloc[[0]]
    true_class = int(row["target"].iloc[0])

    result = real_service.predict_flow(_row_features(row), explain=True, explain_class=true_class)

    assert result.predicted_id != true_class
    assert result.explanation.class_id == true_class
    raw = real_service.raw_scores(row)[0]
    assert abs(result.explanation.raw_score - raw[true_class]) <= TOL
    _assert_explanation_invariant(result.explanation)


@pytest.mark.model
@pytest.mark.parametrize("top_k", [1, 8, N_FEATURES])
def test_top_k_holds_the_largest_contributions(real_service, repaired_frame, top_k):
    row = repaired_frame.iloc[[1234]]
    result = real_service.predict_flow(_row_features(row), explain=True, top_k=top_k)
    explanation = result.explanation

    full = real_service.contributions(row)[0, explanation.class_id, :N_FEATURES]
    top_abs = [abs(c.contribution) for c in explanation.top]
    top_names = {c.feature for c in explanation.top}
    rest = [abs(v) for name, v in zip(FEATURE_NAMES, full, strict=True) if name not in top_names]

    assert len(explanation.top) == top_k
    assert top_abs == sorted(top_abs, reverse=True)
    assert min(top_abs) >= max(rest, default=0.0)
    assert explanation.others_contribution == pytest.approx(
        full.sum() - sum(c.contribution for c in explanation.top)
    )
    _assert_explanation_invariant(explanation)
