"""Record of recent HTTP requests, read by the installer smoke test.

``GET /api/request-log`` returns ``{"count": total_seen, "requests": [last 200]}``. The
test compares ``count`` before and after clicking through the app, which proves that
the pages reach this backend. Query strings are never recorded.
"""

from __future__ import annotations

import time
from collections import deque

from starlette.responses import JSONResponse

LOG_PATH = "/api/request-log"
_entries: deque[dict] = deque(maxlen=200)
_count = 0


class RequestLogMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        global _count
        if scope["type"] == "http":
            path = scope["path"]
            if path != LOG_PATH and not path.startswith("/mcp"):
                _count += 1
                _entries.append({"ts": time.time(), "method": scope["method"], "path": path})
        await self.app(scope, receive, send)


async def request_log(request):
    return JSONResponse({"count": _count, "requests": list(_entries)})
