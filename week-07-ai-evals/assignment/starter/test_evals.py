"""Acceptance tests for Week 07 AI Evals assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client() -> TestClient:
    spec = importlib.util.spec_from_file_location("target_eval_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_eval_app"] = mod
    spec.loader.exec_module(mod)
    return TestClient(mod.app)


def test_eval_runner_passes_release_gate():
    client = _get_client()
    r = client.post("/evals/run", json={"mode": "hybrid_rrf", "top_k": 3, "min_hit_rate": 0.80})
    assert r.status_code == 200
    body = r.json()
    assert body["metrics"]["hit_at_k"] >= 0.80
    assert body["metrics"]["mrr"] > 0.50
    assert body["metrics"]["groundedness"] >= 0.80
    assert body["gate_passed"] is True
