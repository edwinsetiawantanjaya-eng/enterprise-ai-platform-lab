"""Week 7 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
CORPUS_FILE = DATA_DIR / "corpus.json"
GOLDEN_FILE = DATA_DIR / "golden_dataset.jsonl"

app = FastAPI(title="Week 7 Assignment - AI Eval Runner", version="0.1.0")


class RunEvalRequest(BaseModel):
    mode: str = Field(default="hybrid_rrf")
    top_k: int = Field(default=3, ge=1, le=5)
    min_hit_rate: float = Field(default=0.80, ge=0.0, le=1.0)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-07-assignment-starter"}


@app.post("/evals/run")
def run_eval(req: RunEvalRequest) -> dict[str, Any]:
    # TODO 1: Load corpus & golden_dataset.jsonl, compute hit_at_k and mrr
    # TODO 2: Compute keyword groundedness score
    # TODO 3: Compute gate_passed and return {"metrics": {...}, "gate_passed": bool, "cases": [...]}
    raise HTTPException(status_code=501, detail="TODO 1-3 not implemented yet.")
