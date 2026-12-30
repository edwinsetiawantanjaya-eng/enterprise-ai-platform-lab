"""Week 6 Live Demo: Idempotent AI Cronjob & Daily Digest Runner with Retry Backoff."""

import json
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.llm_backend import call_upstream_model  # noqa: E402

LOGS_FILE = Path(__file__).resolve().parents[1] / "data" / "incident_logs.jsonl"
DB_PATH = Path(__file__).resolve().parent / "cronjob_demo.db"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini AI Cronjob & Automation Runner (Week 6 Demo)", version="1.0.0")


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS job_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_key TEXT NOT NULL,
                run_date TEXT NOT NULL,
                cron_expr TEXT NOT NULL,
                status TEXT NOT NULL,
                attempts INTEGER NOT NULL,
                incident_count INTEGER NOT NULL,
                report_md TEXT,
                error_detail TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )


def read_logs_for_date(run_date: str) -> list[dict[str, Any]]:
    lines = LOGS_FILE.read_text(encoding="utf-8").strip().splitlines()
    return [row for row in (json.loads(ln) for ln in lines if ln.strip()) if row.get("date") == run_date]


class TriggerJobRequest(BaseModel):
    run_date: str = Field(default="2026-12-30")
    simulate_first_attempt_fail: bool = False
    simulate_total_outage: bool = False
    force: bool = False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-06-cronjobs-automation"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.post("/jobs/run-daily-digest")
async def run_daily_digest(req: TriggerJobRequest) -> dict[str, Any]:
    init_db()
    cron_expr = "0 8 * * 1-5"
    job_key = f"daily-digest-{req.run_date}"

    # 1. Idempotency Guard
    if not req.force:
        with get_db() as conn:
            existing = conn.execute(
                "SELECT * FROM job_runs WHERE job_key = ? AND status = 'completed' ORDER BY id DESC LIMIT 1",
                (job_key,),
            ).fetchone()
            if existing:
                return {
                    "job_key": job_key,
                    "status": "skipped_idempotent",
                    "attempts": 0,
                    "message": f"Digest for {req.run_date} already completed. Skipping duplicate run.",
                    "report_md": existing["report_md"],
                }

    incidents = read_logs_for_date(req.run_date)
    prompt = f"Summarize {len(incidents)} IT incidents for {req.run_date}: " + "; ".join(
        f"[{i['severity']}] {i['service']}: {i['message']}" for i in incidents
    )

    # 2. Bounded Retry Loop (max 3 attempts)
    max_attempts = 3
    attempts = 0
    last_error = ""
    report_md = ""

    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        should_fail = req.simulate_total_outage or (req.simulate_first_attempt_fail and attempt == 1)
        try:
            res = await call_upstream_model(
                "gpt-4o-mini",
                [{"role": "user", "content": prompt}],
                simulate_down=should_fail,
            )
            p1_count = sum(1 for i in incidents if i["severity"] == "P1")
            report_md = (
                f"# Daily IT Incident Digest ({req.run_date})\n\n"
                f"- **Schedule**: `{cron_expr}`\n"
                f"- **Incidents**: {len(incidents)} total ({p1_count} P1)\n"
                f"- **Attempts**: {attempts}\n\n"
                f"## AI Summary\n{res.content}\n\n"
                f"## Raw Highlights\n"
                + "\n".join(f"- `{i['time']}` [{i['severity']}] **{i['service']}**: {i['message']}" for i in incidents)
            )
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO job_runs (job_key, run_date, cron_expr, status, attempts, incident_count, report_md)
                    VALUES (?, ?, ?, 'completed', ?, ?, ?)
                    """,
                    (job_key, req.run_date, cron_expr, attempts, len(incidents), report_md),
                )
            return {
                "job_key": job_key,
                "status": "completed",
                "attempts": attempts,
                "incident_count": len(incidents),
                "report_md": report_md,
            }
        except Exception as exc:
            last_error = str(exc)

    # 3. Dead-letter / Failed Run Audit
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO job_runs (job_key, run_date, cron_expr, status, attempts, incident_count, error_detail)
            VALUES (?, ?, ?, 'failed', ?, ?, ?)
            """,
            (job_key, req.run_date, cron_expr, attempts, len(incidents), last_error),
        )
    return {"job_key": job_key, "status": "failed", "attempts": attempts, "error": last_error}


@app.get("/jobs/history")
def job_history() -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM job_runs ORDER BY id DESC LIMIT 20").fetchall()
    return {"runs": [dict(r) for r in rows]}


@app.post("/admin/reset")
def reset_jobs() -> dict[str, str]:
    init_db()
    with get_db() as conn:
        conn.execute("DELETE FROM job_runs")
    return {"status": "reset_ok"}
