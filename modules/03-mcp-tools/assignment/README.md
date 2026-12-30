# Week 03 Assignment: Mini MCP Tool Server & JSONL Audit Log

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-03-<your-name>`  
**Working folder:** `modules/03-mcp-tools/assignment/starter/`

## Tasks
1. **TODO 1: Tool Catalog (`GET /mcp/tools`)** exposing schemas for `check_ticket_status` and `create_draft_ticket`.
2. **TODO 2: Validated Execution (`POST /mcp/execute`)** rejecting bad inputs with `HTTP 400` and returning structured results.
3. **TODO 3: JSONL Audit Trail** appending every execution to `AUDIT_LOG` and exposing `GET /admin/audit`.
4. **BONUS**: Expose `GET /mcp/skill` returning `data/SKILL.md`.

## Verify Locally
```powershell
uv run pytest modules/03-mcp-tools/assignment/starter/test_mcp.py -v
```
