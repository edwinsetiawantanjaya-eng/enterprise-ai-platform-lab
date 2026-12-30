"""Week 3 Live Demo: Mini MCP Tool Server with Schema Discovery, Validated Execution, and JSONL Audit Log."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TICKETS_FILE = DATA_DIR / "tickets.json"
SKILL_FILE = DATA_DIR / "SKILL.md"
AUDIT_LOG = Path(__file__).resolve().parent / "audit.jsonl"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini MCP Tool Server (Week 3 Demo)", version="1.0.0")

# In-memory draft store initialized from tickets.json
_tickets: list[dict[str, Any]] = []


def load_tickets() -> list[dict[str, Any]]:
    if not _tickets:
        _tickets.extend(json.loads(TICKETS_FILE.read_text(encoding="utf-8")))
    return _tickets


TOOL_CATALOG = [
    {
        "name": "search_sop",
        "access": "read_only",
        "description": "Search IT Helpdesk SOPs by keyword.",
        "input_schema": {
            "type": "object",
            "required": ["query"],
            "properties": {"query": {"type": "string", "minLength": 2}},
        },
    },
    {
        "name": "check_ticket_status",
        "access": "read_only",
        "description": "Look up live status and owner for a ticket ID (e.g. TKT-101).",
        "input_schema": {
            "type": "object",
            "required": ["ticket_id"],
            "properties": {"ticket_id": {"type": "string", "pattern": "^TKT-[0-9]+$"}},
        },
    },
    {
        "name": "create_draft_ticket",
        "access": "write_draft",
        "description": "Create a draft IT ticket (requires human review before dispatch).",
        "input_schema": {
            "type": "object",
            "required": ["title", "priority"],
            "properties": {
                "title": {"type": "string", "minLength": 5},
                "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
            },
        },
    },
]

SOP_SNIPPETS = [
    {"doc_id": "SOP-VPN-01", "text": "VPN Error 809: check UDP 51820, clear DNS cache, re-authenticate MFA. P2 SLA is 4 hours."},
    {"doc_id": "SOP-IAM-02", "text": "Lost MFA phone: contact IT Helpdesk via video call with badge for 1-hour temporary bypass."},
    {"doc_id": "SOP-PROC-03", "text": "Engineering laptop tier is 32GB RAM, 1TB NVMe SSD with Department Head sign-off."},
]


def write_audit(caller: str, tool: str, arguments: dict[str, Any], status: str, latency_ms: int) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "caller": caller,
        "tool": tool,
        "arguments": arguments,
        "status": status,
        "latency_ms": latency_ms,
    }
    with AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


class ToolExecuteRequest(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    caller: str = Field(default="helpdesk-agent")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-03-mcp-tools"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.get("/mcp/tools")
def list_tools() -> dict[str, Any]:
    return {"protocol": "mini-mcp-v1", "tools": TOOL_CATALOG}


@app.get("/mcp/skill")
def get_skill() -> dict[str, str]:
    return {"skill_md": SKILL_FILE.read_text(encoding="utf-8")}


@app.post("/mcp/execute")
def execute_tool(req: ToolExecuteRequest) -> dict[str, Any]:
    start = time.perf_counter()
    args = req.arguments

    if req.tool == "search_sop":
        q = str(args.get("query", "")).strip()
        if len(q) < 2:
            write_audit(req.caller, req.tool, args, "validation_error", 0)
            raise HTTPException(status_code=400, detail="Argument 'query' (min 2 chars) is required.")
        hits = [s for s in SOP_SNIPPETS if any(w in s["text"].lower() for w in q.lower().split())]
        latency = max(1, int((time.perf_counter() - start) * 1000))
        write_audit(req.caller, req.tool, args, "ok", latency)
        return {"tool": req.tool, "status": "ok", "result": {"matches": hits}}

    if req.tool == "check_ticket_status":
        tid = str(args.get("ticket_id", "")).strip().upper()
        if not tid.startswith("TKT-"):
            write_audit(req.caller, req.tool, args, "validation_error", 0)
            raise HTTPException(status_code=400, detail="Argument 'ticket_id' must start with 'TKT-'.")
        ticket = next((t for t in load_tickets() if t["ticket_id"] == tid), None)
        latency = max(1, int((time.perf_counter() - start) * 1000))
        write_audit(req.caller, req.tool, args, "ok" if ticket else "not_found", latency)
        if not ticket:
            return {"tool": req.tool, "status": "not_found", "result": None}
        return {"tool": req.tool, "status": "ok", "result": ticket}

    if req.tool == "create_draft_ticket":
        title = str(args.get("title", "")).strip()
        priority = str(args.get("priority", "")).strip().upper()
        if len(title) < 5 or priority not in {"P1", "P2", "P3"}:
            write_audit(req.caller, req.tool, args, "validation_error", 0)
            raise HTTPException(status_code=400, detail="Valid 'title' (min 5 chars) and 'priority' (P1/P2/P3) required.")
        tickets = load_tickets()
        new_id = f"TKT-{101 + len(tickets)}"
        draft = {
            "ticket_id": new_id,
            "title": title,
            "status": "Draft (Pending Review)",
            "priority": priority,
            "assigned_team": "IT Helpdesk Triage",
            "requester": req.caller,
        }
        tickets.append(draft)
        latency = max(1, int((time.perf_counter() - start) * 1000))
        write_audit(req.caller, req.tool, args, "ok", latency)
        return {"tool": req.tool, "status": "ok", "result": draft}

    write_audit(req.caller, req.tool, args, "unknown_tool", 0)
    raise HTTPException(status_code=404, detail=f"Unknown MCP tool '{req.tool}'.")


@app.get("/admin/audit")
def get_audit(limit: int = 20) -> dict[str, Any]:
    if not AUDIT_LOG.exists():
        return {"events": []}
    lines = AUDIT_LOG.read_text(encoding="utf-8").strip().splitlines()
    events = [json.loads(ln) for ln in reversed(lines[-limit:]) if ln.strip()]
    return {"events": events}


@app.post("/admin/reset")
def reset_demo() -> dict[str, str]:
    _tickets.clear()
    if AUDIT_LOG.exists():
        AUDIT_LOG.unlink()
    return {"status": "reset_ok"}
