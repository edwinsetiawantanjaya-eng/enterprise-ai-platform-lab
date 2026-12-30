$ErrorActionPreference = "Stop"
Write-Host "Starting Week 02 RAG & Chunking Demo on http://127.0.0.1:8011 ..." -ForegroundColor Cyan
uv run uvicorn app:app --app-dir "$PSScriptRoot" --host 127.0.0.1 --port 8011 --reload
