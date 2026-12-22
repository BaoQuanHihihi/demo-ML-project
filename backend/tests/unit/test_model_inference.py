"""Suy luận + TreeSHAP của model_service (AC1.2, AC1.3; docs/03-model-and-data.md mục 7).

Phần đầu dùng booster giả (không cần model); phần `@pytest.mark.model` đối chiếu với model thật.
"""

import json
import threading

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import confusion_matrix

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.model_service import (
    Explanation,
    ModelService,
    build_explanation,
    softmax,
)

N_FEATURES = len(FEATURE_NAMES)
N_CLASSES = len(CLASS_NAMES)
TOL = 1e-6


# ---------------------------------------------------------------- hàm thuần


def test_softmax_rows_sum_to_one_and_match_definition():
    raw = np.array([[1.0, 2.0, 3.0], [0.0, 0.0, 0.0]])

    proba = softmax(raw)

    expected = np.exp(raw[0]) / np.exp(raw[0]).sum()
    np.testing.assert_allclose(proba[0], expected)
    np.testing.assert_allclose(proba[1], [1 / 3] * 3)
    np.testing.assert_allclose(proba.sum(axis=1), 1.0)


def test_softmax_is_stable_for_large_logits():
    proba = softmax(np.array([[1000.0, 1001.0]]))

    assert np.all(np.isfinite(proba))
    np.testing.assert_allclose(proba.sum(), 1.0)


def _contrib_row() -> np.ndarray:
    """33 đóng góp + bias; |đóng góp| khác nhau rõ ràng để thứ tự xác định."""
    contributions = np.array([(-1) ** i * (i + 1) * 0.1 for i in range(N_FEATURES)])
    return np.append(contributions, -0.5)


def test_build_explanation_sorts_top_k_by_absolute_contribution():
    row = _contrib_row()
    values = [float(i * 10) for i in range(N_FEATURES)]

    explanation = build_explanation(row, values, FEATURE_NAMES, class_id=3, top_k=3)

    assert isinstance(explanation, Explanation)
    assert explanation.class_id == 3
    assert [c.feature for c in explanation.top] == [FEATURE_NAMES[32], FEATURE_NAMES[31], FEATURE_NAMES[30]]
    assert [c.value for c in explanation.top] == [320.0, 310.0, 300.0]
    assert explanation.top[0].contribution == pytest.approx(3.3)
    assert explanation.top[1].contribution == pytest.approx(-3.2)


def test_build_explanation_bias_others_and_raw_score_are_consistent():
    row = _contrib_row()

    explanation = build_explanation(row, [0.0] * N_FEATURES, FEATURE_NAMES, class_id=0, top_k=8)

    top_sum = sum(c.contribution for c in explanation.top)
    assert explanation.bias == pytest.approx(-0.5)
    assert explanation.others_contribution == pytest.approx(row[:N_FEATURES].sum() - top_sum)
    assert explanation.raw_score == pytest.approx(row.sum())
    assert explanation.bias + top_sum + explanation.others_contribution == pytest.approx(
        explanation.raw_score
    )


def test_build_explanation_with_all_features_has_no_others():
    explanation = build_explanation(
        _contrib_row(), [0.0] * N_FEATURES, FEATURE_NAMES, class_id=0, top_k=N_FEATURES
    )

    assert len(explanation.top) == N_FEATURES
    assert explanation.others_contribution == 0.0


def test_build_explanation_breaks_ties_by_feature_order():
    row = np.append(np.full(N_FEATURES, 0.25), 0.0)

    explanation = build_explanation(row, [0.0] * N_FEATURES, FEATURE_NAMES, class_id=0, top_k=2)

    assert [c.feature for c in explanation.top] == list(FEATURE_NAMES[:2])


@pytest.mark.parametrize("top_k", [0, N_FEATURES + 1])
def test_build_explanation_rejects_out_of_range_top_k(top_k):
    with pytest.raises(ValueError, match="top_k"):
        build_explanation(_contrib_row(), [0.0] * N_FEATURES, FEATURE_NAMES, class_id=0, top_k=top_k)


# ---------------------------------------------------------- booster giả

RAW = np.linspace(-2.0, 2.5, N_CLASSES)  # lớp 9 (Ransomware) có raw lớn nhất


class FakeBooster:
    """Ghi lại mọi lần gọi để kiểm tra đầu vào và khóa."""

    def __init__(self):
        self.calls: list[dict] = []
        self.lock_probe = lambda: False

    def feature_name(self):
        return list(FEATURE_NAMES)

    def current_iteration(self):
        return 139

    def predict(self, X, raw_score=False, pred_contrib=False):
        self.calls.append({"X": X, "pred_contrib": pred_contrib, "locked": self.lock_probe()})
        n = len(X)
        if pred_contrib:
            per_class = np.zeros((N_CLASSES, N_FEATURES + 1))
            per_class[:, 0] = RAW - 0.1
            per_class[:, -1] = 0.1
            return np.tile(per_class.reshape(-1), (n, 1))
        raw = np.tile(RAW, (n, 1))
        return raw if raw_score else softmax(raw)


@pytest.fixture
def fake_service():
    booster = FakeBooster()
    service = ModelService(booster)
    booster.lock_probe = service._lock.locked
    return service, booster


def _features(**overrides) -> dict[str, float]:
    return {name: overrides.get(name, 1.0) for name in FEATURE_NAMES}


def test_service_exposes_model_identity(fake_service):
    service, _ = fake_service

    assert service.best_iteration == 139
    assert service.feature_names == FEATURE_NAMES
    assert isinstance(service._lock, type(threading.Lock()))


def test_every_booster_call_gets_float64_in_model_order_under_lock(fake_service):
    service, booster = fake_service

    values = {name: float(i) for i, name in enumerate(FEATURE_NAMES)}
    shuffled = dict(reversed(values.items()))
    service.predict_flow(shuffled, explain=True)
    service.raw_scores(pd.DataFrame([shuffled]))

    assert booster.calls, "booster.predict phải được gọi"
    for call in booster.calls:
        assert call["X"].dtype == np.float64
        assert call["X"].tolist() == [list(values.values())]
    assert all(call["locked"] for call in booster.calls)
    assert not service._lock.locked()


def test_predict_flow_explains_predicted_class_by_default(fake_service):
    service, _ = fake_service

    result = service.predict_flow(_features(), explain=True)

    assert result.predicted_id == N_CLASSES - 1
    np.testing.assert_allclose(result.probabilities, softmax(RAW[None, :])[0])
    assert result.explanation is not None
    assert result.explanation.class_id == N_CLASSES - 1
    assert result.explanation.raw_score == pytest.approx(RAW[-1])


def test_predict_flow_explains_requested_class(fake_service):
    service, _ = fake_service

    result = service.predict_flow(_features(), explain=True, explain_class=2, top_k=1)

    assert result.explanation.class_id == 2
    assert result.explanation.raw_score == pytest.approx(RAW[2])
    assert len(result.explanation.top) == 1


def test_predict_flow_without_explain_skips_tree_shap(fake_service):
    service, booster = fake_service

    result = service.predict_flow(_features(), explain=False)

    assert result.explanation is None
    assert not any(call["pred_contrib"] for call in booster.calls)


def test_predict_flow_reports_the_input_values(fake_service):
    service, _ = fake_service

    result = service.predict_flow(_features(IN_BYTES=0.1), explain=True, top_k=N_FEATURES)

    by_feature = {c.feature: c.value for c in result.explanation.top}
    assert by_feature["IN_BYTES"] == 0.1


def test_predict_flow_rejects_unknown_explain_class(fake_service):
    service, _ = fake_service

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
def test_probabilities_match_the_booster_on_a_plain_dataframe(real_service, real_booster, stratified_rows):
    proba = real_service.predict_proba(stratified_rows)

    expected = real_booster.predict(stratified_rows[list(FEATURE_NAMES)])  # như ML-project-20261 gọi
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
