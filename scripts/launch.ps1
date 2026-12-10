<#
.SYNOPSIS
  One-click, HEADLESS NetWatch launcher. Self-elevates, starts the engine and
  dashboard as hidden background processes, and opens the browser.
.DESCRIPTION
  No visible terminal windows. Admin is required for live capture/control, so
  this self-elevates (UAC) if needed. It is single-instance: a previous launch
  is stopped first, and free ports are chosen if 8000/3000 are taken (e.g. by
  another dev server). Logs + PIDs live in %LOCALAPPDATA%\NetWatch.
  Stop it with scripts\Stop-NetWatch.ps1 (or the Stop NetWatch shortcut).
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"

# --- self-elevate (hidden) ---------------------------------------------------
$principal = New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -Verb RunAs -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
        "-File", "`"$PSCommandPath`""
    )
    exit
}

$root = Split-Path $PSScriptRoot -Parent
$engine = Join-Path $root "engine"
$dashboard = Join-Path $root "dashboard"
$state = Join-Path $env:LOCALAPPDATA "NetWatch"
$logDir = Join-Path $state "logs"
$pidFile = Join-Path $state "pids.json"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Notify($msg, $icon = 0x40) {
    (New-Object -ComObject WScript.Shell).Popup($msg, 0, "NetWatch", $icon) | Out-Null
}
function Stop-Tree($procId) {
    if ($procId) { & taskkill /PID $procId /T /F 2>$null | Out-Null }
}
function Test-PortFree([int]$port) {
    # Treat the port as busy if ANYTHING is listening on it, on any local
    # address (IPv4, IPv6 '::', 0.0.0.0) - a loopback-only bind test misses an
    # existing IPv6/dual-stack listener (e.g. another dev server).
    $busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    return (-not $busy)
}
function Get-FreePort([int]$start) {
    for ($p = $start; $p -lt ($start + 50); $p++) { if (Test-PortFree $p) { return $p } }
    throw "No free port found in $start..$($start + 49)."
}

# --- preflight ---------------------------------------------------------------
if (-not (Test-Path (Join-Path $engine ".venv\Scripts\python.exe")) -or
    -not (Test-Path (Join-Path $dashboard "node_modules"))) {
    Notify "NetWatch isn't set up yet.`n`nOpen PowerShell in the project folder and run:`n    .\scripts\setup.ps1" 0x30
    exit 1
}

# --- stop any previous instance (single-instance; also frees our ports) ------
if (Test-Path $pidFile) {
    try {
        $old = Get-Content $pidFile -Raw | ConvertFrom-Json
        Stop-Tree $old.engine
        Stop-Tree $old.dashboard
    } catch { }
    Remove-Item $pidFile -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 600
}

# --- pick free ports ---------------------------------------------------------
$enginePort = Get-FreePort 8000
$dashPort = Get-FreePort 3000
$engineUrl = "http://127.0.0.1:$enginePort"
$dashUrl = "http://localhost:$dashPort"

# --- start engine (hidden) ---------------------------------------------------
$py = Join-Path $engine ".venv\Scripts\python.exe"
$env:NETWATCH_DASHBOARD_ORIGIN = $dashUrl
$pEngine = Start-Process -FilePath $py -WorkingDirectory $engine -WindowStyle Hidden -PassThru `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$enginePort" `
    -RedirectStandardOutput (Join-Path $logDir "engine.log") `
    -RedirectStandardError (Join-Path $logDir "engine.err.log")

# --- start dashboard (hidden; via cmd so the node tree is killable) ----------
$env:PORT = "$dashPort"
$env:NEXT_PUBLIC_ENGINE_URL = $engineUrl
$env:NEXT_PUBLIC_ENGINE_WS = "ws://127.0.0.1:$enginePort/ws"
$pDash = Start-Process -FilePath "cmd.exe" -WorkingDirectory $dashboard -WindowStyle Hidden -PassThru `
    -ArgumentList "/c", "npm run dev" `
    -RedirectStandardOutput (Join-Path $logDir "dashboard.log") `
    -RedirectStandardError (Join-Path $logDir "dashboard.err.log")

# --- record PIDs + ports -----------------------------------------------------
@{
    engine = $pEngine.Id; dashboard = $pDash.Id
    enginePort = $enginePort; dashPort = $dashPort
} | ConvertTo-Json | Set-Content -Path $pidFile -Encoding ASCII

# --- wait for the dashboard, then open the browser ---------------------------
$deadline = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt $deadline) {
    try { Invoke-WebRequest $dashUrl -UseBasicParsing -TimeoutSec 2 | Out-Null; break }
    catch { Start-Sleep -Milliseconds 800 }
}
Start-Process $dashUrl
