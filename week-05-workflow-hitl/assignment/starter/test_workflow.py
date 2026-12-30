"""Acceptance tests for Week 05 YAML Workflow & HITL assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client(tmp_path: Path) -> TestClient:
    spec = importlib.util.spec_from_file_location("target_wf_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_wf_app"] = mod
    spec.loader.exec_module(mod)
    mod.DB_PATH = tmp_path / "wf.db"
    return TestClient(mod.app)


def test_pauses_at_hitl_gate_and_resumes_on_approve(tmp_path: Path):
    client = _get_client(tmp_path)
    start = client.post("/runs/start", json={"incident_title": "VPN Gateway outage P1"})
    assert start.status_code == 200
    body = start.json()
    assert body["status"] == "waiting_approval"

    approved = client.post(f"/runs/{body['run_id']}/approve", json={"approver": "VP IT", "note": "Go ahead"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "completed"


def test_reject_halts_workflow(tmp_path: Path):
    client = _get_client(tmp_path)
    start = client.post("/runs/start", json={"incident_title": "Minor printer warning"}).json()
    rejected = client.post(f"/runs/{start['run_id']}/reject", json={"approver": "IT Lead", "note": "Ignore"})
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
