"""F4: phát lại tập test như một luồng giám sát (docs/04 F4, docs/05 `/api/stream`).

Mỗi kết nối có bộ chọn luồng và nhịp phát riêng. Dự đoán chạy thật, theo lô nhỏ, trong luồng riêng;
event loop chỉ lo nhịp phát nên các request khác không bị chặn.
"""

import asyncio
import logging
import math
from collections.abc import AsyncGenerator
from contextlib import aclosing
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

import numpy as np
import pandas as pd

from app.schemas.stream import FlowEvent, StreamMode
from app.services.catalog import BENIGN_CLASS, CLASS_NAMES, FEATURE_NAMES
from app.services.model_service import ModelService
from app.services.raw_netflow import convert_raw

logger = logging.getLogger(__name__)

HEARTBEAT_S = 15.0
LOT_S = 0.2  # mỗi lần dự đoán đủ cho chừng này giây phát (50 luồng/giây → 10 luồng)
MAX_CATCH_UP_S = 1.0  # bị kẹt lâu hơn thì bỏ nhịp, không dồn sự kiện


class Heartbeat:
    """Mục giữ kết nối, xen giữa các `FlowEvent`."""


HEARTBEAT: Final = Heartbeat()


class FlowSampler:
    """Rút vị trí dòng có hoàn lại; cùng `seed` → cùng chuỗi, dù rút theo lô lớn hay nhỏ.

    `traffic`: xác suất ∝ `flow_count`. `balanced`: chọn đều lớp (trong các lớp có mặt), rồi đều dòng của lớp.
    """

    def __init__(
        self, targets: np.ndarray, flow_counts: np.ndarray, mode: StreamMode, seed: int | None
    ) -> None:
        self._mode = mode
        self._rng = np.random.default_rng(seed)
        self._cumulative = np.cumsum(flow_counts)
        self._by_class = np.argsort(targets, kind="stable")
        _, self._class_starts, self._class_sizes = np.unique(
            targets[self._by_class], return_index=True, return_counts=True
        )

    def skip(self, n: int) -> None:
        """Bỏ qua `n` luồng đầu mà không rút từng cái."""
        draws_per_flow = 1 if self._mode == "traffic" else 2
        self._rng.bit_generator.advance(n * draws_per_flow)

    def draw(self, n: int) -> np.ndarray:
        # Chỉ dùng `random()`: nó tiêu thụ đúng một số ngẫu nhiên mỗi giá trị nên chia lô không đổi chuỗi.
        if self._mode == "traffic":
            return np.searchsorted(self._cumulative, self._rng.random(n) * self._cumulative[-1], side="right")
        u_class, u_row = self._rng.random((n, 2)).T
        classes = (u_class * len(self._class_sizes)).astype(np.int64)
        offsets = (u_row * self._class_sizes[classes]).astype(np.int64)
        return self._by_class[self._class_starts[classes] + offsets]


@dataclass(frozen=True, slots=True)
class _PredictedFlow:
    row_id: int
    pred_id: int
    confidence: float
    true_id: int


class StreamService:
    """`frame`: các dòng raw của `test_samples.parquet`; cột `pred` không được dùng tới."""

    def __init__(
        self, frame: pd.DataFrame, model: ModelService, max_rate: int, *, heartbeat_s: float = HEARTBEAT_S
    ) -> None:
        self._raw = frame[list(FEATURE_NAMES)]
        self._row_ids = frame["row_id"].to_numpy()
        self._targets = frame["target"].to_numpy()
        self._flow_counts = frame["flow_count"].to_numpy()
        self._model = model
        self._max_rate = max_rate
        self._heartbeat_s = heartbeat_s

    async def stream(
        self, mode: StreamMode, rate: int, seed: int | None, skip: int = 0
    ) -> AsyncGenerator[FlowEvent | Heartbeat]:
        """Phát vô hạn, `rate` luồng/giây (tối đa `max_rate`), tới khi bị đóng hoặc bị hủy."""
        rate = min(rate, self._max_rate)
        sampler = FlowSampler(self._targets, self._flow_counts, mode, seed)
        sampler.skip(skip)
        logger.info("Bắt đầu phát: mode=%s rate=%d seed=%s skip=%d", mode, rate, seed, skip)
        try:
            async with aclosing(_with_heartbeats(self._paced(sampler, rate), self._heartbeat_s)) as items:
                async for item in items:
                    yield item
        finally:
            logger.info("Dừng phát: mode=%s rate=%d seed=%s", mode, rate, seed)

    async def _paced(self, sampler: FlowSampler, rate: int) -> AsyncGenerator[FlowEvent]:
        clock = asyncio.get_running_loop().time
        lot_size = math.ceil(rate * LOT_S)
        seq, due = 0, clock()
        while True:
            # `to_thread`: bị hủy thì trả về ngay, không đợi khóa model đang bận vì một lô CSV lớn.
            for flow in await asyncio.to_thread(self._predict, sampler.draw(lot_size)):
                due = max(due, clock() - MAX_CATCH_UP_S)
                await asyncio.sleep(due - clock())
                seq, due = seq + 1, due + 1 / rate
                yield _to_event(seq, flow)

    def _predict(self, positions: np.ndarray) -> list[_PredictedFlow]:
        conversion = convert_raw(self._raw.iloc[positions])
        if conversion.rejected:  # bỏ qua dòng lỗi sẽ làm lệch nhãn thật so với dự đoán
            bad = conversion.rejected[0]
            row_id = self._row_ids[positions[bad.row]]
            raise ValueError(f"test_samples.parquet, row_id {row_id}: {bad.first.field} {bad.first.issue}")
        probabilities = self._model.predict_proba(conversion.processed)
        return [
            _PredictedFlow(int(row_id), int(pred_id), float(confidence), int(true_id))
            for row_id, pred_id, confidence, true_id in zip(
                self._row_ids[positions],
                probabilities.argmax(axis=1),
                probabilities.max(axis=1),
                self._targets[positions],
                strict=True,
            )
        ]


def _to_event(seq: int, flow: _PredictedFlow) -> FlowEvent:
    pred_class = CLASS_NAMES[flow.pred_id]
    now = datetime.now(UTC).isoformat(timespec="milliseconds")
    return FlowEvent(
        seq=seq,
        ts=now.replace("+00:00", "Z"),
        row_id=flow.row_id,
        pred_class=pred_class,
        confidence=flow.confidence,
        true_class=CLASS_NAMES[flow.true_id],
        is_attack=pred_class != BENIGN_CLASS,
    )


async def _with_heartbeats(
    flows: AsyncGenerator[FlowEvent], interval_s: float
) -> AsyncGenerator[FlowEvent | Heartbeat]:
    """Xen `HEARTBEAT` mỗi `interval_s` giây, kể cả khi `flows` đang kẹt ở một lần dự đoán."""
    clock = asyncio.get_running_loop().time
    beat_at = clock() + interval_s
    pending = asyncio.ensure_future(anext(flows))
    try:
        while True:
            await asyncio.wait({pending}, timeout=max(0.0, beat_at - clock()))
            if clock() >= beat_at:
                beat_at = clock() + interval_s
                yield HEARTBEAT
            if pending.done():
                event = pending.result()
                pending = asyncio.ensure_future(anext(flows))
                yield event
    finally:
        pending.cancel()  # kết thúc luôn `flows`: nó đang dừng ở `sleep` hoặc `to_thread`
