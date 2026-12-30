"""Empty-query hint: validation fails, echoes last query, never auto-runs."""

from super_search_mcp import server as _srv


async def test_empty_query_no_hint_first(monkeypatch, tmp_path) -> None:
    _srv._LAST_SEARCH.clear()
    monkeypatch.setattr(_srv, "_db_path", lambda: tmp_path / "t.sqlite3")
    out = await _srv.searchops(operation="super_search", query="   ")
    assert out["success"] is False and out["error_type"] == "validation"
    assert "nothing was searched" in out["error"]
    assert "hint_last_query" not in out


async def test_empty_query_echoes_last(monkeypatch, tmp_path) -> None:
    _srv._LAST_SEARCH.clear()
    monkeypatch.setattr(_srv, "_db_path", lambda: tmp_path / "t.sqlite3")

    async def _fake_fanout(*a, **k):
        from super_search_mcp.models import FanoutResult

        return FanoutResult(query="hello", hits=[], receipts=[], coverage="x.")

    monkeypatch.setattr(_srv._fanout, "fanout", _fake_fanout)
    ok = await _srv.searchops(operation="super_search", query="hello")
    assert ok["success"] is True

    out = await _srv.searchops(operation="super_search", query="")
    assert out["success"] is False
    assert out["hint_last_query"]["query"] == "hello"
    assert "NOT re-run" in out["suggestions"][-1]
