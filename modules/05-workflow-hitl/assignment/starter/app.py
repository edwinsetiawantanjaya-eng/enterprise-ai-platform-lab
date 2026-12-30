"""Week 5 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

WORKFLOW_FILE = Path(__file__).resolve().parents[2] / "data" / "workflows" / "incident_escalation.yaml"
DB_PATH = Path(__file__).resolve().parent / "starter_workflow.db"

app = FastAPI(title="Week 5 Assignment - Workflow Engine", version="0.1.0")


class StartRunRequest(BaseModel):
    incident_title: str = Field(..., min_length=4)


class DecisionRequest(BaseModel):
    approver: str = Field(default="IT Manager")
    note: str = Field(default="")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-05-assignment-starter"}


@app.post("/runs/start")
def start_run(req: StartRunRequest) -> dict[str, Any]:
    # TODO 1 & 2: Load YAML, execute pre-gate steps, persist status='waiting_approval' in SQLite
    raise HTTPException(status_code=501, detail="TODO 1-2 not implemented yet.")


@app.post("/runs/{run_id}/approve")
def approve_run(run_id: str, req: DecisionRequest) -> dict[str, Any]:
    # TODO 3: Resume post-gate steps and update status='completed'
    raise HTTPException(status_code=501, detail="TODO 3 not implemented yet.")


@app.post("/runs/{run_id}/reject")
def reject_run(run_id: str, req: DecisionRequest) -> dict[str, Any]:
    # TODO 3: Mark run status='rejected' without executing post-gate steps
    raise HTTPException(status_code=501, detail="TODO 3 not implemented yet.")
