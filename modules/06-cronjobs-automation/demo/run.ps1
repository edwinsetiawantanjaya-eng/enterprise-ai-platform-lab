$ErrorActionPreference = "Stop"
Write-Host "Starting Week 06 AI Cronjob & Daily Digest Runner on http://127.0.0.1:8015 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8015 --reload
