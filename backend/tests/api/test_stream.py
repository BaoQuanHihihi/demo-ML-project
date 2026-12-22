"""`GET /api/stream` (docs/05-api.md; AC4.2, AC4.3), qua ASGI như uvicorn gọi."""

import asyncio
import re
import time

import numpy as np
import pytest

from app.config import Settings
from app.main import create_app
from app.services.stream_service import StreamService
from tests.asgi_stream import SseConnection
from tests.fakes import FakeFlowModel
from tests.raw_helpers import make_raw_frame
from tests.unit.test_stream_service import SlowModel

STOP_LIMIT_S = 1.0  # AC4.3


def _app(model=None, *, max_rate=5_000, **kwargs):
    frame = make_raw_frame([{"OUT_BYTES": 5040 + i} for i in range(10)]).assign(
        row_id=np.arange(10), target=np.arange(10), flow_count=1, pred=0
    )
    app = create_app(Settings(_env_file=None))
    app.state.stream = StreamService(frame, model or FakeFlowModel(), max_rate, **kwargs)
    return app


def _read(app, n: int, **query):
    async def main():
        async with SseConnection(app, **query) as connection:
            return await connection.read(n), connection

    return asyncio.run(main())


def test_streams_flow_events_in_the_documented_format():
    events, connection = _read(_app(), 3, mode="balanced", rate=1000, seed=1)

    assert connection.status == 200
    assert connection.headers["content-type"].startswith("text/event-stream")
    assert connection.headers["cache-control"] == "no-cache"
    assert [event.name for event in events] == ["flow"] * 3
    assert [event.data["seq"] for event in events] == [1, 2, 3]
    data = events[0].data
    assert list(data) == ["seq", "ts", "row_id", "pred_class", "confidence", "true_class", "is_attack"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", data["ts"])


def test_ac4_2_same_seed_gives_the_same_first_100_events():
    def run() -> list[dict]:
        events, _ = _read(_app(), 100, mode="traffic", rate=2000, seed=7)
        return [{k: v for k, v in event.data.items() if k != "ts"} for event in events]

    assert run() == run()


def test_skip_starts_the_seeded_sequence_part_way():
    def rows(n: int, **query) -> list[int]:
        events, _ = _read(_app(), n, rate=2000, seed=7, **query)
        return [event.data["row_id"] for event in events]

    assert rows(20, skip=30) == rows(50)[30:]


def test_heartbeat_event_has_an_empty_object():
    events, _ = _read(_app(heartbeat_s=0.02), 20, rate=100)

    beats = [event for event in events if event.name == "heartbeat"]
    assert beats and all(event.data == {} for event in beats)


def test_rate_above_the_maximum_is_capped_not_rejected():
    started = time.perf_counter()
    _, connection = _read(_app(max_rate=50), 21, rate=100_000)

    assert connection.status == 200
    assert time.perf_counter() - started >= 0.4


@pytest.mark.parametrize("rate", [1, 50])
def test_ac4_3_client_disconnect_stops_the_loop_within_one_second(rate, caplog):
    caplog.set_level("INFO", logger="app.services.stream_service")

    async def main() -> float:
        async with SseConnection(_app(), rate=rate) as connection:
            await connection.read(1)
            assert "Dừng phát" not in caplog.text
            connection.disconnect()
            started = time.perf_counter()
            while "Dừng phát" not in caplog.text or not connection.task.done():
                assert time.perf_counter() - started < STOP_LIMIT_S
                await asyncio.sleep(0.005)
            return time.perf_counter() - started

    assert asyncio.run(main()) < STOP_LIMIT_S


def test_ac4_3_disconnect_does_not_wait_for_a_stuck_prediction():
    model = SlowModel()

    async def main() -> None:
        async with SseConnection(_app(model), rate=50) as connection:
            while not model.started.is_set():
                await asyncio.sleep(0.005)
            connection.disconnect()
            await asyncio.wait_for(asyncio.shield(connection.task), STOP_LIMIT_S)
            model.release.set()

    try:
        asyncio.run(main())
    finally:
        model.release.set()


@pytest.mark.parametrize(
    "params", [{"mode": "random"}, {"rate": 0}, {"rate": "nhanh"}, {"seed": -1}], ids=str
)
def test_invalid_query_is_bad_request(stub_client, params):
    response = stub_client().get("/api/stream", params=params)

    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == next(iter(params))


def test_returns_503_when_not_loaded(stub_client):
    response = stub_client(stream=None).get("/api/stream")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "MODEL_NOT_READY"


def test_openapi_exposes_the_event_schema_for_the_frontend():
    schemas = _app().openapi()["components"]["schemas"]

    assert set(schemas["FlowEvent"]["required"]) == {
        "seq", "ts", "row_id", "pred_class", "confidence", "true_class", "is_attack",
    }  # fmt: skip


@pytest.mark.model
def test_real_app_streams_from_the_test_split(real_client, test_frame):
    events, _ = _read(real_client.app, 20, mode="balanced", rate=50, seed=0)

    targets = test_frame.set_index("row_id")["target"]
    assert all(event.data["row_id"] in targets.index for event in events)
