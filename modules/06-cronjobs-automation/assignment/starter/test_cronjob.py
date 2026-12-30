"""Acceptance tests for Week 06 AI Cronjob assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client(tmp_path: Path) -> TestClient:
    spec = importlib.util.spec_from_file_location("target_cron_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_cron_app"] = mod
    spec.loader.exec_module(mod)
    mod.DB_PATH = tmp_path / "cron.db"
    return TestClient(mod.app)


def test_idempotency_skips_duplicate_run(tmp_path: Path):
    client = _get_client(tmp_path)
    r1 = client.post("/jobs/run-daily-digest", json={"run_date": "2026-12-30"})
    assert r1.status_code == 200 and r1.json()["status"] == "completed"

    r2 = client.post("/jobs/run-daily-digest", json={"run_date": "2026-12-30"})
    assert r2.status_code == 200 and r2.json()["status"] == "skipped_idempotent"


def test_retries_transient_failure(tmp_path: Path):
    client = _get_client(tmp_path)
    r = client.post("/jobs/run-daily-digest", json={"run_date": "2026-12-31", "simulate_first_attempt_fail": True})
    assert r.status_code == 200
    assert r.json()["status"] == "completed"
    assert r.json()["attempts"] == 2
