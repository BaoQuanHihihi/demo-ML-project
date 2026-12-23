"""Test scripts/export_logreg.py: lấy tham số từ pipeline sklearn đã lưu, không cần code của dự án đó."""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

import export_logreg
from app.config import Settings
from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.model_service import EXPECTED_SOURCE, MODEL_FILENAME, ModelService, load_model
from export_lib.logreg_model import LOG1P_FUNCTION, PICKLED_MODULES, _pickle_stubs, load_pipeline

CLASS_IDS = tuple(range(len(CLASS_NAMES)))


def _save_pipeline(path: Path, labels=CLASS_IDS, func_name: str = LOG1P_FUNCTION) -> Pipeline:
    """Pipeline nhỏ lưu như ML-project-20261: hàm log1p được pickle theo tên `src.models.preprocessing.*`."""
    rng = np.random.default_rng(0)
    y = np.repeat(np.array(labels), 5)
    X = pd.DataFrame(rng.uniform(0, 100, (len(y), len(FEATURE_NAMES))), columns=list(FEATURE_NAMES))
    path.parent.mkdir(parents=True, exist_ok=True)
    with _pickle_stubs():
        module = sys.modules["src.models.preprocessing"]

        def log1p(values):
            return np.log1p(values)

        log1p.__module__, log1p.__qualname__, log1p.__name__ = module.__name__, func_name, func_name
        setattr(module, func_name, log1p)
        pipeline = Pipeline(
            [
                ("transform", FunctionTransformer(log1p, validate=False)),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=10, max_iter=2000)),
            ]
        ).fit(X, y)
        joblib.dump(pipeline, path)
    return pipeline


def test_exported_model_predicts_like_the_saved_pipeline(tmp_path):
    pipeline = _save_pipeline(tmp_path / "ml" / EXPECTED_SOURCE / "model.joblib")

    assert export_logreg.main(["--ml-project", str(tmp_path / "ml"), "--out", str(tmp_path / "out")]) == 0

    X = pd.DataFrame(np.full((1, len(FEATURE_NAMES)), 3.0), columns=list(FEATURE_NAMES))
    service = ModelService(load_model(tmp_path / "out"))
    np.testing.assert_allclose(service.predict_proba(X), pipeline.predict_proba(X), atol=1e-12)


def test_missing_source_exits_2_without_writing(tmp_path, capsys):
    code = export_logreg.main(["--ml-project", str(tmp_path / "nope"), "--out", str(tmp_path / "out")])

    assert code == 2
    assert "model.joblib" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_model_trained_without_log1p_is_refused(tmp_path):
    _save_pipeline(tmp_path / "model.joblib", func_name="frame_finite_float64")

    with pytest.raises(ValueError, match="log1p"):
        load_pipeline(tmp_path / "model.joblib")


def test_class_labels_must_be_consecutive_ids(tmp_path):
    source = tmp_path / EXPECTED_SOURCE / "model.joblib"
    _save_pipeline(source, labels=[i + 1 for i in CLASS_IDS])

    with pytest.raises(ValueError, match="0..K-1"):
        export_logreg.export_model(tmp_path, tmp_path / "out")


def test_opening_a_model_leaves_no_fake_modules_behind(tmp_path):
    _save_pipeline(tmp_path / "model.joblib")

    load_pipeline(tmp_path / "model.joblib")

    assert not set(PICKLED_MODULES) & set(sys.modules)


@pytest.mark.model
def test_fresh_export_matches_the_deployed_model(ml_project, tmp_path):
    if not (ml_project / EXPECTED_SOURCE / "model.joblib").is_file():
        pytest.skip("không có thư mục runs/ của ML-project-20261")

    path = export_logreg.export_model(ml_project, tmp_path)

    deployed = Settings().resolved_model_dir / MODEL_FILENAME
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(deployed.read_text(encoding="utf-8"))
