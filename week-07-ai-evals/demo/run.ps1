$ErrorActionPreference = "Stop"
Write-Host "Starting Week 07 AI Eval Runner on http://127.0.0.1:8016 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8016 --reload
