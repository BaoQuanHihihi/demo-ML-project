"""`load_model`: từ chối khởi động khi `model.json` thiếu, hỏng hoặc không đúng model 33 đặc trưng."""

import json

import numpy as np
import pytest

from app.config import Settings
from app.services.catalog import FEATURE_NAMES
from app.services.flow_predictor import ModelStartupError
from app.services.model_service import EXPECTED_SOURCE, MODEL_FILENAME, load_model
from tests.fakes import logreg_payload


@pytest.fixture
def write_model(tmp_path):
    def write(**overrides):
        payload = {**logreg_payload(), **overrides}
        (tmp_path / MODEL_FILENAME).write_text(json.dumps(payload), encoding="utf-8")
        return tmp_path

    return write


def test_missing_model_raises_error_pointing_to_readme(tmp_path):
    with pytest.raises(ModelStartupError) as excinfo:
        load_model(tmp_path / "does-not-exist")

    assert MODEL_FILENAME in str(excinfo.value)
    assert "make model" in str(excinfo.value)
    assert "backend/models/README.md" in str(excinfo.value)


def test_valid_model_keeps_every_parameter_exactly(write_model):
    payload = logreg_payload()

    model = load_model(write_model())

    assert model.feature_names == FEATURE_NAMES
    assert model.coef.tolist() == payload["coef"]
    assert model.intercept.tolist() == payload["intercept"]
    assert (model.mean.tolist(), model.scale.tolist()) == (payload["scaler_mean"], payload["scaler_scale"])
    assert model.n_iter == payload["n_iter"]


def test_loaded_parameters_are_read_only(write_model):
    model = load_model(write_model())

    with pytest.raises(ValueError, match="read-only"):
        model.coef[0, 0] = 1.0


@pytest.mark.parametrize(
    "features",
    [
        ["L7_PROTO", "TCP_WIN_MAX_OUT", "TCP_WIN_MAX_IN"],  # vd bản top-8
        [FEATURE_NAMES[1], FEATURE_NAMES[0], *FEATURE_NAMES[2:]],  # đủ nhưng sai thứ tự
    ],
)
def test_other_feature_sets_stop_startup(write_model, features):
    with pytest.raises(ModelStartupError, match="33 đặc trưng"):
        load_model(write_model(feature_names=features))


def test_wrong_number_of_classes_stops_startup(write_model):
    with pytest.raises(ModelStartupError, match="2 lớp"):
        load_model(write_model(coef=logreg_payload()["coef"][:2]))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"model": "lightgbm"}, "lightgbm"),
        ({"input_transform": "none"}, "none"),
        ({"source": EXPECTED_SOURCE.replace("seed_0", "seed_3")}, "seed_3"),
        ({"intercept": [0.0]}, "intercept"),
        ({"scaler_mean": [float("nan")] * len(FEATURE_NAMES)}, "scaler_mean"),
        ({"scaler_scale": [0.0] * len(FEATURE_NAMES)}, "scaler_scale"),
    ],
)
def test_model_that_does_not_match_the_spec_stops_startup(write_model, overrides, message):
    with pytest.raises(ModelStartupError, match=message):
        load_model(write_model(**overrides))


@pytest.mark.parametrize("text", ["không phải JSON", "[]", "{}"])
def test_unreadable_model_is_wrapped_with_readme_hint(tmp_path, text):
    (tmp_path / MODEL_FILENAME).write_text(text, encoding="utf-8")

    with pytest.raises(ModelStartupError, match="Không nạp được") as excinfo:
        load_model(tmp_path)

    assert "backend/models/README.md" in str(excinfo.value)


@pytest.mark.model
def test_real_model_passes_startup_checks():
    model = load_model(Settings().resolved_model_dir)

    assert model.n_iter == 314
    np.testing.assert_allclose(model.coef.sum(axis=0), 0.0, atol=1e-3)  # phạt L2 → tổng theo lớp = 0
