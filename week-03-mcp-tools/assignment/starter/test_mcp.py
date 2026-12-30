"""Acceptance tests for Week 03 MCP Tool Server assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client(tmp_path: Path) -> TestClient:
    spec = importlib.util.spec_from_file_location("target_mcp_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_mcp_app"] = mod
    spec.loader.exec_module(mod)
    mod.AUDIT_LOG = tmp_path / "audit.jsonl"
    return TestClient(mod.app)


def test_lists_tools_and_executes_ticket_lookup(tmp_path: Path):
    client = _get_client(tmp_path)
    tools = client.get("/mcp/tools")
    assert tools.status_code == 200
    names = [t["name"] for t in tools.json()["tools"]]
    assert "check_ticket_status" in names and "create_draft_ticket" in names

    r = client.post("/mcp/execute", json={"tool": "check_ticket_status", "arguments": {"ticket_id": "TKT-101"}})
    assert r.status_code == 200
    assert r.json()["result"]["ticket_id"] == "TKT-101"

    audit = client.get("/admin/audit").json()["events"]
    assert len(audit) >= 1 and audit[0]["tool"] == "check_ticket_status"


def test_rejects_invalid_ticket_id(tmp_path: Path):
    client = _get_client(tmp_path)
    r = client.post("/mcp/execute", json={"tool": "check_ticket_status", "arguments": {"ticket_id": "INVALID"}})
    assert r.status_code == 400
