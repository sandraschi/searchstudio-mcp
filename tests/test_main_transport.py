"""__main__ follows the fleet MCP_TRANSPORT / MCP_PORT contract (BUG-110 pack launch check)."""

from __future__ import annotations

import sys
import types

import pytest

from super_search_mcp import __main__ as entry


@pytest.fixture
def fake_runners(monkeypatch):
    calls: dict[str, object] = {}
    fake_uvicorn = types.SimpleNamespace(run=lambda app, **kw: calls.update(http_port=kw["port"]))
    monkeypatch.setitem(sys.modules, "uvicorn", fake_uvicorn)
    monkeypatch.setattr("super_search_mcp.backend.build_app", lambda: object())
    monkeypatch.setattr("super_search_mcp.server.mcp.run", lambda *a, **k: calls.update(stdio=True))
    return calls


def test_default_is_stdio(monkeypatch, fake_runners):
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    assert entry.main([]) == 0
    assert fake_runners == {"stdio": True}


def test_mcp_transport_http_uses_mcp_port(monkeypatch, fake_runners):
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    monkeypatch.setenv("MCP_PORT", "39812")
    assert entry.main([]) == 0
    assert fake_runners == {"http_port": 39812}


def test_explicit_stdio_beats_env(monkeypatch, fake_runners):
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    assert entry.main(["--stdio"]) == 0
    assert fake_runners == {"stdio": True}
