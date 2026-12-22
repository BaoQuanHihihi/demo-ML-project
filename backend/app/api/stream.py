"""F4: `GET /api/stream` — phát lại tập test qua Server-Sent Events."""

from collections.abc import AsyncIterable
from contextlib import aclosing
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.deps import SeedQuery, StreamDep
from app.schemas.stream import FlowEvent, StreamMode
from app.services.stream_service import Heartbeat

router = APIRouter(prefix="/api", tags=["stream"])

DEFAULT_RATE = 5
SKIP_MAX = 10**9


# FastAPI hủy generator khi client ngắt kết nối. Kiểu trả về chỉ để đưa `FlowEvent` vào OpenAPI.
@router.get("/stream", response_class=EventSourceResponse)
async def stream(
    service: StreamDep,
    mode: Annotated[
        StreamMode, Query(description="traffic: ∝ flow_count; balanced: đều theo lớp")
    ] = "balanced",
    rate: Annotated[
        int, Query(ge=1, description="Luồng/giây; vượt STREAM_MAX_RATE thì bị hạ về mức đó")
    ] = DEFAULT_RATE,
    seed: SeedQuery = None,
    skip: Annotated[
        int, Query(ge=0, le=SKIP_MAX, description="Bỏ qua từng này luồng đầu của chuỗi (nối tiếp một seed)")
    ] = 0,
) -> AsyncIterable[FlowEvent]:
    """Sự kiện `flow` (dữ liệu là `FlowEvent`) và `heartbeat` (`{}`, mỗi 15 giây)."""
    async with aclosing(service.stream(mode, rate, seed, skip)) as items:
        async for item in items:
            if isinstance(item, Heartbeat):
                yield ServerSentEvent(event="heartbeat", data={})
            else:
                yield ServerSentEvent(event="flow", data=item)
