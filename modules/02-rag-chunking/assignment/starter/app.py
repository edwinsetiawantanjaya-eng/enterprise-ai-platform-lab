"""Week 2 Assignment Starter: Complete TODO 1, TODO 2, TODO 3."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

SOPS_DIR = Path(__file__).resolve().parents[2] / "data" / "sops"
app = FastAPI(title="Week 2 Assignment - Mini RAG", version="0.1.0")


class SearchRequest(BaseModel):
    query: str
    strategy: str = Field(default="section")
    mode: str = Field(default="hybrid_rrf")
    department: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-02-assignment-starter"}


@app.post("/rag/search")
def rag_search(req: SearchRequest) -> dict[str, Any]:
    # TODO 1: Load SOP markdown files from SOPS_DIR and chunk by fixed or section strategy
    # TODO 2: Filter by req.department and rank chunks using BM25 + Vector Hybrid RRF
    # TODO 3: Return {"grounded": bool, "answer": str, "citations": [...], "results": [...]}
    raise HTTPException(status_code=501, detail="TODO 1-3 not implemented yet.")
