# Launch both the NetWatch engine and dashboard in separate windows.
# Run from the repo root:  .\scripts\dev.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

Write-Host "Starting NetWatch engine (http://127.0.0.1:8000) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\engine'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
)

Write-Host "Starting NetWatch dashboard (http://localhost:3000) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\dashboard'; npm run dev"
)
