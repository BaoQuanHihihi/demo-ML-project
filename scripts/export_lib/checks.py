"""Tự kiểm tra trước khi ghi file: bản port của backend phải cho đúng số của ML-project-20261.

Mỗi hàm `*_problems` trả danh sách chỗ lệch (rỗng = khớp); `raise_if_any` gom hết rồi mới báo.
"""

import io
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd

from app.services.catalog import BENIGN_CLASS, CLASS_NAMES, FEATURE_NAMES
from app.services.raw_netflow import attack_class_ids, convert_raw
from export_lib.constants import METRIC_TOLERANCE
from export_lib.frames import LABEL_COLUMN
from export_lib.raw_rows import ATTACK_COLUMN, RawScan, canonical
from export_lib.report import f1_recall
from export_lib.writers import csv_text

BENIGN_ID = CLASS_NAMES.index(BENIGN_CLASS)


class ConsistencyError(RuntimeError):
    """Số liệu sinh ra lệch ML-project-20261 → không ghi file, script thoát với mã 1."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = list(problems)
        super().__init__("Số liệu không khớp:\n" + "\n".join(f"  - {p}" for p in self.problems))


def raise_if_any(problems: Iterable[str]) -> None:
    found = list(problems)
    if found:
        raise ConsistencyError(found)


def class_name_problems(raw_labels: Sequence[str]) -> list[str]:
    """Thứ tự lớp của ML-project-20261 phải trùng thứ tự lớp của backend (chỉ khác hoa thường)."""
    if [name.lower() for name in raw_labels] == [name.lower() for name in CLASS_NAMES]:
        return []
    return [f"thứ tự lớp khác backend: {list(raw_labels)}"]


def scan_problems(scan: RawScan, prepare_summary: Mapping[str, Any]) -> list[str]:
    """Tổng số dòng CSV và số dòng mỗi phép sửa đã đổi phải trùng prepare_summary.json."""
    problems = []
    if scan.n_rows != prepare_summary["rows_before_dedup"]:
        problems.append(f"CSV gốc: {scan.n_rows:,} dòng ≠ {prepare_summary['rows_before_dedup']:,}")
    for name, expected in prepare_summary["repairs"].items():
        actual = scan.repaired_rows.get(name)
        if actual != expected:
            problems.append(f"phép sửa {name}: đổi {actual} dòng ≠ {expected}")
    return problems


def matching_problems(scan: RawScan, dup_count: np.ndarray) -> list[str]:
    """Mọi dòng test phải tìm được dòng gốc, và số dòng trùng phải bằng `dup_count`."""
    unmatched = int(np.sum(scan.flow_count == 0))
    if unmatched:
        return [f"{unmatched} dòng test không tìm được trong CSV gốc"]
    wrong = int(np.sum(scan.flow_count != np.asarray(dup_count)))
    return [f"flow_count lệch dup_count ở {wrong} dòng"] if wrong else []


def conversion_problems(name: str, raw: pd.DataFrame, expected: pd.DataFrame) -> list[str]:
    """`raw` qua `convert_raw` của backend phải ra đúng từng giá trị của dataset.parquet."""
    result = convert_raw(raw)
    if result.rejected:
        first = result.rejected[0]
        return [
            f"{name}: {result.n_rejected} dòng bị loại "
            f"(vd dòng {first.row}: {first.first.field} {first.first.issue})"
        ]
    got, want = canonical(result.processed), canonical(expected)
    wrong = {
        column: int(np.sum(got[column].to_numpy() != want[column].to_numpy())) for column in FEATURE_NAMES
    }
    return [f"{name}: {column} lệch ở {n} dòng" for column, n in wrong.items() if n]


def confusion_problems(counts: np.ndarray, expected: Sequence[Sequence[int]]) -> list[str]:
    """Ma trận nhầm lẫn tính lại bằng model đã copy phải trùng từng ô với metrics.json."""
    wrong = int(np.sum(np.asarray(counts) != np.asarray(expected)))
    return [f"confusion matrix lệch metrics.json ở {wrong} ô"] if wrong else []


def metric_problems(runs: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Macro-F1 từng seed tính lại từ ma trận nhầm lẫn phải trùng số đã ghi trong metrics.json."""
    return [
        f"{key} seed {seed}: macro-F1 tính lại lệch metrics.json"
        for key, run in runs.items()
        for seed, result in run["metrics"]["per_seed"].items()
        if abs(f1_recall(np.asarray(result["confusion_matrix"]))[0].mean() - result["macro_f1"])
        > METRIC_TOLERANCE
    ]


def feature_set_problems(report: Mapping[str, Any]) -> list[str]:
    """SHAP và gain phải nói về đúng 33 đặc trưng; bộ top-k phải là các hạng đầu của SHAP."""
    ranked = [row["feature"] for row in report["shap_ranking"]]
    problems = [
        f"{name}: tập đặc trưng khác model"
        for name in ("shap_ranking", "gain_importance")
        if sorted(row["feature"] for row in report[name]) != sorted(FEATURE_NAMES)
    ]
    top = report["comparison"]["top_features"]
    if sorted(top) != sorted(ranked[: len(top)]):
        problems.append(f"bộ top-{len(top)} không phải {len(top)} hạng đầu TreeSHAP")
    return problems


def sample_file_problems(name: str, frame: pd.DataFrame, test_samples: pd.DataFrame) -> list[str]:
    """Đọc lại CSV mẫu từ đúng chuỗi sẽ ghi (mọi ô là chuỗi, như backend) rồi đối chiếu theo `row_id`."""
    reread = pd.read_csv(io.StringIO(csv_text(frame)), dtype=str, keep_default_na=False)
    row_ids = pd.to_numeric(reread["row_id"]).to_numpy(np.int64)
    rows = test_samples.set_index("row_id").loc[row_ids].reset_index(drop=True)
    targets = rows["target"].to_numpy()
    expected = convert_raw(rows).processed
    attack = attack_class_ids(reread[ATTACK_COLUMN]).fillna(-1).to_numpy(np.int64)
    label = pd.to_numeric(reread[LABEL_COLUMN]).to_numpy()
    checks = {ATTACK_COLUMN: attack != targets, LABEL_COLUMN: label != (targets != BENIGN_ID)}
    return conversion_problems(name, reread, expected) + [
        f"{name}: {column} lệch nhãn ở {int(bad.sum())} dòng" for column, bad in checks.items() if bad.any()
    ]
