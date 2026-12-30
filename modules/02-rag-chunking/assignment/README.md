# Week 02 Assignment: RAG Chunking, Metadata Filter & Citations

**Estimated time:** 2 to 4 hours  
**Submission branch:** `submit/week-02-<your-name>`  
**Working folder:** `modules/02-rag-chunking/assignment/starter/`

## Tasks
1. **TODO 1: Fixed & Section Chunking** in `starter/app.py` (`chunk_fixed`, `chunk_section`).
2. **TODO 2: Metadata Filter & Hybrid RRF** (`search_chunks` filtering by `department` and combining keyword + vector ranks).
3. **TODO 3: Grounded Response & Citations** (`POST /rag/search` returning `citations` list and `grounded=False` when no match exists).
4. **BONUS**: Return `matched_terms` per hit for debugging.

## Verify Locally
```powershell
uv run pytest modules/02-rag-chunking/assignment/starter/test_rag.py -v
```
