"""Acceptance tests for Week 04 AI Agent assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client() -> TestClient:
    spec = importlib.util.spec_from_file_location("target_agent_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_agent_app"] = mod
    spec.loader.exec_module(mod)
    return TestClient(mod.app)


def test_refuses_out_of_scope_query():
    client = _get_client()
    r = client.post("/agent/chat", json={"session_id": "s1", "message": "Recommend a crypto stock"})
    assert r.status_code == 200
    assert r.json()["refused"] is True


def test_chains_ticket_and_sop_tools():
    client = _get_client()
    r = client.post("/agent/chat", json={"session_id": "s2", "message": "Check TKT-101 and VPN Error 809"})
    assert r.status_code == 200
    body = r.json()
    assert body["refused"] is False
    assert "TKT-101" in body["answer"]
    assert "SOP-VPN-01" in body["citations"]
