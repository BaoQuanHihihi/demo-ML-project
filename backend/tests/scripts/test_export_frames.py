"""Test bảng mẫu test và CSV mẫu (scripts/export_lib/frames.py, samples.py)."""

import numpy as np
import pandas as pd
import pytest

from app.services.catalog import CLASS_NAMES, FEATURE_NAMES, INTEGER_FEATURES
from export_lib.frames import build_test_samples
from export_lib.raw_rows import RawScan
from export_lib.samples import SampleSizes, sample_frames
from export_lib.sampling import equal_quotas, stratified_positions
from tests.raw_helpers import make_raw_frame

RAW_LABELS = [CLASS_NAMES[0], *(name.lower() for name in CLASS_NAMES[1:])]
SIZES = SampleSizes(small=30, mixed=40)
N = 80


def _scan(raw: pd.DataFrame) -> RawScan:
    as_float = raw.astype({name: np.float64 for name in INTEGER_FEATURES})  # reindex của scan cho float
    return RawScan(n_rows=0, repaired_rows={}, raw=as_float, flow_count=np.ones(len(raw), dtype=np.int64))


@pytest.fixture
def test_samples() -> pd.DataFrame:
    """80 dòng: lớp 0 có 40, lớp 1 có 36, lớp 2 có 4; `row_id` cách quãng như phần test thật."""
    raw = make_raw_frame([{"OUT_BYTES": i, "L7_PROTO": 7.178 if i % 2 else 7.0} for i in range(N)])
    target = np.repeat([0, 1, 2], [40, 36, 4])
    return build_test_samples(np.arange(N) * 5, target, _scan(raw), target)


class TestBuildTestSamples:
    def test_columns_and_types(self, test_samples):
        assert list(test_samples.columns) == ["row_id", *FEATURE_NAMES, "target", "flow_count", "pred"]
        assert all(test_samples[name].dtype == np.int64 for name in INTEGER_FEATURES)
        assert test_samples["L7_PROTO"].tolist()[:2] == [7.0, 7.178]

    def test_length_mismatch_is_an_error(self):
        with pytest.raises(ValueError, match="không khớp"):
            build_test_samples(np.arange(2), np.zeros(2), _scan(make_raw_frame(2)), np.zeros(3))


class TestSampleFrames:
    @pytest.fixture
    def outputs(self, test_samples) -> dict[str, pd.DataFrame]:
        return sample_frames(test_samples, RAW_LABELS, seed=42, sizes=SIZES)

    def test_two_files_with_the_33_columns_labels_and_row_id(self, outputs):
        assert list(outputs) == ["samples/batch_small.csv", "samples/batch_mixed.csv"]
        assert [len(frame) for frame in outputs.values()] == [30, 40]
        for frame in outputs.values():
            assert list(frame.columns) == [*FEATURE_NAMES, "Label", "Attack", "row_id"]

    def test_labels_are_written_like_the_original_csv(self, test_samples, outputs):
        targets = test_samples.set_index("row_id")["target"]
        for frame in outputs.values():
            expected = [int(targets[row_id]) for row_id in frame["row_id"]]
            assert frame["Attack"].tolist() == [RAW_LABELS[t] for t in expected]
            assert frame["Label"].tolist() == [int(t != 0) for t in expected]
        assert "scanning" in set(outputs["samples/batch_small.csv"]["Attack"])

    def test_batch_small_is_balanced_by_class(self, outputs):
        counts = outputs["samples/batch_small.csv"]["Attack"].value_counts()

        assert [counts[name] for name in RAW_LABELS[:3]] == [13, 13, 4]

    def test_batch_mixed_keeps_the_class_shares_of_the_test_split(self, outputs):
        counts = outputs["samples/batch_mixed.csv"]["Attack"].value_counts()

        assert [counts[name] for name in RAW_LABELS[:3]] == [20, 18, 2]

    def test_rows_are_the_stratified_draw_with_the_seed(self, test_samples, outputs):
        labels = test_samples["target"].to_numpy()
        available = {i: int((labels == i).sum()) for i in range(10)}

        positions = stratified_positions(labels, equal_quotas(available, 30), 42)

        expected = test_samples["row_id"].to_numpy()[positions].tolist()
        assert outputs["samples/batch_small.csv"]["row_id"].tolist() == expected
