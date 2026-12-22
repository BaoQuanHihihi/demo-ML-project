"""Bảng mẫu test và CSV mẫu, cả hai ở dạng raw như NF-ToN-IoT-v2.csv."""

from collections.abc import Sequence

import numpy as np
import pandas as pd

from app.services.catalog import BENIGN_CLASS, CLASS_NAMES, FEATURE_NAMES, INTEGER_FEATURES
from export_lib.raw_rows import ATTACK_COLUMN, RawScan

LABEL_COLUMN = "Label"  # nhãn nhị phân của CSV gốc: 0 = Benign, 1 = tấn công
SAMPLE_COLUMNS = (*FEATURE_NAMES, LABEL_COLUMN, ATTACK_COLUMN, "row_id")
_BENIGN_ID = CLASS_NAMES.index(BENIGN_CLASS)


def build_test_samples(
    row_id: np.ndarray, target: np.ndarray, scan: RawScan, pred: np.ndarray
) -> pd.DataFrame:
    """`row_id` + 33 cột raw + `target` + `flow_count` + `pred`, một dòng cho mỗi dòng test."""
    lengths = {len(row_id), len(target), len(scan.raw), len(pred)}
    if len(lengths) != 1:
        raise ValueError(f"Số dòng không khớp giữa nhãn, dòng gốc và dự đoán: {sorted(lengths)}")
    raw = scan.raw.astype({name: np.int64 for name in INTEGER_FEATURES})
    return pd.concat(
        [
            pd.DataFrame({"row_id": np.asarray(row_id, dtype=np.int64)}),
            raw,
            pd.DataFrame(
                {
                    "target": np.asarray(target, dtype=np.int64),
                    "flow_count": scan.flow_count,
                    "pred": np.asarray(pred, dtype=np.int64),
                }
            ),
        ],
        axis=1,
    )


def raw_csv_frame(
    test_samples: pd.DataFrame, positions: np.ndarray, raw_labels: Sequence[str]
) -> pd.DataFrame:
    """Các dòng test ở `positions` dưới dạng CSV gốc: 33 cột + `Label` + `Attack` + `row_id`.

    `raw_labels` là tên lớp như CSV gốc viết (`ddos`), theo thứ tự id lớp.
    """
    rows = test_samples.iloc[positions].reset_index(drop=True)
    target = rows["target"].to_numpy()
    return rows.assign(
        **{
            LABEL_COLUMN: (target != _BENIGN_ID).astype(np.int64),
            ATTACK_COLUMN: [raw_labels[i] for i in target],
        }
    )[list(SAMPLE_COLUMNS)]
