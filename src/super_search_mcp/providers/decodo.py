"""Decodo provider (serp, keyed with declared stub).

Web Data API /search: POST data.decodo.com/v1/search with Bearer token.
Returns Google organic results + top stories as JSON in under a second.
Same key also covers /scrape, /map, /crawl (not wired here).

Docs: help.decodo.com/docs/web-data-api-search-introduction
Params: query (required), geo/gl/locale/uule/page (geo-targeting only).
No native time filter: runs unfiltered and says so
(time_filter_applied=False), same contract as DDG/Wikipedia.

Free plan: up to 10K recurring requests, no card (dashboard.decodo.com).
Without DECODO_API_KEY: declared stub, fan-out continues.
"""

from __future__ import annotations

from ..models import SearchHit
from .base import _client, _now_ms, _receipt

NAME = "decodo"
KIND = "serp"
API_URL = "https://data.decodo.com/v1/search"


def map_response(data: dict) -> list[SearchHit]:
    """Map a Decodo /search response to hits. Pure function (tested)."""
    hits = []
    for r in (data or {}).get("organic", []):
        if not isinstance(r, dict):
            continue
        url = r.get("link") or r.get("url") or ""
        title = r.get("title") or url
        if not url:
            continue
        snippet = r.get("description") or r.get("snippet") or ""
        hits.append(
            SearchHit(
                title=str(title),
                url=str(url),
                snippet=str(snippet)[:500],
                provider=NAME,
                kind=KIND,
                published=None,
                score=r.get("rank"),
            )
        )
    # Top stories are news hits Google surfaces separately; keep them after
    # organic so rank order stays honest.
    for r in (data or {}).get("top_stories", []):
        if not isinstance(r, dict):
            continue
        url = r.get("link") or r.get("url") or ""
        title = r.get("title") or url
        if not url:
            continue
        snippet = r.get("description") or r.get("snippet") or ""
        hits.append(
            SearchHit(
                title=str(title),
                url=str(url),
                snippet=str(snippet)[:500],
                provider=NAME,
                kind=KIND,
            )
        )
    return hits


class DecodoProvider:
    name = NAME
    kind = KIND

    def __init__(self, api_key: str = "", timeout_s: float = 20.0):
        self._api_key = (api_key or "").strip()
        self._timeout_s = timeout_s

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def search(
        self, query: str, limit: int = 10, time_filter: str = "any"
    ) -> tuple[list[SearchHit], object]:
        started = _now_ms()
        if not self._api_key:
            return [], _receipt(
                NAME,
                KIND,
                ok=False,
                hits=[],
                started_ms=started,
                error="Decodo not configured (DECODO_API_KEY unset). Keyless providers still ran.",
                configured=False,
                fault_kind="unconfigured",
                user_message="No Decodo key yet.",
                what_to_do=(
                    "Get one at dashboard.decodo.com (free plan, no card) "
                    "and set DECODO_API_KEY. The rest keeps working."
                ),
            )
        q = (query or "").strip()
        if not q:
            return [], _receipt(
                NAME, KIND, ok=False, hits=[], started_ms=started, error="empty query"
            )
        payload = {"query": q}
        try:
            async with _client(self._timeout_s) as client:
                resp = await client.post(
                    API_URL,
                    json=payload,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            if status:
                short = f"HTTP {status} from decodo"
            else:
                short = f"decodo failed ({type(e).__name__})"
            return [], _receipt(
                NAME,
                KIND,
                ok=False,
                hits=[],
                started_ms=started,
                error=short,
                fault_kind="down",
                user_message="Decodo request failed.",
                what_to_do="Check the key and try again; other providers already ran.",
            )
        if isinstance(data, dict) and data.get("status") == "faulted":
            return [], _receipt(
                NAME,
                KIND,
                ok=False,
                hits=[],
                started_ms=started,
                error="decodo status=faulted (Google returned no usable results)",
                fault_kind="down",
                user_message="Decodo answered faulted (upstream Google gave nothing usable).",
                what_to_do="Nothing to do; results from the other providers are shown.",
            )
        hits = map_response(data if isinstance(data, dict) else {})[: max(limit, 1)]
        return hits, _receipt(
            NAME,
            KIND,
            ok=True,
            hits=hits,
            started_ms=started,
            time_filter_applied=False,
        )
