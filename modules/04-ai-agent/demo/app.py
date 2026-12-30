"""Week 4 Live Demo: Mini Helpdesk ReAct AI Agent (Think -> Act -> Observe -> Answer + Memory + Guardrails)."""

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "knowledge_and_tickets.json"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini ReAct AI Agent (Week 4 Demo)", version="1.0.0")

# Short-term conversation memory per session_id
_sessions: dict[str, list[dict[str, str]]] = defaultdict(list)

OFF_SCOPE_TERMS = {"stock", "crypto", "recipe", "football", "movie", "weather", "horoscope"}


def load_kb() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def tool_check_ticket(kb: dict[str, Any], ticket_id: str) -> str:
    t = kb["tickets"].get(ticket_id.upper())
    if not t:
        return f"Ticket {ticket_id} was not found."
    return f"{ticket_id}: status={t['status']}, priority={t['priority']}, owner={t['owner']} ({t['summary']})."


def tool_search_sop(kb: dict[str, Any], query: str) -> tuple[str, list[str]]:
    q_low = query.lower()
    hits = [s for s in kb["sops"] if any(k in q_low for k in s["keywords"])]
    if not hits:
        return "No matching IT SOP found.", []
    text = " ".join(f"[{h['doc_id']}] {h['content']}" for h in hits)
    return text, [h["doc_id"] for h in hits]


class AgentChatRequest(BaseModel):
    session_id: str = Field(default="demo-session")
    message: str
    max_steps: int = Field(default=4, ge=1, le=8)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-04-ai-agent"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.post("/agent/chat")
def agent_chat(req: AgentChatRequest) -> dict[str, Any]:
    kb = load_kb()
    history = _sessions[req.session_id]
    msg = req.message.strip()
    msg_low = msg.lower()
    trace: list[dict[str, Any]] = []
    citations: list[str] = []

    # Guardrail 1: Out-of-scope refusal
    if any(term in msg_low for term in OFF_SCOPE_TERMS):
        trace.append({"step": 1, "type": "guardrail", "detail": "Detected non-IT out-of-scope request. Refusing without tool calls."})
        answer = "I am the Internal IT Helpdesk Agent and can only assist with IT SOPs, VPN/IAM issues, hardware requests, and ticket status."
        history.append({"role": "user", "content": msg})
        history.append({"role": "assistant", "content": answer})
        return {"session_id": req.session_id, "refused": True, "steps_used": 1, "answer": answer, "citations": [], "trace": trace}

    # Resolve follow-up ticket reference from short-term memory if needed
    ticket_ids = re.findall(r"TKT-\d+", msg.upper())
    if not ticket_ids and ("that ticket" in msg_low or "its status" in msg_low or "my ticket" in msg_low):
        for prev in reversed(history):
            found = re.findall(r"TKT-\d+", prev["content"].upper())
            if found:
                ticket_ids = [found[0]]
                trace.append({"step": len(trace) + 1, "type": "memory", "detail": f"Resolved ticket reference '{ticket_ids[0]}' from session memory."})
                break

    observations: list[str] = []
    steps = len(trace)

    # ReAct Loop (bounded by max_steps)
    for tid in ticket_ids:
        if steps >= req.max_steps:
            trace.append({"step": steps + 1, "type": "guardrail", "detail": f"Reached max_steps={req.max_steps}. Stopping loop."})
            break
        steps += 1
        trace.append({"step": steps, "type": "thought", "detail": f"User asked about {tid}. Need to call check_ticket_status."})
        obs = tool_check_ticket(kb, tid)
        trace.append({"step": steps, "type": "action", "tool": "check_ticket_status", "args": {"ticket_id": tid}, "observation": obs})
        observations.append(obs)

    needs_sop = any(any(k in msg_low for k in s["keywords"]) for s in kb["sops"])
    if needs_sop and steps < req.max_steps:
        steps += 1
        trace.append({"step": steps, "type": "thought", "detail": "Query matches IT SOP topic. Calling search_sop for grounded policy."})
        obs, cites = tool_search_sop(kb, msg)
        citations.extend(cites)
        trace.append({"step": steps, "type": "action", "tool": "search_sop", "args": {"query": msg}, "observation": obs})
        observations.append(obs)

    if not observations:
        steps += 1
        trace.append({"step": steps, "type": "thought", "detail": "No specific ticket or SOP keyword matched. Asking user to clarify."})
        answer = "Please include a ticket ID (e.g. TKT-101) or IT topic (VPN, password/MFA, laptop procurement) so I can look it up."
    else:
        answer = "Here is what I found:\n- " + "\n- ".join(observations)
        trace.append({"step": steps + 1, "type": "final_answer", "detail": "Synthesized grounded response from tool observations."})

    history.append({"role": "user", "content": msg})
    history.append({"role": "assistant", "content": answer})
    _sessions[req.session_id] = history[-10:]

    return {
        "session_id": req.session_id,
        "refused": False,
        "steps_used": steps,
        "answer": answer,
        "citations": citations,
        "memory_turns": len(_sessions[req.session_id]) // 2,
        "trace": trace,
    }


@app.post("/admin/reset")
def reset_sessions() -> dict[str, str]:
    _sessions.clear()
    return {"status": "reset_ok"}
