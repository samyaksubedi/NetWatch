<#
.SYNOPSIS
  One-click NetWatch launcher. Self-elevates to Administrator, starts the engine
  and the dashboard in their own windows, and opens the browser.
.DESCRIPTION
  Admin is required for live capture/control (raw NIC via Npcap, WinDivert).
  If not already elevated, this script relaunches itself with a UAC prompt.
  Run plain (or via the desktop shortcut from Install-Shortcut.ps1).
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"

# --- self-elevate ------------------------------------------------------------
$principal = New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -Verb RunAs -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`""
    )
    exit
}

$root = Split-Path $PSScriptRoot -Parent
$engine = Join-Path $root "engine"
$dashboard = Join-Path $root "dashboard"

# --- preflight ---------------------------------------------------------------
if (-not (Test-Path (Join-Path $engine ".venv\Scripts\python.exe"))) {
    Write-Host "Engine not set up. Run .\scripts\setup.ps1 first." -ForegroundColor Red
    Read-Host "Press Enter to exit"; exit 1
}
if (-not (Test-Path (Join-Path $dashboard "node_modules"))) {
    Write-Host "Dashboard not set up. Run .\scripts\setup.ps1 first." -ForegroundColor Red
    Read-Host "Press Enter to exit"; exit 1
}

# --- pick free ports (skip past anything already listening) ------------------
function Test-PortFree([int]$port) {
    try {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
        $l.Start(); $l.Stop(); return $true
    } catch { return $false }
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

# --- start engine (elevated) -------------------------------------------------
# Pass the dashboard origin so the engine's CORS matches the chosen port.
Write-Host "Starting NetWatch engine ($engineUrl) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-NoProfile", "-Command",
    "cd '$engine'; .\.venv\Scripts\Activate.ps1; `$env:NETWATCH_DASHBOARD_ORIGIN='$dashUrl'; uvicorn app.main:app --host 127.0.0.1 --port $enginePort"
)

# --- start dashboard ---------------------------------------------------------
# Point the dashboard at the chosen engine port and bind it to the chosen port.
Write-Host "Starting NetWatch dashboard ($dashUrl) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-NoProfile", "-Command",
    "cd '$dashboard'; `$env:PORT='$dashPort'; `$env:NEXT_PUBLIC_ENGINE_URL='$engineUrl'; `$env:NEXT_PUBLIC_ENGINE_WS='ws://127.0.0.1:$enginePort/ws'; npm run dev"
)

# --- open browser once the dashboard is actually serving ---------------------
Write-Host "Waiting for the dashboard, then opening your browser ..." -ForegroundColor Green
$deadline = (Get-Date).AddSeconds(40)
while ((Get-Date) -lt $deadline) {
    try {
        Invoke-WebRequest $dashUrl -UseBasicParsing -TimeoutSec 2 | Out-Null
        break
    } catch { Start-Sleep -Milliseconds 800 }
}
Start-Process $dashUrl
Write-Host ""
Write-Host "NetWatch is running:" -ForegroundColor Cyan
Write-Host "  dashboard : $dashUrl"
Write-Host "  engine    : $engineUrl  (docs at $engineUrl/docs)"
Write-Host "Close the two windows to stop it."
