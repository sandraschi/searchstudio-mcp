"""Provider protocol: every provider kind speaks this interface.

A provider returns ``(hits, receipt)`` - results plus a mandatory receipt
describing what happened, even on total failure. Fan-out, merge, and health
consume only this contract.
"""

from __future__ import annotations

import time
from typing import Protocol

import httpx

from .. import __version__
from ..models import ProviderReceipt, SearchHit


class Provider(Protocol):
    name: str
    kind: str

    @property
    def configured(self) -> bool:
        """False = declared stub (missing key/service); caller reports, never fails silent."""
        ...

    async def search(
        self, query: str, limit: int = 10, time_filter: str = "any"
    ) -> tuple[list[SearchHit], ProviderReceipt]: ...


def _receipt(
    name: str,
    kind: str,
    *,
    ok: bool,
    hits: list[SearchHit],
    started_ms: int,
    error: str = "",
    blocked: bool = False,
    configured: bool = True,
    fault_kind: str = "",
    user_message: str = "",
    what_to_do: str = "",
    retry_in: str = "",
    time_filter_applied: bool = False,
    via: str = "",
    goggles_applied: list | None = None,
) -> ProviderReceipt:
    now_ms = int(time.time() * 1000)
    return ProviderReceipt(
        provider=name,
        kind=kind,
        ok=ok,
        latency_ms=max(0, now_ms - started_ms),
        count=len(hits),
        error=error,
        blocked=blocked,
        configured=configured,
        fault_kind=fault_kind,
        user_message=user_message,
        what_to_do=what_to_do,
        retry_in=retry_in,
        time_filter_applied=time_filter_applied,
        via=via,
        goggles_applied=list(goggles_applied or []),
    )


def _now_ms() -> int:
    return int(time.time() * 1000)


def _client(
    timeout_s: float = 20.0, user_agent: str = f"searchstudio-mcp/{__version__}"
) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout_s, connect=8.0),
        headers={"User-Agent": user_agent},
        follow_redirects=True,
    )
