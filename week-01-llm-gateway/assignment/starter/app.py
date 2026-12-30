"""Week 1 Assignment Starter: Complete TODO 1, TODO 2, TODO 3 (and optional BONUS)."""

import json
import sqlite3
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.llm_backend import call_upstream_model  # noqa: E402

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "virtual_keys.json"
DB_PATH = Path(__file__).resolve().parent / "starter_gateway.db"

app = FastAPI(title="Week 1 Assignment - Mini LLM Gateway", version="0.1.0")


def load_config() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-01-assignment-starter"}


@app.post("/v1/chat/completions")
async def chat_completions(
    req: ChatCompletionRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    cfg = load_config()
    keys_by_id = {k["api_key"]: k for k in cfg["keys"]}

    # ------------------------------------------------------------------
    # TODO 1: Validate Authorization Bearer virtual key & token budget
    # - Missing/invalid Bearer key -> raise HTTPException(status_code=401, ...)
    # - If get_used_tokens(api_key) >= token_budget -> raise HTTPException(status_code=429, ...)
    # ------------------------------------------------------------------
    raise HTTPException(status_code=501, detail="TODO 1-3 not implemented yet.")

    # ------------------------------------------------------------------
    # TODO 2: Resolve model alias (400 if unknown) + call primary model
    # - If primary raises an exception, fallback to route["fallback"]
    # - Track fallback_used = True/False
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # TODO 3: Insert usage record into SQLite `usage_logs` table
    # ------------------------------------------------------------------

    # Expected response shape (used by test_gateway.py):
    # return {
    #     "id": f"chatcmpl-{int(time.time() * 1000)}",
    #     "object": "chat.completion",
    #     "model": result.model,
    #     "gateway_meta": {
    #         "requested_alias": req.model,
    #         "fallback_used": fallback_used,
    #         "latency_ms": result.latency_ms,
    #         "owner": key_cfg["owner"],
    #     },
    #     "choices": [{"index": 0, "message": {"role": "assistant", "content": result.content}, "finish_reason": "stop"}],
    #     "usage": {
    #         "prompt_tokens": result.prompt_tokens,
    #         "completion_tokens": result.completion_tokens,
    #         "total_tokens": total_tokens,
    #     },
    # }


@app.get("/admin/logs")
def admin_logs() -> dict[str, Any]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM usage_logs ORDER BY id DESC LIMIT 20").fetchall()
    return {"logs": [dict(r) for r in rows]}
