# Launch both the NetWatch engine and dashboard in separate windows (no elevation).
# For live capture/control use Start-NetWatch.bat instead. Run from the repo root:
#   .\scripts\dev.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

function Test-PortFree([int]$port) {
    # Busy if anything is listening on any local address (IPv4/IPv6/dual-stack).
    $busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    return (-not $busy)
}
function Get-FreePort([int]$start) {
    for ($p = $start; $p -lt ($start + 50); $p++) { if (Test-PortFree $p) { return $p } }
    throw "No free port found in $start..$($start + 49)."
}

$enginePort = Get-FreePort 8000
$dashPort   = Get-FreePort 3000
if ($enginePort -ne 8000) { Write-Host "Port 8000 is in use - engine will use $enginePort" -ForegroundColor Yellow }
if ($dashPort   -ne 3000) { Write-Host "Port 3000 is in use - dashboard will use $dashPort" -ForegroundColor Yellow }
$engineUrl = "http://127.0.0.1:$enginePort"
$dashUrl   = "http://localhost:$dashPort"

Write-Host "Starting NetWatch engine ($engineUrl) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\engine'; .\.venv\Scripts\Activate.ps1; `$env:NETWATCH_DASHBOARD_ORIGIN='$dashUrl'; uvicorn app.main:app --reload --host 127.0.0.1 --port $enginePort"
)

Write-Host "Starting NetWatch dashboard ($dashUrl) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\dashboard'; `$env:PORT='$dashPort'; `$env:NEXT_PUBLIC_ENGINE_URL='$engineUrl'; `$env:NEXT_PUBLIC_ENGINE_WS='ws://127.0.0.1:$enginePort/ws'; npm run dev"
)

Write-Host "dashboard: $dashUrl  |  engine: $engineUrl" -ForegroundColor Cyan
