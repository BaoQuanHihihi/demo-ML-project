"""F4: chọn luồng, dự đoán theo lô và nhịp phát của `StreamService` (docs/04 F4, AC4.2, AC4.3)."""

import asyncio
import itertools
import threading
import time

import numpy as np
import pandas as pd
import pytest

from app.schemas.stream import FlowEvent
from app.services.catalog import CLASS_NAMES
from app.services.stream_service import HEARTBEAT, HEARTBEAT_S, FlowSampler, StreamService
from tests.fakes import FakeFlowModel
from tests.raw_helpers import make_raw_frame

FAST = 5_000  # luồng/giây: test không phải chờ nhịp phát thật
TARGETS = [0] * 6 + [3] * 3 + [7]
FLOW_COUNTS = [1, 2, 3, 4, 10, 20, 5, 5, 40, 10]


def _frame() -> pd.DataFrame:
    """10 dòng: lớp 0 (6), 3 (3), 7 (1). Model giả đoán lớp = OUT_BYTES mod 10; `pred` cố ý sai hết."""
    raw = make_raw_frame([{"OUT_BYTES": 5040 + target} for target in TARGETS])
    return raw.assign(row_id=np.arange(100, 110), target=TARGETS, flow_count=FLOW_COUNTS, pred=9)


def _service(model=None, *, frame=None, max_rate=FAST, **kwargs) -> StreamService:
    return StreamService(_frame() if frame is None else frame, model or FakeFlowModel(), max_rate, **kwargs)


async def _take(stream, n: int) -> list:
    """`n` mục đầu tiên rồi đóng luồng phát."""
    try:
        return [await anext(stream) for _ in range(n)]
    finally:
        await stream.aclose()


def _run(service: StreamService, n: int, *, mode="balanced", rate=FAST, seed=1) -> list[FlowEvent]:
    return asyncio.run(_take(service.stream(mode, rate, seed), n))


def _content(events: list[FlowEvent]) -> list[dict]:
    return [event.model_dump(exclude={"ts"}) for event in events]


class SlowModel(FakeFlowModel):
    """Dự đoán chờ `release` như khi khóa model đang bị một lô CSV lớn giữ."""

    def __init__(self) -> None:
        super().__init__()
        self.started = threading.Event()
        self.release = threading.Event()

    def predict_proba(self, frame):
        self.started.set()
        self.release.wait(timeout=5)
        return super().predict_proba(frame)


# ------------------------------------------- chọn luồng


@pytest.mark.parametrize("mode", ["traffic", "balanced"])
def test_ac4_2_same_seed_gives_the_same_first_100_events(mode):
    first = _content(_run(_service(), 100, mode=mode, seed=42))
    second = _content(_run(_service(), 100, mode=mode, seed=42))
    other = _content(_run(_service(), 100, mode=mode, seed=43))

    assert first == second
    assert first != other


@pytest.mark.parametrize("mode", ["traffic", "balanced"])
def test_ac4_2_sequence_does_not_depend_on_rate(mode):
    """Tốc độ đổi kích thước lô, nhưng diễn tập ở tốc độ nào cũng phải ra cùng chuỗi luồng."""
    slow = _content(_run(_service(), 100, mode=mode, rate=333))
    fast = _content(_run(_service(), 100, mode=mode, rate=FAST))

    assert slow == fast


def test_without_seed_each_stream_is_different():
    service = _service()

    assert _content(_run(service, 50, seed=None)) != _content(_run(service, 50, seed=None))


def test_traffic_mode_samples_rows_in_proportion_to_flow_count():
    sampler = FlowSampler(np.array(TARGETS), np.array(FLOW_COUNTS), "traffic", seed=0)

    observed = np.bincount(sampler.draw(100_000), minlength=len(TARGETS)) / 100_000

    np.testing.assert_allclose(observed, np.array(FLOW_COUNTS) / sum(FLOW_COUNTS), atol=0.005)


def test_balanced_mode_samples_classes_uniformly_and_rows_uniformly_within_a_class():
    targets = np.array(TARGETS)
    sampler = FlowSampler(targets, np.array(FLOW_COUNTS), "balanced", seed=0)

    observed = np.bincount(sampler.draw(100_000), minlength=len(TARGETS)) / 100_000

    expected = np.array([1 / 3 / np.sum(targets == target) for target in targets])
    np.testing.assert_allclose(observed, expected, atol=0.005)


def test_real_test_split_covers_all_classes_when_balanced_and_follows_traffic_otherwise(test_frame):
    targets, flow_counts = (test_frame[name].to_numpy() for name in ("target", "flow_count"))
    n = 200_000

    balanced = targets[FlowSampler(targets, flow_counts, "balanced", seed=0).draw(n)]
    traffic = targets[FlowSampler(targets, flow_counts, "traffic", seed=0).draw(n)]

    np.testing.assert_allclose(np.bincount(balanced) / n, np.full(len(CLASS_NAMES), 0.1), atol=0.005)
    np.testing.assert_allclose(
        np.bincount(traffic, minlength=10) / n,
        np.bincount(targets, weights=flow_counts) / flow_counts.sum(),
        atol=0.005,
    )


# ------------------------------------------- dự đoán


def test_events_carry_the_live_prediction_not_the_stored_pred_column():
    events = _run(_service(), 30)

    assert [event.seq for event in events] == list(range(1, 31))
    for event in events:
        position = event.row_id - 100
        assert event.true_class == CLASS_NAMES[TARGETS[position]]
        assert event.pred_class == event.true_class  # cột `pred` (9 = Ransomware) bị bỏ qua
        assert event.confidence == pytest.approx(0.91)
        assert event.is_attack == (event.pred_class != "Benign")
    assert {event.is_attack for event in events} == {True, False}


def test_rows_go_through_the_nprobe_repairs_before_the_model():
    class RecordingModel(FakeFlowModel):
        icmp_types: set[int] = set()

        def predict_proba(self, frame):
            self.icmp_types |= set(frame["ICMP_TYPE"])
            return super().predict_proba(frame)

    model = RecordingModel()
    frame = _frame().assign(ICMP_TYPE=2048)  # PROTOCOL = 6 (TCP) → phép sửa đưa ICMP_TYPE về 0

    _run(_service(model, frame=frame), 20)

    assert model.icmp_types == {0}


def test_invalid_stored_row_stops_the_stream_instead_of_misaligning_labels():
    with pytest.raises(ValueError, match="IN_BYTES"):
        _run(_service(frame=_frame().assign(IN_BYTES=-1)), 1)


@pytest.mark.model
def test_real_model_predictions_match_the_offline_ones(real_service, test_frame):
    service = StreamService(test_frame, real_service, FAST)

    events = _run(service, 300, mode="balanced", seed=0)

    stored = test_frame.set_index("row_id")["pred"]
    assert [e.pred_class for e in events] == [CLASS_NAMES[stored[e.row_id]] for e in events]


# ------------------------------------------- nhịp phát


def test_events_are_paced_at_the_requested_rate():
    started = time.perf_counter()
    _run(_service(), 21, rate=50)
    elapsed = time.perf_counter() - started

    assert 0.4 <= elapsed < 0.8  # 20 khoảng × 20 ms


def test_rate_is_capped_at_max_rate():
    started = time.perf_counter()
    _run(_service(max_rate=50), 21, rate=1_000_000)

    assert time.perf_counter() - started >= 0.4


def test_after_a_stall_missed_events_are_dropped_from_the_schedule_not_burst():
    """Kẹt 1,5 s ở 50 luồng/giây: chỉ phát bù tối đa 1 giây, không dồn cả 75 sự kiện."""

    class StallOnce(FakeFlowModel):
        calls = 0

        def predict_proba(self, frame):
            self.calls += 1
            if self.calls == 2:
                time.sleep(1.5)
            return super().predict_proba(frame)

    async def main() -> int:
        stream = _service(StallOnce()).stream("balanced", 50, 1)
        for _ in range(11):  # lô đầu 10 sự kiện; sự kiện 11 phải đợi lô bị kẹt
            await anext(stream)
        resumed = time.perf_counter()
        n_burst = 0
        while time.perf_counter() - resumed < 0.1:
            await anext(stream)
            n_burst += 1
        await stream.aclose()
        return n_burst

    assert 40 <= asyncio.run(main()) <= 60


def test_prediction_does_not_block_the_event_loop():
    async def main() -> float:
        model = SlowModel()
        stream = _service(model).stream("balanced", FAST, 1)
        first = asyncio.create_task(anext(stream))
        gaps, last = [], time.perf_counter()
        for _ in range(30):
            await asyncio.sleep(0.01)
            now = time.perf_counter()
            gaps.append(now - last)
            last = now
        assert model.started.is_set() and not first.done()
        model.release.set()
        await first
        await stream.aclose()
        return max(gaps)

    assert asyncio.run(main()) < 0.1


# ------------------------------------------- heartbeat


def test_heartbeat_interval_is_15_seconds():
    assert HEARTBEAT_S == 15


def test_heartbeats_are_interleaved_at_a_fixed_interval():
    async def main() -> list[float]:
        stream = _service(heartbeat_s=0.1).stream("balanced", 50, 1)
        started, beats = time.perf_counter(), []
        async for item in stream:
            if item is HEARTBEAT:
                beats.append(time.perf_counter() - started)
            if len(beats) == 3:
                await stream.aclose()
                return beats

    beats = asyncio.run(main())

    assert beats == pytest.approx([0.1, 0.2, 0.3], abs=0.05)


def test_heartbeat_does_not_change_the_flow_sequence():
    with_beats = asyncio.run(_take(_service(heartbeat_s=0.005).stream("balanced", 500, 1), 60))
    flows = [item for item in with_beats if item is not HEARTBEAT]

    assert len(flows) < 60
    assert _content(flows) == _content(_run(_service(), len(flows)))


def test_heartbeat_keeps_going_while_a_prediction_is_stuck():
    async def main() -> list:
        model = SlowModel()
        try:
            return await _take(_service(model, heartbeat_s=0.05).stream("balanced", 50, 1), 3)
        finally:
            model.release.set()

    assert list(itertools.dropwhile(lambda item: item is HEARTBEAT, asyncio.run(main()))) == []

@pytest.mark.parametrize("mode", ["traffic", "balanced"])
def test_skip_resumes_the_seeded_sequence_where_it_stopped(mode):
    """Tạm dừng rồi chạy tiếp mở kết nối mới: `skip` bỏ qua các luồng đã nhận, không phát lại."""
    whole = _content(_run(_service(), 60, mode=mode, seed=42))
    events = asyncio.run(_take(_service().stream(mode, FAST, 42, skip=25), 35))

    assert [event.seq for event in events] == list(range(1, 36))
    assert [{**event, "seq": event["seq"] + 25} for event in _content(events)] == whole[25:]
