"""Week 6 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

LOGS_FILE = Path(__file__).resolve().parents[2] / "data" / "incident_logs.jsonl"
DB_PATH = Path(__file__).resolve().parent / "starter_cronjob.db"

app = FastAPI(title="Week 6 Assignment - AI Cronjob", version="0.1.0")


class TriggerJobRequest(BaseModel):
    run_date: str = Field(default="2026-12-30")
    simulate_first_attempt_fail: bool = False
    simulate_total_outage: bool = False
    force: bool = False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-06-assignment-starter"}


@app.post("/jobs/run-daily-digest")
async def run_daily_digest(req: TriggerJobRequest) -> dict[str, Any]:
    # TODO 1: Skip with status='skipped_idempotent' if already completed (unless req.force)
    # TODO 2: Retry up to 3 attempts on upstream failure
    # TODO 3: Persist completed report_md or failed error in SQLite
    raise HTTPException(status_code=501, detail="TODO 1-3 not implemented yet.")
