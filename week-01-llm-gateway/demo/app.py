"""Week 1 Live Demo: Mini OpenAI-Compatible LLM Gateway (FastAPI + SQLite WAL + Single-File UI)."""

import json
import sqlite3
import sys
import time
from collections import defaultdict, deque
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.llm_backend import call_upstream_model  # noqa: E402

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "virtual_keys.json"
DB_PATH = Path(__file__).resolve().parent / "gateway_demo.db"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini LLM Gateway (Week 1 Demo)", version="1.0.0")

# In-memory sliding window timestamps (seconds) per virtual key
_request_windows: dict[str, deque[float]] = defaultdict(deque)


def load_config() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT DEFAULT (datetime('now')),
                api_key TEXT NOT NULL,
                owner TEXT NOT NULL,
                requested_model TEXT NOT NULL,
                served_model TEXT NOT NULL,
                fallback_used INTEGER NOT NULL DEFAULT 0,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                latency_ms INTEGER NOT NULL,
                status TEXT NOT NULL
            )
            """
        )


init_db()


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = Field(default="helpdesk-default")
    messages: list[ChatMessage]
    simulate_primary_down: bool = False


def get_used_tokens(api_key: str) -> int:
    with get_db() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(total_tokens), 0) AS used FROM usage_logs WHERE api_key = ? AND status = 'ok'",
            (api_key,),
        ).fetchone()
        return int(row["used"]) if row else 0


def check_rate_limit(api_key: str, rpm_limit: int) -> None:
    now = time.time()
    window = _request_windows[api_key]
    while window and (now - window[0]) > 60.0:
        window.popleft()
    if len(window) >= rpm_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded ({rpm_limit} requests/minute) for key '{api_key}'.",
        )
    window.append(now)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-01-mini-llm-gateway"}


@app.get("/", response_class=HTMLResponse)
def playground_ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.get("/v1/models")
def list_models() -> dict[str, Any]:
    cfg = load_config()
    return {
        "object": "list",
        "data": [
            {"id": alias, "object": "model", "primary": route["primary"], "fallback": route["fallback"]}
            for alias, route in cfg["aliases"].items()
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(
    req: ChatCompletionRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    x_simulate_primary_down: str | None = Header(default=None),
) -> dict[str, Any]:
    cfg = load_config()
    keys_by_id = {k["api_key"]: k for k in cfg["keys"]}

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization Bearer virtual key.")

    api_key = authorization.removeprefix("Bearer ").strip()
    key_cfg = keys_by_id.get(api_key)
    if not key_cfg:
        raise HTTPException(status_code=401, detail="Unknown virtual API key.")

    # 1. Rate Limit (RPM)
    check_rate_limit(api_key, int(key_cfg["rpm_limit"]))

    # 2. Token Budget Check
    used_tokens = get_used_tokens(api_key)
    token_budget = int(key_cfg["token_budget"])
    if used_tokens >= token_budget:
        raise HTTPException(
            status_code=429,
            detail=f"Token budget exceeded ({used_tokens}/{token_budget} tokens used) for '{key_cfg['owner']}'.",
        )

    # 3. Route Model Alias -> Primary / Fallback
    route = cfg["aliases"].get(req.model)
    if not route:
        raise HTTPException(status_code=400, detail=f"Unknown model alias '{req.model}'.")

    sim_down = req.simulate_primary_down or (str(x_simulate_primary_down).lower() == "true")
    messages_dict = [m.model_dump() for m in req.messages]

    fallback_used = False
    try:
        result = await call_upstream_model(route["primary"], messages_dict, simulate_down=sim_down)
    except Exception:
        fallback_used = True
        result = await call_upstream_model(route["fallback"], messages_dict, simulate_down=False)

    total_tokens = result.prompt_tokens + result.completion_tokens

    # 4. Persist Usage Audit Log in SQLite WAL
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO usage_logs (
                api_key, owner, requested_model, served_model, fallback_used,
                prompt_tokens, completion_tokens, total_tokens, latency_ms, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ok')
            """,
            (
                api_key,
                key_cfg["owner"],
                req.model,
                result.model,
                1 if fallback_used else 0,
                result.prompt_tokens,
                result.completion_tokens,
                total_tokens,
                result.latency_ms,
            ),
        )

    return {
        "id": f"chatcmpl-{int(time.time() * 1000)}",
        "object": "chat.completion",
        "model": result.model,
        "gateway_meta": {
            "requested_alias": req.model,
            "fallback_used": fallback_used,
            "latency_ms": result.latency_ms,
            "owner": key_cfg["owner"],
            "tokens_remaining": max(0, token_budget - (used_tokens + total_tokens)),
        },
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": result.content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": result.prompt_tokens,
            "completion_tokens": result.completion_tokens,
            "total_tokens": total_tokens,
        },
    }


@app.get("/admin/keys")
def admin_keys() -> dict[str, Any]:
    cfg = load_config()
    items = []
    for k in cfg["keys"]:
        used = get_used_tokens(k["api_key"])
        items.append(
            {
                **k,
                "used_tokens": used,
                "remaining_tokens": max(0, int(k["token_budget"]) - used),
            }
        )
    return {"keys": items, "aliases": cfg["aliases"]}


@app.get("/admin/logs")
def admin_logs(limit: int = 20) -> dict[str, Any]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM usage_logs ORDER BY id DESC LIMIT ?",
            (min(limit, 100),),
        ).fetchall()
    return {"logs": [dict(r) for r in rows]}


@app.post("/admin/reset")
def admin_reset() -> dict[str, str]:
    _request_windows.clear()
    with get_db() as conn:
        conn.execute("DELETE FROM usage_logs")
    return {"status": "reset_ok"}
