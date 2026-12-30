$ErrorActionPreference = "Stop"
Write-Host "Starting Week 03 Mini MCP Tool Server on http://127.0.0.1:8012 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8012 --reload
