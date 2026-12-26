"""The request log counts page requests, never itself, /mcp or query strings."""

from __future__ import annotations

from starlette.testclient import TestClient

from super_search_mcp import __version__
from super_search_mcp.backend import build_app


def test_request_log_counts_page_requests():
    client = TestClient(build_app())
    before = client.get("/api/request-log").json()["count"]
    assert client.get("/api/capabilities?q=secret").status_code == 200
    after = client.get("/api/request-log").json()
    assert after["count"] == before + 1
    assert after["requests"][-1]["path"] == "/api/capabilities"
    assert "secret" not in str(after)


def test_health_reports_the_package_version():
    assert TestClient(build_app()).get("/api/health").json()["version"] == __version__
