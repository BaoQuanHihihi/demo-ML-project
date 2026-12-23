"""LightGBM đang tạm cất (`lightgbm_service`): code vẫn phải nạp và dự đoán đúng để dùng lại được khi cần."""

import json

import numpy as np
import pytest
from sklearn.metrics import confusion_matrix

from app.config import BACKEND_DIR
from app.services import lightgbm_service
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.flow_predictor import ModelStartupError, softmax
from app.services.lightgbm_service import (
    EXPECTED_BEST_ITERATION,
    MODEL_FILENAME,
    LightGbmModelService,
    load_model,
)

LIGHTGBM_DIR = BACKEND_DIR / "models/lightgbm-33"
N_FEATURES, N_CLASSES = len(FEATURE_NAMES), len(CLASS_NAMES)
TOL = 1e-6


class FakeBooster:
    """Thay `lgb.Booster` để test logic kiểm tra mà không cần model thật."""

    features = list(FEATURE_NAMES)
    iterations = EXPECTED_BEST_ITERATION
    classes = len(CLASS_NAMES)

    def __init__(self, model_file: str):
        self.model_file = model_file

    def feature_name(self):
        return self.features

    def current_iteration(self):
        return self.iterations

    def num_model_per_iteration(self):
        return self.classes


@pytest.fixture
def model_dir(tmp_path):
    (tmp_path / MODEL_FILENAME).write_text("không phải model LightGBM", encoding="utf-8")
    return tmp_path


def _patch_booster(monkeypatch, **attrs):
    monkeypatch.setattr(lightgbm_service.lgb, "Booster", type("Patched", (FakeBooster,), attrs))


def test_missing_model_raises_error_pointing_to_readme(tmp_path):
    with pytest.raises(ModelStartupError) as excinfo:
        load_model(tmp_path / "does-not-exist")

    assert MODEL_FILENAME in str(excinfo.value)
    assert "backend/models/README.md" in str(excinfo.value)


def test_valid_model_is_loaded_from_the_directory(monkeypatch, model_dir):
    _patch_booster(monkeypatch)

    assert load_model(model_dir).model_file == str(model_dir / MODEL_FILENAME)


@pytest.mark.parametrize(
    "features",
    [
        ["L7_PROTO", "TCP_WIN_MAX_OUT", "TCP_WIN_MAX_IN"],  # vd bản top-8
        [FEATURE_NAMES[1], FEATURE_NAMES[0], *FEATURE_NAMES[2:]],  # đủ nhưng sai thứ tự
    ],
)
def test_other_feature_sets_stop_startup(monkeypatch, model_dir, features):
    _patch_booster(monkeypatch, features=features)

    with pytest.raises(ModelStartupError, match="33 đặc trưng"):
        load_model(model_dir)


def test_wrong_number_of_classes_stops_startup(monkeypatch, model_dir):
    _patch_booster(monkeypatch, classes=2)

    with pytest.raises(ModelStartupError, match="2 lớp"):
        load_model(model_dir)


def test_another_seed_stops_startup(monkeypatch, model_dir):
    _patch_booster(monkeypatch, iterations=96)

    with pytest.raises(ModelStartupError, match="96 vòng"):
        load_model(model_dir)


def test_unreadable_model_is_wrapped_with_readme_hint(model_dir):
    with pytest.raises(ModelStartupError, match="Không nạp được") as excinfo:
        load_model(model_dir)

    assert "backend/models/README.md" in str(excinfo.value)


RAW = np.linspace(-2.0, 2.5, N_CLASSES)  # lớp 9 (Ransomware) có raw lớn nhất


class RecordingBooster:
    """Ghi lại mọi lần gọi để kiểm tra đầu vào và khóa."""

    def __init__(self):
        self.calls: list[dict] = []
        self.lock_probe = lambda: False

    def feature_name(self):
        return list(FEATURE_NAMES)

    def current_iteration(self):
        return EXPECTED_BEST_ITERATION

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
    booster = RecordingBooster()
    service = LightGbmModelService(booster)
    booster.lock_probe = service._lock.locked
    return service, booster


def test_every_booster_call_gets_float64_in_model_order_under_lock(fake_service):
    service, booster = fake_service

    values = {name: float(i) for i, name in enumerate(FEATURE_NAMES)}
    shuffled = dict(reversed(values.items()))
    service.predict_flow(shuffled, explain=True)

    assert booster.calls, "booster.predict phải được gọi"
    for call in booster.calls:
        assert call["X"].dtype == np.float64
        assert call["X"].tolist() == [list(values.values())]
    assert all(call["locked"] for call in booster.calls)
    assert not service._lock.locked()


@pytest.fixture(scope="module")
def lightgbm() -> LightGbmModelService:
    if not (LIGHTGBM_DIR / MODEL_FILENAME).is_file():
        pytest.skip("không có model LightGBM tạm cất ở backend/models/lightgbm-33/")
    return LightGbmModelService(load_model(LIGHTGBM_DIR))


def test_real_model_still_reproduces_its_own_report(lightgbm, repaired_frame, data_dir):
    report = json.loads((data_dir / "lightgbm-33/report.json").read_text(encoding="utf-8"))

    pred = lightgbm.predict_proba(repaired_frame).argmax(axis=1)

    actual = confusion_matrix(repaired_frame["target"], pred, labels=range(N_CLASSES))
    assert lightgbm.best_iteration == EXPECTED_BEST_ITERATION == 139
    assert actual.tolist() == report["confusion_matrix"]["counts"]


def test_real_contributions_add_up_to_the_raw_score(lightgbm, repaired_frame):
    rows = repaired_frame.iloc[::5000]
    raw = lightgbm.raw_scores(rows)

    contrib = lightgbm.contributions(rows)

    assert contrib.shape == (len(rows), N_CLASSES, N_FEATURES + 1)
    np.testing.assert_allclose(contrib.sum(axis=2), raw, rtol=0, atol=TOL)
    np.testing.assert_allclose(softmax(raw), lightgbm.predict_proba(rows), rtol=0, atol=TOL)
