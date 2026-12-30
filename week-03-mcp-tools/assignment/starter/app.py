"""Week 3 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
TICKETS_FILE = DATA_DIR / "tickets.json"
AUDIT_LOG = Path(__file__).resolve().parent / "starter_audit.jsonl"

app = FastAPI(title="Week 3 Assignment - Mini MCP Server", version="0.1.0")


class ToolExecuteRequest(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    caller: str = Field(default="helpdesk-agent")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-03-assignment-starter"}


@app.get("/mcp/tools")
def list_tools() -> dict[str, Any]:
    # TODO 1: Return tool schemas for check_ticket_status and create_draft_ticket
    raise HTTPException(status_code=501, detail="TODO 1 not implemented yet.")


@app.post("/mcp/execute")
def execute_tool(req: ToolExecuteRequest) -> dict[str, Any]:
    # TODO 2: Validate args (400 on bad input), execute tool, and
    # TODO 3: Append JSONL audit event to AUDIT_LOG
    raise HTTPException(status_code=501, detail="TODO 2-3 not implemented yet.")


@app.get("/admin/audit")
def get_audit() -> dict[str, Any]:
    raise HTTPException(status_code=501, detail="TODO 3 not implemented yet.")
