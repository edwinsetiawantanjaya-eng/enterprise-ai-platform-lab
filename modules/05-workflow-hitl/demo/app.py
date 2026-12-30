"""Week 5 Live Demo: Declarative YAML Workflow Engine with SQLite Persistence & HITL Approval Gate."""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

WORKFLOW_FILE = Path(__file__).resolve().parents[1] / "data" / "workflows" / "incident_escalation.yaml"
DB_PATH = Path(__file__).resolve().parent / "workflow_demo.db"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini YAML Workflow & HITL Engine (Week 5 Demo)", version="1.0.0")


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
            CREATE TABLE IF NOT EXISTS workflow_runs (
                run_id TEXT PRIMARY KEY,
                workflow_name TEXT NOT NULL,
                incident_title TEXT NOT NULL,
                status TEXT NOT NULL,
                current_step TEXT NOT NULL,
                steps_json TEXT NOT NULL,
                approver TEXT,
                decision_note TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )


def load_workflow() -> dict[str, Any]:
    return yaml.safe_load(WORKFLOW_FILE.read_text(encoding="utf-8"))


class StartRunRequest(BaseModel):
    incident_title: str = Field(..., min_length=4)


class DecisionRequest(BaseModel):
    approver: str = Field(default="IT Manager")
    note: str = Field(default="")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-05-workflow-hitl"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.get("/workflows/spec")
def get_spec() -> dict[str, Any]:
    return load_workflow()


@app.post("/runs/start")
def start_run(req: StartRunRequest) -> dict[str, Any]:
    init_db()
    wf = load_workflow()
    run_id = f"RUN-{uuid.uuid4().hex[:8].upper()}"
    title_low = req.incident_title.lower()
    severity = "P1" if any(k in title_low for k in ("ransomware", "outage", "down", "breach")) else "P2"

    step_results: list[dict[str, Any]] = []
    status = "running"
    current_step = ""

    for step in wf["steps"]:
        sid, stype = step["id"], step["type"]
        if stype == "script":
            step_results.append({"id": sid, "type": stype, "status": "completed", "output": f"Classified severity = {severity}"})
        elif stype == "agent":
            brief = f"[{severity} Escalation Brief] Incident '{req.incident_title}'. Immediate response team standby recommended."
            step_results.append({"id": sid, "type": stype, "status": "completed", "output": brief})
        elif stype == "gate":
            status = "waiting_approval"
            current_step = sid
            step_results.append({"id": sid, "type": stype, "status": "waiting_approval", "output": "Paused at HITL gate awaiting manager decision."})
            break

    with get_db() as conn:
        conn.execute(
            "INSERT INTO workflow_runs (run_id, workflow_name, incident_title, status, current_step, steps_json) VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, wf["name"], req.incident_title, status, current_step, json.dumps(step_results)),
        )

    return {"run_id": run_id, "workflow": wf["name"], "status": status, "current_step": current_step, "steps": step_results}


@app.post("/runs/{run_id}/approve")
def approve_run(run_id: str, req: DecisionRequest) -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM workflow_runs WHERE run_id = ?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Workflow run not found.")
        if row["status"] != "waiting_approval":
            raise HTTPException(status_code=409, detail=f"Run is in state '{row['status']}', not waiting_approval.")

        steps = json.loads(row["steps_json"])
        for s in steps:
            if s["type"] == "gate":
                s["status"] = "approved"
                s["output"] = f"Approved by {req.approver}. Note: {req.note or 'Proceed'}"

        # Resume post-gate steps from YAML
        wf = load_workflow()
        past_gate = False
        for step in wf["steps"]:
            if step["type"] == "gate":
                past_gate = True
                continue
            if past_gate:
                steps.append({
                    "id": step["id"],
                    "type": step["type"],
                    "status": "completed",
                    "output": f"Escalation alert dispatched for '{row['incident_title']}' (authorized by {req.approver}).",
                })

        conn.execute(
            "UPDATE workflow_runs SET status = 'completed', current_step = 'done', steps_json = ?, approver = ?, decision_note = ? WHERE run_id = ?",
            (json.dumps(steps), req.approver, req.note, run_id),
        )
    return {"run_id": run_id, "status": "completed", "approver": req.approver, "steps": steps}


@app.post("/runs/{run_id}/reject")
def reject_run(run_id: str, req: DecisionRequest) -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM workflow_runs WHERE run_id = ?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Workflow run not found.")
        if row["status"] != "waiting_approval":
            raise HTTPException(status_code=409, detail=f"Run is in state '{row['status']}', not waiting_approval.")

        steps = json.loads(row["steps_json"])
        for s in steps:
            if s["type"] == "gate":
                s["status"] = "rejected"
                s["output"] = f"Rejected by {req.approver}. Reason: {req.note or 'Not escalated'}"

        conn.execute(
            "UPDATE workflow_runs SET status = 'rejected', current_step = 'halted', steps_json = ?, approver = ?, decision_note = ? WHERE run_id = ?",
            (json.dumps(steps), req.approver, req.note, run_id),
        )
    return {"run_id": run_id, "status": "rejected", "approver": req.approver, "steps": steps}


@app.get("/runs")
def list_runs() -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM workflow_runs ORDER BY created_at DESC LIMIT 20").fetchall()
    return {
        "runs": [
            {**dict(r), "steps": json.loads(r["steps_json"])}
            for r in rows
        ]
    }


@app.post("/admin/reset")
def reset_runs() -> dict[str, str]:
    init_db()
    with get_db() as conn:
        conn.execute("DELETE FROM workflow_runs")
    return {"status": "reset_ok"}
