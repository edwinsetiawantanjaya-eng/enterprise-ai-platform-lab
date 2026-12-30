# Week 05 Assignment: Declarative YAML Workflow & HITL Gate

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-05-<your-name>`  
**Working folder:** `modules/05-workflow-hitl/assignment/starter/`

## Tasks
1. **TODO 1: Parse YAML & Pause at Gate** (`POST /runs/start` loads `incident_escalation.yaml`, runs pre-gate steps, stops with `status="waiting_approval"`).
2. **TODO 2: Persist Run State in SQLite** so state survives across requests.
3. **TODO 3: Approve & Reject Endpoints** (`POST /runs/{run_id}/approve` resumes post-gate step -> `completed`; `/reject` -> `rejected`).
4. **BONUS**: Store `approver` and `decision_note` in the SQLite audit record.

## Verify Locally
```powershell
uv run pytest modules/05-workflow-hitl/assignment/starter/test_workflow.py -v
```
