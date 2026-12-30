"""Week 7 Live Demo: Automated AI Eval Runner (Hit@K, MRR, Groundedness, CI Release Gate)."""

import json
import math
import re
import sqlite3
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CORPUS_FILE = DATA_DIR / "corpus.json"
GOLDEN_FILE = DATA_DIR / "golden_dataset.jsonl"
DB_PATH = Path(__file__).resolve().parent / "evals_demo.db"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini AI Eval Runner (Week 7 Demo)", version="1.0.0")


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
            CREATE TABLE IF NOT EXISTS eval_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode TEXT NOT NULL,
                top_k INTEGER NOT NULL,
                hit_at_k REAL NOT NULL,
                mrr REAL NOT NULL,
                groundedness REAL NOT NULL,
                gate_passed INTEGER NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _char_vec(text: str, dims: int = 128) -> list[float]:
    s = " " + re.sub(r"\s+", " ", text.lower()) + " "
    v = [0.0] * dims
    for i in range(max(0, len(s) - 2)):
        v[hash(s[i : i + 3]) % dims] += 1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


def retrieve_docs(query: str, corpus: list[dict[str, str]], mode: str, top_k: int) -> list[dict[str, str]]:
    q_toks = set(_tokens(query))
    bm25_scores = []
    for doc in corpus:
        c = Counter(_tokens(doc["text"]))
        bm25_scores.append(sum(c[t] for t in q_toks))

    if mode == "keyword_strict":
        # Deliberately weaker baseline (only exact overlap count)
        order = sorted(range(len(corpus)), key=lambda i: bm25_scores[i], reverse=True)
        return [corpus[i] for i in order[:top_k] if bm25_scores[i] > 0]

    # Hybrid RRF (exact keyword + char-trigram cosine)
    qv = _char_vec(query)
    vec_scores = [sum(a * b for a, b in zip(qv, _char_vec(d["text"]))) for d in corpus]
    b_ord = sorted(range(len(corpus)), key=lambda i: bm25_scores[i], reverse=True)
    v_ord = sorted(range(len(corpus)), key=lambda i: vec_scores[i], reverse=True)
    rrf: dict[int, float] = {}
    for rank, idx in enumerate(b_ord, start=1):
        rrf[idx] = rrf.get(idx, 0.0) + (1.0 / (60 + rank)) if bm25_scores[idx] > 0 else rrf.get(idx, 0.0)
    for rank, idx in enumerate(v_ord, start=1):
        rrf[idx] = rrf.get(idx, 0.0) + (1.0 / (60 + rank))
    order = sorted(rrf.keys(), key=lambda i: rrf[i], reverse=True)
    return [corpus[i] for i in order[:top_k]]


class RunEvalRequest(BaseModel):
    mode: str = Field(default="hybrid_rrf")
    top_k: int = Field(default=3, ge=1, le=5)
    min_hit_rate: float = Field(default=0.80, ge=0.0, le=1.0)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-07-ai-evals"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.post("/evals/run")
def run_eval(req: RunEvalRequest) -> dict[str, Any]:
    init_db()
    corpus = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
    cases = [json.loads(ln) for ln in GOLDEN_FILE.read_text(encoding="utf-8").strip().splitlines() if ln.strip()]

    hits = 0
    rr_sum = 0.0
    grounded_count = 0
    details = []

    for case in cases:
        retrieved = retrieve_docs(case["query"], corpus, req.mode, req.top_k)
        ret_ids = [d["doc_id"] for d in retrieved]
        expected_id = case["expected_doc_id"]

        rank = ret_ids.index(expected_id) + 1 if expected_id in ret_ids else 0
        is_hit = rank > 0
        if is_hit:
            hits += 1
            rr_sum += 1.0 / rank

        combined_text = " ".join(d["text"].lower() for d in retrieved)
        is_grounded = all(kw.lower() in combined_text for kw in case["expected_keywords"])
        if is_grounded:
            grounded_count += 1

        details.append({
            "id": case["id"],
            "query": case["query"],
            "expected_doc_id": expected_id,
            "retrieved_ids": ret_ids,
            "rank": rank,
            "hit": is_hit,
            "grounded": is_grounded,
        })

    total = max(1, len(cases))
    hit_at_k = round(hits / total, 4)
    mrr = round(rr_sum / total, 4)
    groundedness = round(grounded_count / total, 4)
    gate_passed = hit_at_k >= req.min_hit_rate and groundedness >= req.min_hit_rate

    with get_db() as conn:
        conn.execute(
            "INSERT INTO eval_runs (mode, top_k, hit_at_k, mrr, groundedness, gate_passed) VALUES (?, ?, ?, ?, ?, ?)",
            (req.mode, req.top_k, hit_at_k, mrr, groundedness, 1 if gate_passed else 0),
        )

    return {
        "mode": req.mode,
        "top_k": req.top_k,
        "total_cases": len(cases),
        "metrics": {"hit_at_k": hit_at_k, "mrr": mrr, "groundedness": groundedness},
        "gate_passed": gate_passed,
        "cases": details,
    }


@app.get("/evals/history")
def eval_history() -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM eval_runs ORDER BY id DESC LIMIT 15").fetchall()
    return {"runs": [dict(r) for r in rows]}


@app.post("/admin/reset")
def reset_evals() -> dict[str, str]:
    init_db()
    with get_db() as conn:
        conn.execute("DELETE FROM eval_runs")
    return {"status": "reset_ok"}
