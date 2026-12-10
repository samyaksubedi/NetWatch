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

# --- start engine (elevated) -------------------------------------------------
Write-Host "Starting NetWatch engine (http://127.0.0.1:8000) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-NoProfile", "-Command",
    "cd '$engine'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --host 127.0.0.1 --port 8000"
)

# --- start dashboard ---------------------------------------------------------
Write-Host "Starting NetWatch dashboard (http://localhost:3000) ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-NoProfile", "-Command",
    "cd '$dashboard'; npm run dev"
)

# --- open browser once the dashboard is likely up ----------------------------
Write-Host "Opening the dashboard in your browser ..." -ForegroundColor Green
$deadline = (Get-Date).AddSeconds(30)
while ((Get-Date) -lt $deadline) {
    try {
        Invoke-WebRequest "http://localhost:3000" -UseBasicParsing -TimeoutSec 2 | Out-Null
        break
    } catch { Start-Sleep -Milliseconds 800 }
}
Start-Process "http://localhost:3000"
Write-Host "NetWatch is running. Close the two windows to stop it." -ForegroundColor Cyan
