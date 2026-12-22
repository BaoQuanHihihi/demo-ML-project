"""Chia hạn mức theo lớp và rút dòng mẫu tất định từ tập test."""

from collections.abc import Mapping

import numpy as np


def equal_quotas(available: Mapping[int, int], total: int) -> dict[int, int]:
    """Chia `total` dòng đều cho các lớp; lớp không đủ thì lấy hết, phần thiếu dồn cho lớp còn lại.

    Duyệt lớp theo số dòng sẵn có tăng dần: mỗi lớp nhận `min(sẵn có, còn lại // số lớp chưa chia)`.
    """
    if total > sum(available.values()):
        raise ValueError(f"Số dòng yêu cầu {total} vượt tổng số dòng sẵn có {sum(available.values())}")
    order = sorted(available, key=lambda cls: (available[cls], cls))
    quotas: dict[int, int] = {}
    remaining = total
    for left, cls in zip(range(len(order), 0, -1), order, strict=True):
        quotas[cls] = min(available[cls], remaining // left)
        remaining -= quotas[cls]
    if remaining:
        raise ValueError(f"Không chia hết {total} dòng theo lớp (còn dư {remaining})")
    return dict(sorted(quotas.items()))


def proportional_quotas(
    weights: Mapping[int, int], available: Mapping[int, int], total: int
) -> dict[int, int]:
    """Hạn mức ∝ `weights` (số nguyên, vd tổng flow_count của lớp), làm tròn theo phần dư lớn nhất.

    Hòa phần dư → ưu tiên lớp id nhỏ hơn. Hạn mức vượt số dòng sẵn có của lớp → ValueError.
    """
    weight_sum = sum(weights.values())
    if weight_sum <= 0:
        raise ValueError("Tổng trọng số phải > 0")
    base = {cls: total * w // weight_sum for cls, w in weights.items()}
    remainder = {cls: total * w % weight_sum for cls, w in weights.items()}
    extra = sorted(weights, key=lambda cls: (-remainder[cls], cls))[: total - sum(base.values())]
    quotas = {cls: base[cls] + (cls in extra) for cls in sorted(weights)}
    over = [cls for cls, q in quotas.items() if q > available.get(cls, 0)]
    if over:
        detail = ", ".join(f"lớp {cls}: cần {quotas[cls]}, có {available.get(cls, 0)}" for cls in over)
        raise ValueError(f"Hạn mức vượt số dòng sẵn có ({detail})")
    return quotas


def stratified_positions(labels: np.ndarray, quotas: Mapping[int, int], seed: int) -> np.ndarray:
    """Vị trí dòng: mỗi lớp rút đều không lặp đúng hạn mức, rồi xáo trộn (cùng seed → cùng kết quả)."""
    rng = np.random.default_rng(seed)
    labels = np.asarray(labels)
    picked = [
        rng.choice(np.flatnonzero(labels == cls), size=quota, replace=False)
        for cls, quota in sorted(quotas.items())
        if quota > 0
    ]
    return rng.permutation(np.concatenate(picked)).astype(np.int64)
