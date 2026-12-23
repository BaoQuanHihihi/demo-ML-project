"""Phần dùng chung của mọi model: softmax và dựng giải thích top-k (docs/03-model-and-data.md mục 7)."""

import numpy as np
import pytest

from app.services.catalog import FEATURE_NAMES
from app.services.flow_predictor import Explanation, build_explanation, softmax

N_FEATURES = len(FEATURE_NAMES)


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
