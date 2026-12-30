# Week 07 Assignment: Automated AI Eval Runner & Release Gate

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-07-<your-name>`  
**Working folder:** `modules/07-ai-evals/assignment/starter/`

## Tasks
1. **TODO 1: Compute Hit@K & MRR** over `modules/07-ai-evals/data/golden_dataset.jsonl`.
2. **TODO 2: Keyword Groundedness Check** verifying expected keywords exist in retrieved text.
3. **TODO 3: CI Release Gate** setting `gate_passed = True` only when `hit_at_k >= min_hit_rate` and `groundedness >= min_hit_rate`.
4. **BONUS**: Add 5 custom edge-case queries to `golden_dataset.jsonl`.

## Verify Locally
```powershell
uv run pytest modules/07-ai-evals/assignment/starter/test_evals.py -v
```
