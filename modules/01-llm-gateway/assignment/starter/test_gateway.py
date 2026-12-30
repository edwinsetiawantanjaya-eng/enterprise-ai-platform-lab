"""Acceptance tests for Week 01 LLM Gateway assignment."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _load_app(module_path: Path):
    spec = importlib.util.spec_from_file_location("target_gateway_app", module_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_gateway_app"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def client(tmp_path: Path):
    mod = _load_app(TARGET_APP_PATH)
    mod.DB_PATH = tmp_path / "test_gateway.db"
    mod.init_db()
    if hasattr(mod, "_request_windows"):
        mod._request_windows.clear()
    return TestClient(mod.app)


def test_rejects_missing_or_invalid_virtual_key(client: TestClient):
    resp_missing = client.post(
        "/v1/chat/completions",
        json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "Hello"}]},
    )
    assert resp_missing.status_code == 401

    resp_bad = client.post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer sk-ai-invalid"},
        json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "Hello"}]},
    )
    assert resp_bad.status_code == 401


def test_routes_primary_and_logs_usage(client: TestClient):
    resp = client.post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer sk-ai-helpdesk-001"},
        json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "Reset VPN"}]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["model"] == "gpt-4o-mini"
    assert body["gateway_meta"]["fallback_used"] is False
    assert body["usage"]["total_tokens"] > 0

    logs = client.get("/admin/logs").json()["logs"]
    assert len(logs) == 1
    assert logs[0]["api_key"] == "sk-ai-helpdesk-001"
    assert logs[0]["served_model"] == "gpt-4o-mini"


def test_auto_fallback_when_primary_down(client: TestClient):
    resp = client.post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer sk-ai-helpdesk-001"},
        json={
            "model": "helpdesk-default",
            "messages": [{"role": "user", "content": "VPN down"}],
            "simulate_primary_down": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["model"] == "llama3.2-local"
    assert body["gateway_meta"]["fallback_used"] is True


def test_enforces_token_budget(client: TestClient):
    # sk-ai-intern-002 has a low 75-token cap; 2-3 calls should trip 429
    statuses = []
    for _ in range(4):
        r = client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer sk-ai-intern-002"},
            json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "Please explain VPN setup"}]},
        )
        statuses.append(r.status_code)
    assert 200 in statuses
    assert 429 in statuses
