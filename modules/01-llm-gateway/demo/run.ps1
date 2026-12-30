$ErrorActionPreference = "Stop"
Write-Host "Starting Week 01 Mini LLM Gateway Demo on http://127.0.0.1:8010 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8010 --reload
