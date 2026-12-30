"""Week 4 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "knowledge_and_tickets.json"
app = FastAPI(title="Week 4 Assignment - Mini ReAct Agent", version="0.1.0")


class AgentChatRequest(BaseModel):
    session_id: str = Field(default="session-1")
    message: str
    max_steps: int = Field(default=4, ge=1, le=8)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-04-assignment-starter"}


@app.post("/agent/chat")
def agent_chat(req: AgentChatRequest) -> dict[str, Any]:
    # TODO 1: Implement ReAct loop (check_ticket_status + search_sop) with trace list
    # TODO 2: Maintain short-term memory per session_id and enforce req.max_steps
    # TODO 3: Refuse non-IT out-of-scope queries with refused=True
    raise HTTPException(status_code=501, detail="TODO 1-3 not implemented yet.")
