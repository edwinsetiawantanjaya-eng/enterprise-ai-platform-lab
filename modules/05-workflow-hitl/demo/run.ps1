$ErrorActionPreference = "Stop"
Write-Host "Starting Week 05 YAML Workflow & HITL Engine on http://127.0.0.1:8014 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8014 --reload
