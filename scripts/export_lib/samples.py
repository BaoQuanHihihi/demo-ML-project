"""Hai CSV mẫu dạng raw cho trang Hàng loạt (docs/03 mục 5): batch_small, batch_mixed."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from export_lib.constants import BATCH_MIXED_ROWS, BATCH_SMALL_ROWS
from export_lib.frames import raw_csv_frame
from export_lib.sampling import equal_quotas, proportional_quotas, stratified_positions


@dataclass(frozen=True)
class SampleSizes:
    small: int = BATCH_SMALL_ROWS
    mixed: int = BATCH_MIXED_ROWS


DEFAULT_SIZES = SampleSizes()


def sample_frames(
    test_samples: pd.DataFrame, raw_labels: Sequence[str], seed: int, sizes: SampleSizes = DEFAULT_SIZES
) -> dict[str, pd.DataFrame]:
    """batch_small: chia đều theo lớp; batch_mixed: giữ tỷ lệ lớp của tập test."""
    labels = test_samples["target"].to_numpy()
    available = dict(enumerate(np.bincount(labels, minlength=len(raw_labels)).tolist()))
    small = stratified_positions(labels, equal_quotas(available, sizes.small), seed)
    mixed = stratified_positions(labels, proportional_quotas(available, available, sizes.mixed), seed)
    return {
        "samples/batch_small.csv": raw_csv_frame(test_samples, small, raw_labels),
        "samples/batch_mixed.csv": raw_csv_frame(test_samples, mixed, raw_labels),
    }
