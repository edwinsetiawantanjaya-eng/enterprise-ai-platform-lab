"""End-to-end verification runner for all 7 weekly demo apps and 8 PPTX decks."""

import importlib.util
import pathlib
import sys
import tempfile

from fastapi.testclient import TestClient
from pptx import Presentation

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def verify_pptx_decks() -> None:
    decks = [
        "modules/00-kickoff/00-Program-Kickoff.pptx",
        "modules/01-llm-gateway/01-Week1-LLM-Gateway.pptx",
        "modules/02-rag-chunking/02-Week2-RAG-Chunking.pptx",
        "modules/03-mcp-tools/03-Week3-MCP-Tools.pptx",
        "modules/04-ai-agent/04-Week4-AI-Agents.pptx",
        "modules/05-workflow-hitl/05-Week5-Workflow-HITL.pptx",
        "modules/06-cronjobs-automation/06-Week6-Cronjobs-Automation.pptx",
        "modules/07-ai-evals/07-Week7-AI-Evals.pptx",
    ]
    for rel in decks:
        p = ROOT / rel
        prs = Presentation(str(p))
        assert len(prs.slides) == 7, f"Expected 7 slides in {rel}, got {len(prs.slides)}"
    print(f"[PASS] Verified all {len(decks)} PPTX decks (7 slides each)")


def verify_week1() -> None:
    mod = load_module("w1_demo", "modules/01-llm-gateway/demo/app.py")
    with tempfile.TemporaryDirectory() as td:
        mod.DB_PATH = pathlib.Path(td) / "w1.db"
        mod.init_db()
        mod._request_windows.clear()
        c = TestClient(mod.app)
        assert c.get("/health").status_code == 200
        assert c.get("/").status_code == 200
        assert c.post("/v1/chat/completions", json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "hi"}]}).status_code == 401
        r1 = c.post("/v1/chat/completions", headers={"Authorization": "Bearer sk-ai-helpdesk-001"}, json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "VPN"}]})
        assert r1.status_code == 200 and r1.json()["model"] == "gpt-4o-mini"
        r2 = c.post("/v1/chat/completions", headers={"Authorization": "Bearer sk-ai-helpdesk-001"}, json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "VPN"}], "simulate_primary_down": True})
        assert r2.status_code == 200 and r2.json()["model"] == "llama3.2-local" and r2.json()["gateway_meta"]["fallback_used"] is True
        statuses = [c.post("/v1/chat/completions", headers={"Authorization": "Bearer sk-ai-intern-002"}, json={"model": "helpdesk-default", "messages": [{"role": "user", "content": "Explain VPN"}]}).status_code for _ in range(4)]
        assert 200 in statuses and 429 in statuses
    print("[PASS] Week 01: LLM Gateway (auth, primary, fallback, budget/RPM 429)")


def verify_week2() -> None:
    mod = load_module("w2_demo", "modules/02-rag-chunking/demo/app.py")
    c = TestClient(mod.app)
    assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
    p_sec = c.post("/rag/chunk-preview", json={"strategy": "section"}).json()
    p_fix = c.post("/rag/chunk-preview", json={"strategy": "fixed", "chunk_size": 200, "overlap": 40}).json()
    assert p_sec["total_chunks"] > 0 and p_fix["total_chunks"] > 0
    s1 = c.post("/rag/search", json={"query": "VPN Error 809", "mode": "hybrid_rrf"}).json()
    assert s1["grounded"] is True and any(x.startswith("SOP-VPN-01") for x in s1["citations"])
    s2 = c.post("/rag/search", json={"query": "VPN Error 809", "department": "procurement", "mode": "bm25"}).json()
    assert s2["grounded"] is False
    print("[PASS] Week 02: RAG & Chunking (fixed/section chunks, hybrid RRF, metadata filter, citations)")


def verify_week3() -> None:
    mod = load_module("w3_demo", "modules/03-mcp-tools/demo/app.py")
    with tempfile.TemporaryDirectory() as td:
        mod.AUDIT_LOG = pathlib.Path(td) / "audit.jsonl"
        mod._tickets.clear()
        c = TestClient(mod.app)
        assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
        assert len(c.get("/mcp/tools").json()["tools"]) == 3
        assert c.post("/mcp/execute", json={"tool": "check_ticket_status", "arguments": {"ticket_id": "BAD"}}).status_code == 400
        r = c.post("/mcp/execute", json={"tool": "check_ticket_status", "arguments": {"ticket_id": "TKT-101"}})
        assert r.status_code == 200 and r.json()["result"]["ticket_id"] == "TKT-101"
        d = c.post("/mcp/execute", json={"tool": "create_draft_ticket", "arguments": {"title": "New VPN issue", "priority": "P2"}})
        assert d.status_code == 200 and d.json()["result"]["ticket_id"].startswith("TKT-")
        assert len(c.get("/admin/audit").json()["events"]) == 3
    print("[PASS] Week 03: MCP & Tools (catalog, validation 400, ticket tools, JSONL audit)")


def verify_week4() -> None:
    mod = load_module("w4_demo", "modules/04-ai-agent/demo/app.py")
    mod._sessions.clear()
    c = TestClient(mod.app)
    assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
    r1 = c.post("/agent/chat", json={"session_id": "s1", "message": "Check TKT-101 and VPN Error 809"}).json()
    assert r1["refused"] is False and "TKT-101" in r1["answer"] and "SOP-VPN-01" in r1["citations"]
    r2 = c.post("/agent/chat", json={"session_id": "s1", "message": "What is the status of that ticket?"}).json()
    assert "TKT-101" in r2["answer"]
    r3 = c.post("/agent/chat", json={"session_id": "s1", "message": "Recommend a crypto stock"}).json()
    assert r3["refused"] is True
    print("[PASS] Week 04: AI Agents (ReAct multi-tool, session memory, out-of-scope refusal)")


def verify_week5() -> None:
    mod = load_module("w5_demo", "modules/05-workflow-hitl/demo/app.py")
    with tempfile.TemporaryDirectory() as td:
        mod.DB_PATH = pathlib.Path(td) / "w5.db"
        c = TestClient(mod.app)
        assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
        s1 = c.post("/runs/start", json={"incident_title": "VPN outage P1"}).json()
        assert s1["status"] == "waiting_approval"
        a1 = c.post(f"/runs/{s1['run_id']}/approve", json={"approver": "VP IT", "note": "Approved"}).json()
        assert a1["status"] == "completed"
        s2 = c.post("/runs/start", json={"incident_title": "Minor alert"}).json()
        r2 = c.post(f"/runs/{s2['run_id']}/reject", json={"approver": "IT Lead", "note": "Ignore"}).json()
        assert r2["status"] == "rejected"
    print("[PASS] Week 05: YAML Workflow & HITL (pause at gate, approve resume, reject halt)")


def verify_week6() -> None:
    mod = load_module("w6_demo", "modules/06-cronjobs-automation/demo/app.py")
    with tempfile.TemporaryDirectory() as td:
        mod.DB_PATH = pathlib.Path(td) / "w6.db"
        c = TestClient(mod.app)
        assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
        r1 = c.post("/jobs/run-daily-digest", json={"run_date": "2026-12-30"}).json()
        assert r1["status"] == "completed" and r1["attempts"] == 1
        r2 = c.post("/jobs/run-daily-digest", json={"run_date": "2026-12-30"}).json()
        assert r2["status"] == "skipped_idempotent"
        r3 = c.post("/jobs/run-daily-digest", json={"run_date": "2026-12-31", "simulate_first_attempt_fail": True}).json()
        assert r3["status"] == "completed" and r3["attempts"] == 2
    print("[PASS] Week 06: AI Cronjobs (daily digest, idempotency skip, transient retry)")


def verify_week7() -> None:
    mod = load_module("w7_demo", "modules/07-ai-evals/demo/app.py")
    with tempfile.TemporaryDirectory() as td:
        mod.DB_PATH = pathlib.Path(td) / "w7.db"
        c = TestClient(mod.app)
        assert c.get("/health").status_code == 200 and c.get("/").status_code == 200
        ev = c.post("/evals/run", json={"mode": "hybrid_rrf", "top_k": 3, "min_hit_rate": 0.80}).json()
        assert ev["gate_passed"] is True
        assert ev["metrics"]["hit_at_k"] >= 0.80 and ev["metrics"]["mrr"] > 0.50
    print(f"[PASS] Week 07: AI Evals (Hit@3={ev['metrics']['hit_at_k']}, MRR={ev['metrics']['mrr']}, gate=PASS)")


if __name__ == "__main__":
    verify_pptx_decks()
    verify_week1()
    verify_week2()
    verify_week3()
    verify_week4()
    verify_week5()
    verify_week6()
    verify_week7()
    # Clean up any runtime .db files created during import
    for db_file in ROOT.rglob("*.db*"):
        db_file.unlink(missing_ok=True)
    print("\nALL 8 PPTX DECKS & 7 WEEKLY DEMOS VERIFIED SUCCESSFULLY.")
