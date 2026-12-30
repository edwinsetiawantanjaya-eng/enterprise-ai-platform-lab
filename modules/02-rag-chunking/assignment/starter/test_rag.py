"""Acceptance tests for Week 02 RAG & Chunking assignment."""

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

TARGET_APP_PATH = Path(__file__).resolve().parent / "app.py"


def _get_client() -> TestClient:
    spec = importlib.util.spec_from_file_location("target_rag_app", TARGET_APP_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["target_rag_app"] = mod
    spec.loader.exec_module(mod)
    return TestClient(mod.app)


def test_retrieves_vpn_sop_with_citation():
    client = _get_client()
    r = client.post("/rag/search", json={"query": "VPN Error 809", "strategy": "section", "mode": "hybrid_rrf"})
    assert r.status_code == 200
    body = r.json()
    assert body["grounded"] is True
    assert any(c.startswith("SOP-VPN-01") for c in body["citations"])


def test_respects_department_metadata_filter():
    client = _get_client()
    r = client.post("/rag/search", json={"query": "VPN Error 809", "department": "procurement", "mode": "bm25"})
    assert r.status_code == 200
    body = r.json()
    assert body["grounded"] is False
    assert body["citations"] == []
