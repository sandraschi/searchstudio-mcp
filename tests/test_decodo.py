"""Decodo provider tests: pure mapper offline, stub, auth header, faulted status."""

import json

import httpx

from super_search_mcp.providers.decodo import DecodoProvider, map_response


def test_decodo_maps_organic() -> None:
    data = {
        "status": "done",
        "organic": [
            {"title": "T", "link": "https://t.test", "description": "D", "rank": 1},
            {"title": "x"},
        ],
        "top_stories": [
            {"title": "News", "link": "https://n.test", "description": "N"},
        ],
    }
    out = map_response(data)
    assert len(out) == 2
    assert out[0].url == "https://t.test" and out[0].provider == "decodo"
    assert out[0].snippet == "D" and out[0].score == 1
    assert out[1].url == "https://n.test"


def test_decodo_stub_without_key() -> None:
    assert DecodoProvider(api_key="").configured is False


async def test_decodo_stub_async() -> None:
    p = DecodoProvider(api_key="")
    hits, receipt = await p.search("anything")
    assert hits == [] and receipt.ok is False and receipt.configured is False


def _client_with(handler, calls: list):
    def make(timeout_s: float = 20.0, user_agent: str = "x"):
        def wrapped(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            return handler(request)

        return httpx.AsyncClient(transport=httpx.MockTransport(wrapped))

    return make


def _json_response(payload: dict) -> httpx.Response:
    return httpx.Response(
        200, content=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )


async def test_decodo_sends_bearer_and_runs_unfiltered(monkeypatch) -> None:
    from super_search_mcp.providers import decodo as _dec

    calls: list = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        assert body == {"query": "news"}
        assert request.headers["authorization"] == "Bearer d-test"
        return _json_response({"status": "done", "organic": []})

    monkeypatch.setattr(_dec, "_client", _client_with(handler, calls))
    p = DecodoProvider(api_key="d-test")
    _, receipt = await p.search("news", time_filter="week")
    assert receipt.ok is True and receipt.time_filter_applied is False
    assert len(calls) == 1


async def test_decodo_faulted_is_down(monkeypatch) -> None:
    from super_search_mcp.providers import decodo as _dec

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({"status": "faulted", "organic": []})

    monkeypatch.setattr(_dec, "_client", _client_with(handler, []))
    p = DecodoProvider(api_key="d-test")
    hits, receipt = await p.search("news")
    assert hits == [] and receipt.ok is False and receipt.fault_kind == "down"
