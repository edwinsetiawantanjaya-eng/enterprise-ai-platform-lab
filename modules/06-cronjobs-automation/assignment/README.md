# Week 06 Assignment: Idempotent AI Cronjob & Retry Runner

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-06-<your-name>`  
**Working folder:** `modules/06-cronjobs-automation/assignment/starter/`

## Tasks
1. **TODO 1: Idempotency Guard** using `job_key = f"daily-digest-{req.run_date}"` so duplicate runs return `status="skipped_idempotent"`.
2. **TODO 2: Bounded Retry Loop (Max 3)** retrying transient upstream failures and recording total `attempts`.
3. **TODO 3: Persist Report & Failure Audit** in SQLite `job_runs`.
4. **BONUS**: Support `force=True` to allow manual operator re-runs.

## Verify Locally
```powershell
uv run pytest modules/06-cronjobs-automation/assignment/starter/test_cronjob.py -v
```
