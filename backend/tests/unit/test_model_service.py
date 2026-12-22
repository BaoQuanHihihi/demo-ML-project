"""`load_model`: từ chối khởi động khi `model.txt` thiếu, hỏng hoặc không đúng model 33 đặc trưng."""

import pytest

from app.config import Settings
from app.services import model_service
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.model_service import (
    EXPECTED_BEST_ITERATION,
    MODEL_FILENAME,
    ModelStartupError,
    load_model,
)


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
    monkeypatch.setattr(model_service.lgb, "Booster", type("Patched", (FakeBooster,), attrs))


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


@pytest.mark.model
def test_real_model_passes_startup_checks():
    booster = load_model(Settings().resolved_model_dir)

    assert tuple(booster.feature_name()) == FEATURE_NAMES
    assert booster.current_iteration() == EXPECTED_BEST_ITERATION == 139
