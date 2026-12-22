"""Lấy mẫu từ tập test (AC1.1, AC1.4; docs/05-api.md `GET /api/samples`)."""

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES
from app.services.data_files import DataStartupError
from app.services.raw_netflow import convert_raw
from app.services.sample_service import Sample, SampleNotFoundError, SampleService
from tests.raw_helpers import make_raw_frame


def _synthetic_frame() -> pd.DataFrame:
    """6 mẫu: lớp 0 (2 đúng), lớp 3 (1 đúng, 1 sai), lớp 7 (2 đúng)."""
    raw = make_raw_frame([{"OUT_BYTES": 10 * i, "L7_PROTO": 7.178 if i == 3 else 7.0} for i in range(6)])
    return raw.assign(
        row_id=np.arange(100, 106),
        target=[0, 0, 3, 3, 7, 7],
        flow_count=[1, 2, 3, 4, 5, 6],
        pred=[0, 0, 3, 5, 7, 7],
    )


@pytest.fixture
def service() -> SampleService:
    return SampleService(_synthetic_frame())


def test_draw_by_class_returns_a_row_of_that_class(service):
    for _ in range(10):
        sample = service.draw(class_id=7)

        assert isinstance(sample, Sample)
        assert sample.true_class_id == 7
        assert sample.row_id in {104, 105}


def test_draw_misclassified_returns_only_wrong_predictions(service):
    sample = service.draw(misclassified=True)

    assert (sample.row_id, sample.true_class_id, sample.predicted_class_id) == (103, 3, 5)


@pytest.mark.parametrize("filters", [{"class_id": 0, "misclassified": True}, {"class_id": 9}])
def test_no_matching_row_is_not_found(service, filters):
    with pytest.raises(SampleNotFoundError):
        service.draw(**filters)


def test_same_seed_gives_same_sample(service):
    first = [service.draw(seed=s).row_id for s in range(20)]
    second = [service.draw(seed=s).row_id for s in range(20)]

    assert first == second
    assert len(set(first)) > 1


def test_features_are_the_original_csv_values_with_python_types(service):
    sample = service.draw(misclassified=True)

    assert list(sample.features) == list(FEATURE_NAMES)
    assert sample.features["OUT_BYTES"] == 30 and type(sample.features["OUT_BYTES"]) is int
    assert sample.features["L7_PROTO"] == 7.178 and type(sample.features["L7_PROTO"]) is float
    assert sample.flow_count == 4 and type(sample.flow_count) is int


@pytest.mark.parametrize("column", ["pred", "IN_PKTS"])
def test_missing_columns_are_rejected(column):
    with pytest.raises(DataStartupError, match=column):
        SampleService(_synthetic_frame().drop(columns=[column]))


def test_from_parquet_missing_file_points_to_make_samples(tmp_path):
    with pytest.raises(DataStartupError, match="make samples"):
        SampleService.from_parquet(tmp_path / "test_samples.parquet")


# ------------------------------------------- dữ liệu thật (có commit, không cần model)


@pytest.fixture(scope="module")
def real_samples(data_dir) -> SampleService:
    return SampleService.from_parquet(data_dir / "test_samples.parquet")


def test_real_data_covers_the_whole_test_split(real_samples):
    assert real_samples.n_rows == 207_620


@pytest.mark.parametrize("class_id", range(len(CLASS_NAMES)))
def test_ac1_1_class_sample_passes_input_validation(real_samples, class_id):
    for seed in range(15):
        sample = real_samples.draw(class_id=class_id, seed=seed)

        assert sample.true_class_id == class_id
        assert convert_raw(pd.DataFrame([sample.features])).n_rejected == 0


@pytest.mark.parametrize("class_id", [None, *range(len(CLASS_NAMES))])
def test_ac1_4_misclassified_sample_always_has_pred_not_target(real_samples, class_id):
    for seed in range(15):
        sample = real_samples.draw(class_id=class_id, misclassified=True, seed=seed)

        assert sample.predicted_class_id != sample.true_class_id
        assert class_id is None or sample.true_class_id == class_id


def test_real_rows_match_the_ml_project_after_repair(ml_project, repaired_frame):
    """Dòng gốc trong test_samples.parquet, sau khi sửa, phải trùng phần test của dataset.parquet."""
    dataset = pd.read_parquet(ml_project / "data/processed/dataset.parquet").set_index("row_id")
    expected = dataset.loc[repaired_frame["row_id"]]

    for name in FEATURE_NAMES:
        np.testing.assert_allclose(
            repaired_frame[name].to_numpy(), expected[name].to_numpy(), rtol=1e-12, err_msg=name
        )
    np.testing.assert_array_equal(repaired_frame["flow_count"], expected["dup_count"])


def test_get_returns_the_row_with_that_row_id(service):
    sample = service.get(103)

    assert (sample.row_id, sample.true_class_id, sample.flow_count) == (103, 3, 4)
    assert sample.features["L7_PROTO"] == 7.178


@pytest.mark.parametrize("row_id", [0, 99, 106, 2**63 - 1])
def test_get_unknown_row_id_is_not_found(service, row_id):
    with pytest.raises(SampleNotFoundError):
        service.get(row_id)
