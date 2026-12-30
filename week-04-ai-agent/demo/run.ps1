$ErrorActionPreference = "Stop"
Write-Host "Starting Week 04 Mini ReAct AI Agent on http://127.0.0.1:8013 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8013 --reload
