# Week 04 Assignment: Build a Bounded ReAct Helpdesk Agent

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-04-<your-name>`  
**Working folder:** `modules/04-ai-agent/assignment/starter/`

## Tasks
1. **TODO 1: ReAct Tool Loop** calling ticket lookup and SOP search based on user input, returning a structured `trace`.
2. **TODO 2: Session Memory & Max-Step Guard** keeping per-session history and enforcing `req.max_steps`.
3. **TODO 3: Out-of-Scope Refusal** setting `refused=True` for non-IT queries without executing tools.
4. **BONUS**: Multi-tool chaining in a single turn (both `TKT-*` lookup + SOP search).

## Verify Locally
```powershell
uv run pytest modules/04-ai-agent/assignment/starter/test_agent.py -v
```
