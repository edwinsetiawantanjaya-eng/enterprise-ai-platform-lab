# Week 01 Assignment: Build Your Own Mini LLM Gateway

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-01-<your-name>`  
**Working folder:** `modules/01-llm-gateway/assignment/starter/`

## Objective
Implement the core governance layer of an OpenAI-compatible LLM Gateway inside `starter/app.py` without modifying `test_gateway.py`.

## Tasks

1. **TODO 1: Virtual Key Auth & Token Budget Check**
   - Validate `Authorization: Bearer <virtual_key>` against `modules/01-llm-gateway/data/virtual_keys.json`.
   - Return `HTTP 401` if the header is missing or the key is unknown.
   - Sum previously used tokens from SQLite for that key. Return `HTTP 429` if `used_tokens >= token_budget`.

2. **TODO 2: Model Alias Routing & Auto-Fallback**
   - Resolve `req.model` (for example `helpdesk-default`) to its `primary` and `fallback` model names.
   - Return `HTTP 400` if the alias does not exist.
   - Call `call_upstream_model(primary, ..., simulate_down=req.simulate_primary_down)`.
   - If the primary call raises an exception, automatically retry with `fallback` and set `fallback_used = True`.

3. **TODO 3: SQLite Usage Logging**
   - Insert every successful request into the `usage_logs` table (`api_key`, `owner`, `requested_model`, `served_model`, `fallback_used`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `latency_ms`, `status`).

4. **BONUS (Optional): Sliding-Window Rate Limit (RPM)**
   - Enforce `rpm_limit` requests per 60-second window per virtual key and return `HTTP 429` when exceeded.

## How to Verify Locally
```powershell
uv run pytest modules/01-llm-gateway/assignment/starter/test_gateway.py -v
```

## How to Submit
```powershell
git checkout main
git pull origin main
git checkout -b submit/week-01-<your-name>
# complete TODOs in modules/01-llm-gateway/assignment/starter/app.py
git add modules/01-llm-gateway/assignment/starter/app.py
git commit -m "feat(week-01): implement gateway auth, fallback, and logging"
git push -u origin submit/week-01-<your-name>
```
Open a Pull Request targeting `main` before next week's sharing session (do not merge).
