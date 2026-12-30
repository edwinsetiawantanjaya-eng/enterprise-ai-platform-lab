"""Week 2 Live Demo: RAG & Chunking Playground (Fixed vs Section Chunking, BM25 + Vector Hybrid RRF, Citations)."""

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

SOPS_DIR = Path(__file__).resolve().parents[1] / "data" / "sops"
UI_PATH = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="Mini RAG & Chunking Playground (Week 2 Demo)", version="1.0.0")


def parse_sop_file(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {"doc_id": path.stem.upper(), "department": "general", "title": path.stem}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = parts[2].strip()
    return {**meta, "filename": path.name, "body": body}


def load_all_sops() -> list[dict[str, Any]]:
    return [parse_sop_file(p) for p in sorted(SOPS_DIR.glob("*.md"))]


def chunk_fixed(doc: dict[str, Any], chunk_size: int = 220, overlap: int = 40) -> list[dict[str, Any]]:
    text = " ".join(doc["body"].split())
    step = max(20, chunk_size - overlap)
    chunks = []
    idx = 0
    for start in range(0, len(text), step):
        piece = text[start : start + chunk_size].strip()
        if not piece:
            continue
        idx += 1
        chunks.append({
            "chunk_id": f"{doc['doc_id']}#F{idx}",
            "doc_id": doc["doc_id"],
            "department": doc["department"],
            "title": doc["title"],
            "section": f"Fixed Window {idx}",
            "text": piece,
        })
        if start + chunk_size >= len(text):
            break
    return chunks


def chunk_section(doc: dict[str, Any]) -> list[dict[str, Any]]:
    sections = re.split(r"\n(?=## )", doc["body"])
    chunks = []
    idx = 0
    for sec in sections:
        sec_clean = sec.strip()
        if not sec_clean or sec_clean.startswith("# "):
            # Skip top-level title-only block if no body
            lines = [ln for ln in sec_clean.splitlines() if ln.strip() and not ln.startswith("# ")]
            if not lines:
                continue
        heading = sec_clean.splitlines()[0].lstrip("# ").strip()
        idx += 1
        chunks.append({
            "chunk_id": f"{doc['doc_id']}#S{idx}",
            "doc_id": doc["doc_id"],
            "department": doc["department"],
            "title": doc["title"],
            "section": heading,
            "text": sec_clean,
        })
    return chunks


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def char_ngram_vec(text: str, dims: int = 128) -> list[float]:
    """Deterministic lightweight char-trigram hashed vector for offline semantic-like similarity."""
    cleaned = " " + re.sub(r"\s+", " ", text.lower()) + " "
    vec = [0.0] * dims
    for i in range(max(0, len(cleaned) - 2)):
        tri = cleaned[i : i + 3]
        bucket = hash(tri) % dims
        vec[bucket] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine_sim(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def bm25_scores(query: str, chunks: list[dict[str, Any]]) -> list[float]:
    q_tokens = tokenize(query)
    if not q_tokens or not chunks:
        return [0.0] * len(chunks)
    docs_tokens = [tokenize(c["text"]) for c in chunks]
    avg_len = sum(len(d) for d in docs_tokens) / max(1, len(docs_tokens))
    df: Counter[str] = Counter()
    for d in docs_tokens:
        for t in set(d):
            df[t] += 1
    n = len(docs_tokens)
    k1, b = 1.5, 0.75
    scores = []
    for d in docs_tokens:
        tf = Counter(d)
        score = 0.0
        for qt in q_tokens:
            if tf[qt] == 0:
                continue
            idf = math.log(1 + (n - df[qt] + 0.5) / (df[qt] + 0.5))
            num = tf[qt] * (k1 + 1)
            den = tf[qt] + k1 * (1 - b + b * (len(d) / max(1.0, avg_len)))
            score += idf * (num / den)
        scores.append(score)
    return scores


def search_chunks(
    query: str,
    chunks: list[dict[str, Any]],
    mode: str = "hybrid_rrf",
    department: str | None = None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    filtered = [c for c in chunks if not department or department == "all" or c["department"] == department]
    if not filtered:
        return []

    bm25 = bm25_scores(query, filtered)
    q_vec = char_ngram_vec(query)
    vecs = [cosine_sim(q_vec, char_ngram_vec(c["text"])) for c in filtered]

    if mode == "bm25":
        ranked = sorted(enumerate(filtered), key=lambda x: bm25[x[0]], reverse=True)
        out = []
        for idx, c in ranked[:top_k]:
            if bm25[idx] > 0:
                out.append({**c, "score": round(bm25[idx], 4), "bm25": round(bm25[idx], 4), "vector": round(vecs[idx], 4)})
        return out

    if mode == "vector":
        ranked = sorted(enumerate(filtered), key=lambda x: vecs[x[0]], reverse=True)
        return [{**c, "score": round(vecs[idx], 4), "bm25": round(bm25[idx], 4), "vector": round(vecs[idx], 4)} for idx, c in ranked[:top_k] if vecs[idx] > 0.15]

    # Hybrid RRF: Reciprocal Rank Fusion
    bm25_order = [i for i, _ in sorted(enumerate(filtered), key=lambda x: bm25[x[0]], reverse=True)]
    vec_order = [i for i, _ in sorted(enumerate(filtered), key=lambda x: vecs[x[0]], reverse=True)]
    k_rrf = 60
    rrf: dict[int, float] = {}
    for rank, idx in enumerate(bm25_order, start=1):
        rrf[idx] = rrf.get(idx, 0.0) + (1.0 / (k_rrf + rank)) if bm25[idx] > 0 else rrf.get(idx, 0.0)
    for rank, idx in enumerate(vec_order, start=1):
        rrf[idx] = rrf.get(idx, 0.0) + (1.0 / (k_rrf + rank)) if vecs[idx] > 0.15 else rrf.get(idx, 0.0)

    ranked = sorted(rrf.items(), key=lambda x: x[1], reverse=True)
    return [
        {**filtered[idx], "score": round(score, 5), "bm25": round(bm25[idx], 4), "vector": round(vecs[idx], 4)}
        for idx, score in ranked[:top_k]
        if score > 0
    ]


class ChunkPreviewRequest(BaseModel):
    strategy: str = Field(default="section")
    chunk_size: int = Field(default=220, ge=80, le=800)
    overlap: int = Field(default=40, ge=0, le=200)


class SearchRequest(BaseModel):
    query: str
    strategy: str = Field(default="section")
    mode: str = Field(default="hybrid_rrf")
    department: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)
    chunk_size: int = Field(default=220, ge=80, le=800)
    overlap: int = Field(default=40, ge=0, le=200)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "week-02-rag-chunking"}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return UI_PATH.read_text(encoding="utf-8")


@app.post("/rag/chunk-preview")
def chunk_preview(req: ChunkPreviewRequest) -> dict[str, Any]:
    docs = load_all_sops()
    all_chunks = []
    for d in docs:
        all_chunks.extend(chunk_fixed(d, req.chunk_size, req.overlap) if req.strategy == "fixed" else chunk_section(d))
    return {"strategy": req.strategy, "total_docs": len(docs), "total_chunks": len(all_chunks), "chunks": all_chunks}


@app.post("/rag/search")
def rag_search(req: SearchRequest) -> dict[str, Any]:
    docs = load_all_sops()
    all_chunks = []
    for d in docs:
        all_chunks.extend(chunk_fixed(d, req.chunk_size, req.overlap) if req.strategy == "fixed" else chunk_section(d))
    hits = search_chunks(req.query, all_chunks, mode=req.mode, department=req.department, top_k=req.top_k)
    if not hits:
        return {
            "grounded": False,
            "answer": "Not found in company SOPs for the selected filter. Refusing to hallucinate.",
            "citations": [],
            "results": [],
        }
    top = hits[0]
    citations = [h["chunk_id"] for h in hits]
    answer = f"Based on [{top['chunk_id']}] ({top['title']} - {top['section']}): {top['text']}"
    return {"grounded": True, "answer": answer, "citations": citations, "results": hits}
