"""Gọi thẳng ứng dụng ASGI để test SSE: `TestClient` đợi hết phản hồi nên không dùng được với luồng vô hạn."""

import asyncio
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI

READ_TIMEOUT_S = 5.0
_END = b""


@dataclass(frozen=True)
class SseEvent:
    name: str
    data: dict[str, Any]


def parse_event(block: str) -> SseEvent:
    fields = dict(line.split(": ", 1) for line in block.strip().splitlines())
    return SseEvent(name=fields["event"], data=json.loads(fields["data"]))


class SseConnection:
    """Một kết nối `GET /api/stream`; `disconnect()` giống trình duyệt đóng `EventSource`."""

    def __init__(self, app: FastAPI, **query: object) -> None:
        self._scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},  # như uvicorn
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/stream",
            "raw_path": b"/api/stream",
            "query_string": urlencode(query).encode(),
            "root_path": "",
            "headers": [],
            "client": ("test", 1),
            "server": ("test", 80),
        }
        self._app = app
        self._chunks: asyncio.Queue[bytes] = asyncio.Queue()
        self._gone = asyncio.Event()
        self.status: int | None = None
        self.headers: dict[str, str] = {}

    async def __aenter__(self) -> SseConnection:
        self.task = asyncio.create_task(self._app(self._scope, self._receive, self._send))
        return self

    async def __aexit__(self, *_: object) -> None:
        self.disconnect()
        await asyncio.wait_for(asyncio.gather(self.task, return_exceptions=True), READ_TIMEOUT_S)

    async def _receive(self) -> dict[str, Any]:
        await self._gone.wait()
        return {"type": "http.disconnect"}

    async def _send(self, message: dict[str, Any]) -> None:
        if message["type"] == "http.response.start":
            self.status = message["status"]
            self.headers = {k.decode(): v.decode() for k, v in message["headers"]}
        else:
            self._chunks.put_nowait(message.get("body", _END))

    def disconnect(self) -> None:
        self._gone.set()

    async def read(self, n: int) -> list[SseEvent]:
        """`n` sự kiện tiếp theo (mỗi sự kiện là một chunk)."""
        chunks = [await asyncio.wait_for(self._chunks.get(), READ_TIMEOUT_S) for _ in range(n)]
        return [parse_event(chunk.decode()) for chunk in chunks]
