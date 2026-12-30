# Enterprise AI Platform Lab

[![Python](https://img.shields.io/badge/python-3.12+-3b82f6?style=flat-square)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-10b981?style=flat-square)](https://fastapi.tiangolo.com/)
[![OpenAI Compatible](https://img.shields.io/badge/API-OpenAI%20compatible-f59e0b?style=flat-square)](https://platform.openai.com/docs/api-reference)
[![License: MIT](https://img.shields.io/badge/license-MIT-64748b?style=flat-square)](LICENSE)

A complete **7-week hands-on engineering workshop** for building production-ready Enterprise AI Platform capabilities from first principles: **LLM Gateway**, **Hybrid RAG & Chunking**, **MCP & Tool Calling**, **ReAct AI Agents**, **Declarative HITL Workflows**, **Idempotent AI Cronjobs**, and **Automated AI Evals**.

Designed for engineering teams and technical leaders transitioning from ad-hoc LLM prototypes to governed, observable, local-first AI architectures. Every module includes visual slide decks (`.pptx`), a runnable live demo (`FastAPI + single-file HTML UI`), sanitized dummy enterprise data, and a branch-based assignment starter with automated `pytest` acceptance tests.

---

## Architecture Covered

```mermaid
flowchart TB
    subgraph Clients["1. Interfaces & Triggers"]
        direction LR
        UI["Playground UI"]
        Agent["ReAct AI Agent"]
        Cron["Scheduled Cronjobs"]
    end

    subgraph Core["2. Core AI Platform Modules"]
        direction LR
        RAG["RAG & Chunking<br/>Hybrid BM25 + Dense RRF"]
        MCP["MCP Tool Server<br/>Schemas + JSONL Audit"]
        WF["Workflow Engine<br/>YAML + HITL Gate"]
        Eval["AI Evals<br/>Hit@K, MRR, Groundedness"]
    end

    subgraph Gateway["3. Governed Model Egress"]
        direction LR
        GW["LLM Gateway<br/>Virtual Keys | RPM | Budgets | Auto-Fallback"]
        DB[("SQLite WAL<br/>Usage & Audit Logs")]
        LLM["Primary / Fallback LLMs<br/>MOCK | Local Ollama | Cloud API"]
    end

    Clients --> Core
    Core --> GW
    GW --> LLM
    GW --> DB
```

---

## 7-Week Curriculum

Shared dummy case study across all modules: **Internal IT Helpdesk Assistant** (100% synthetic data, zero proprietary assets).

| Week | Module | Demo Port | Core Engineering Concepts | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Week 0** | [`00-kickoff/`](00-kickoff/) | - | Prototype vs. Enterprise AI, Target Architecture, Git PR Workflow | Ready |
| **Week 1** | [`week-01-llm-gateway/`](week-01-llm-gateway/) | `:8010` | OpenAI-compatible proxy, virtual keys (`sk-ai-*`), RPM limits, token budgets, auto-fallback, SQLite WAL telemetry | Ready |
| **Week 2** | [`week-02-rag-chunking/`](week-02-rag-chunking/) | `:8011` | Fixed vs. section chunking, overlap, BM25 + Dense Hybrid RRF, metadata filters, grounded citations | Ready |
| **Week 3** | [`week-03-mcp-tools/`](week-03-mcp-tools/) | `:8012` | JSON schema tool calling, mini MCP server, `SKILL.md`, JSONL audit logging | Ready |
| **Week 4** | [`week-04-ai-agent/`](week-04-ai-agent/) | `:8013` | ReAct loop (`Think -> Act -> Observe`), short-term memory, max-step guardrails, scope refusal | Ready |
| **Week 5** | [`week-05-workflow-hitl/`](week-05-workflow-hitl/) | `:8014` | Declarative YAML pipelines, SQLite state persistence, pause/resume Human-in-the-Loop approval gates | Ready |
| **Week 6** | [`week-06-cronjobs-automation/`](week-06-cronjobs-automation/) | `:8015` | Unattended scheduled AI jobs, idempotency keys, bounded retries, daily digest reports | Ready |
| **Week 7** | [`week-07-ai-evals/`](week-07-ai-evals/) | `:8016` | Golden datasets (JSONL), retrieval metrics (`Hit@K`, `MRR`), groundedness checks, CI release gates | Ready |

---

## Quick Start (Zero-Cost Offline Mode)

All labs default to deterministic `MOCK` mode so anyone can run demos and tests locally without paid API keys or a GPU, and switch to Ollama or an OpenAI-compatible LLM Gateway via `.env`.

### Prerequisites
- Python `3.12+`
- [`uv`](https://docs.astral.sh/uv/)
- Git

### 1. Clone & Sync
```powershell
git clone https://github.com/edwinsetiawantanjaya-eng/enterprise-ai-platform-lab.git
cd enterprise-ai-platform-lab
Copy-Item .env.example .env
uv sync --dev
```

### 2. Run Any Weekly Live Demo
```powershell
# Example: Week 01 (http://127.0.0.1:8010)
.\week-01-llm-gateway\demo\run.ps1

# Example: Week 02 (http://127.0.0.1:8011)
.\week-02-rag-chunking\demo\run.ps1
```

### 3. Verify All 7 Modules + 8 PPTX Decks
```powershell
uv run python shared/verify_all_demos.py
```

---

## Team Submission Workflow (Git Branches)

`main` remains clean and hosts official slides, live demos, dummy data, and assignment starters.

1. Sync latest weekly module:
   ```powershell
   git checkout main
   git pull origin main
   ```
2. Create a personal submission branch:
   ```powershell
   git checkout -b submit/week-01-<your-name>
   ```
3. Implement the `TODO` items inside `week-XX-<topic>/assignment/starter/`.
4. Verify acceptance tests locally:
   ```powershell
   uv run pytest week-01-llm-gateway/assignment/starter/test_gateway.py -v
   ```
5. Push your branch and open a **Pull Request** targeting `main` (PRs are reviewed and demoed live, not merged into `main`).
