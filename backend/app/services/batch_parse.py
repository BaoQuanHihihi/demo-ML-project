"""F3: đọc CSV raw (NetFlow gốc) trong bộ nhớ và sửa lỗi nProbe (docs/03 mục 4; docs/05 `/api/batch`).

Thứ tự: đọc header → thiếu cột bắt buộc → 422 ngay (trước khi đọc dữ liệu) → đọc dữ liệu → quá nhiều dòng →
413 → `convert_raw` + nhãn `Attack`. Dòng lỗi bị loại riêng (kèm lý do đầu tiên); > 50% dòng lỗi thì cả file
bị từ chối.
"""

import io
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.errors import ApiError
from app.schemas.batch import RejectedRow
from app.services.catalog import FEATURE_NAMES
from app.services.raw_netflow import MissingColumnsError, attack_class_ids, convert_raw, require_raw_columns

MAX_REPORTED_REJECTIONS = 20
MAX_REJECTED_SHARE = 0.5

ATTACK_COLUMN = "Attack"
ATTACK_ISSUE = f"{ATTACK_COLUMN} không phải tên lớp hợp lệ"


@dataclass(frozen=True)
class ParsedBatch:
    n_rows: int
    row_numbers: np.ndarray  # vị trí gốc (từ 0) của các dòng hợp lệ
    raw: pd.DataFrame  # dòng hợp lệ, 33 giá trị gốc (chưa sửa), cùng thứ tự với `features`
    features: pd.DataFrame  # dòng hợp lệ, 33 đặc trưng đã sửa theo thứ tự model, index 0..n_valid-1
    label_ids: np.ndarray | None  # id lớp thật của dòng hợp lệ; None khi file không có cột `Attack`
    rejected: tuple[RejectedRow, ...]  # tối đa `MAX_REPORTED_REJECTIONS` dòng lỗi đầu tiên
    n_rejected: int

    @property
    def n_valid(self) -> int:
        return len(self.row_numbers)


def _invalid(message: str, details: list | None = None) -> ApiError:
    return ApiError(422, "VALIDATION_ERROR", message, details)


def _read(raw: bytes, **options: int | None) -> pd.DataFrame:
    # Toàn bộ ô giữ dạng chuỗi (không suy kiểu) để dòng hỏng không làm hỏng cả cột.
    return pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding="utf-8-sig", **options)


def _read_header(raw: bytes) -> pd.Index:
    """Tên cột đúng như trong file. Đọc như dòng dữ liệu, vì pandas tự đổi tên cột trùng (`IN_BYTES.1`)."""
    first_row = _read(raw, header=None, nrows=1).iloc[0]
    return pd.Index([str(name).strip() for name in first_row])


def _require_columns(columns: pd.Index) -> None:
    try:
        require_raw_columns(columns)
    except MissingColumnsError as exc:
        details = [{"field": name, "issue": "thiếu cột"} for name in exc.missing]
        raise _invalid(str(exc).replace("cột bắt buộc", "cột"), details) from exc


def _reject_repeated_columns(columns: pd.Index) -> None:
    """Hai cột cùng tên (bỏ qua khoảng trắng hai đầu): không biết lấy cột nào nên báo lỗi."""
    used = {*FEATURE_NAMES, ATTACK_COLUMN}
    repeated = [name for name in columns[columns.duplicated()].unique() if name in used]
    if repeated:
        details = [{"field": name, "issue": "cột bị lặp"} for name in repeated]
        raise _invalid(f"File có cột bị lặp: {', '.join(repeated)}", details)


def read_csv(raw: bytes) -> pd.DataFrame:
    """Đọc header trước, thiếu cột thì dừng ngay; sau đó mới đọc dữ liệu."""
    try:
        columns = _read_header(raw)
        _require_columns(columns)
        _reject_repeated_columns(columns)
        frame = _read(raw).rename(columns=lambda name: str(name).strip())
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
        raise _invalid("File không phải CSV hợp lệ", [{"issue": str(exc)}]) from exc
    if not isinstance(frame.index, pd.RangeIndex):
        # Dòng dữ liệu thừa ô (vd dấu phẩy cuối dòng): pandas lấy cột đầu làm index nên mọi cột bị lệch.
        raise _invalid("Dòng dữ liệu có nhiều ô hơn dòng tiêu đề (có thể do dấu phẩy thừa ở cuối dòng)")
    return frame


def _reported(reasons: Mapping[int, str]) -> tuple[RejectedRow, ...]:
    head = sorted(reasons.items())[:MAX_REPORTED_REJECTIONS]
    return tuple(RejectedRow(row=row, reason=text) for row, text in head)


def _check_rejection_share(reasons: Mapping[int, str], n_rows: int) -> None:
    if len(reasons) / n_rows <= MAX_REJECTED_SHARE:
        return
    raise _invalid(
        f"{len(reasons)}/{n_rows} dòng bị lỗi (> {MAX_REJECTED_SHARE:.0%}) — file có thể sai định dạng",
        [r.model_dump() for r in _reported(reasons)],
    )


def parse_batch(raw: bytes, *, max_rows: int) -> ParsedBatch:
    frame = read_csv(raw)
    n_rows = len(frame)
    if n_rows == 0:
        raise _invalid("File không có dòng dữ liệu nào")
    if n_rows > max_rows:
        raise ApiError(413, "PAYLOAD_TOO_LARGE", f"File có {n_rows:,} dòng, tối đa {max_rows:,} dòng")

    conversion = convert_raw(frame)
    reasons = {row.row: f"{row.first.field} {row.first.issue}" for row in conversion.rejected}
    has_labels = ATTACK_COLUMN in frame.columns
    labels = attack_class_ids(frame[ATTACK_COLUMN]) if has_labels else None
    keep = np.ones(conversion.n_valid, dtype=bool)
    if labels is not None:
        keep = labels.notna().to_numpy()[conversion.row_numbers]
        reasons |= {int(row): ATTACK_ISSUE for row in conversion.row_numbers[~keep]}
    _check_rejection_share(reasons, n_rows)

    row_numbers = conversion.row_numbers[keep]
    return ParsedBatch(
        n_rows=n_rows,
        row_numbers=row_numbers,
        raw=conversion.raw.loc[keep].reset_index(drop=True),
        features=conversion.processed.loc[keep].reset_index(drop=True),
        label_ids=None if labels is None else labels.to_numpy(dtype=np.int64, na_value=-1)[row_numbers],
        rejected=_reported(reasons),
        n_rejected=len(reasons),
    )
