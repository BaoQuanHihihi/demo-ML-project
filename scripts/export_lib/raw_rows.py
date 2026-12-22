"""Tìm lại dòng gốc trong NF-ToN-IoT-v2.csv cho từng dòng test của dataset.parquet (docs/03 mục 5).

dataset.parquet chỉ giữ giá trị đã sửa. Demo cần giá trị **trước khi sửa** để chạy đúng luồng raw → model,
nên đọc lại CSV gốc theo khối, sửa bằng `repair_frame` của backend rồi khớp theo (33 đặc trưng, nhãn).
Mỗi dòng test lấy dòng gốc xuất hiện đầu tiên, như bước khử trùng lặp của ML-project-20261.
"""

from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv

from app.services.catalog import FEATURE_NAMES, INTEGER_FEATURES, L7_COLUMN
from app.services.raw_netflow import attack_class_ids, repair_frame
from app.services.repair import RULE_BY_COLUMN, RepairRule

ATTACK_COLUMN = "Attack"
CSV_BLOCK_BYTES = 32 * 1024 * 1024
SCAN_WORKERS = 4  # numpy và hàm băm của pandas nhả GIL nên luồng là đủ; RAM ≈ vài khối mỗi luồng
L7_DECIMALS = 4  # nDPI ghi tối đa 3 chữ số thập phân
_KEY, _COUNT = "_key", "_count"


@dataclass(frozen=True, eq=False)
class RawScan:
    n_rows: int  # tổng số dòng CSV
    repaired_rows: Mapping[str, int]  # tên phép sửa → số dòng bị đổi trên toàn CSV
    raw: pd.DataFrame  # dòng gốc của từng khóa cần tìm, cùng thứ tự; khóa không thấy → toàn NaN
    flow_count: np.ndarray  # số dòng CSV trùng với từng khóa; không thấy → 0


def canonical(frame: pd.DataFrame) -> pd.DataFrame:
    """33 đặc trưng, số nguyên int64, L7_PROTO làm tròn 4 chữ số.

    pandas đọc CSV lệch 1 ulp ở vài giá trị L7 (5.203…), pyarrow thì không; làm tròn để hai nguồn so được.
    """
    typed = frame[list(FEATURE_NAMES)].astype({name: np.int64 for name in INTEGER_FEATURES})
    return typed.assign(**{L7_COLUMN: typed[L7_COLUMN].astype(np.float64).round(L7_DECIMALS)})


def row_keys(processed: pd.DataFrame, class_ids: np.ndarray) -> np.ndarray:
    """Khóa băm 64 bit của (33 đặc trưng đã sửa, lớp)."""
    keyed = canonical(processed).assign(**{ATTACK_COLUMN: np.asarray(class_ids, dtype=np.int64)})
    return pd.util.hash_pandas_object(keyed, index=False).to_numpy()


def _blocks(path: Path, block_bytes: int) -> Iterator[pd.DataFrame]:
    types = {name: pa.int64() for name in INTEGER_FEATURES} | {L7_COLUMN: pa.float64()}
    reader = pacsv.open_csv(
        path,
        read_options=pacsv.ReadOptions(block_size=block_bytes),
        convert_options=pacsv.ConvertOptions(
            include_columns=[*FEATURE_NAMES, ATTACK_COLUMN], column_types=types
        ),
    )
    for batch in reader:
        if batch.num_rows:
            yield batch.to_pandas()


def _changed_rows(raw: pd.DataFrame, repaired: pd.DataFrame) -> dict[str, int]:
    changed = {rule: np.zeros(len(raw), dtype=bool) for rule in RepairRule}
    for column, rule in RULE_BY_COLUMN.items():
        changed[rule] |= raw[column].to_numpy() != repaired[column].to_numpy()
    return {rule.value: int(rows.sum()) for rule, rows in changed.items()}


def _collapse(rows: pd.DataFrame) -> pd.DataFrame:
    """Mỗi khóa một dòng: giữ dòng đầu tiên, cộng dồn số lần xuất hiện."""
    counts = rows.groupby(_KEY, sort=False)[_COUNT].sum()
    first = rows.drop_duplicates(_KEY).drop(columns=_COUNT)
    return first.assign(**{_COUNT: counts.to_numpy()})


def _class_ids(labels: pd.Series) -> np.ndarray:
    """Id lớp của cột nhãn; chỉ chuẩn hóa mỗi nhãn khác nhau một lần."""
    codes, names = pd.factorize(labels)
    ids = attack_class_ids(pd.Series(names, dtype=object))
    if (codes < 0).any() or ids.isna().any():
        raise ValueError(f"CSV gốc có nhãn {ATTACK_COLUMN} không thuộc 10 lớp")
    return ids.to_numpy(dtype=np.int64)[codes]


@dataclass(frozen=True, eq=False)
class _BlockResult:
    n_rows: int
    changed: Mapping[str, int]
    hits: pd.DataFrame


def _scan_block(block: pd.DataFrame, wanted: np.ndarray) -> _BlockResult:
    raw = block[list(FEATURE_NAMES)]
    repaired = repair_frame(raw)
    keys = row_keys(repaired, _class_ids(block[ATTACK_COLUMN]))
    hit = np.isin(keys, wanted)
    return _BlockResult(
        n_rows=len(raw),
        changed=_changed_rows(raw, repaired),
        hits=_collapse(raw[hit].assign(**{_KEY: keys[hit], _COUNT: 1})),
    )


def scan_raw_csv(path: Path, wanted: np.ndarray, *, block_bytes: int = CSV_BLOCK_BYTES) -> RawScan:
    """Đọc toàn bộ CSV gốc một lượt, chỉ giữ các dòng có khóa nằm trong `wanted`.

    `pool.map` trả kết quả đúng thứ tự khối, nên "dòng đầu tiên" vẫn là dòng đầu tiên trong file.
    """
    scan_block = partial(_scan_block, wanted=wanted)
    with ThreadPoolExecutor(SCAN_WORKERS) as pool:
        blocks = list(pool.map(scan_block, _blocks(path, block_bytes), buffersize=SCAN_WORKERS))
    if not blocks:
        raise ValueError(f"{path} không có dòng dữ liệu nào")

    found = _collapse(pd.concat([block.hits for block in blocks], ignore_index=True))
    found = found.set_index(_KEY).reindex(wanted)
    return RawScan(
        n_rows=sum(block.n_rows for block in blocks),
        repaired_rows={rule.value: sum(b.changed[rule.value] for b in blocks) for rule in RepairRule},
        raw=found[list(FEATURE_NAMES)].reset_index(drop=True),
        flow_count=found[_COUNT].fillna(0).to_numpy(dtype=np.int64),
    )
