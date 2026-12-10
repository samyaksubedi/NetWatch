<#
.SYNOPSIS
  NetWatch installer / bootstrapper. Auto-installs prerequisites, sets the
  project up, and creates the Desktop + Start-menu shortcuts. Like a real app
  installer: run once and you're ready.
.DESCRIPTION
  Installs (only what's missing): Python 3.11 and Node LTS via winget, and
  Npcap (capture driver) from npcap.com. WinDivert (throttle/block) needs no
  separate download - it ships inside the pydivert pip package. Then runs
  setup.ps1 (venv + deps + env) and Install-Shortcut.ps1.
.PARAMETER Launch
  Start NetWatch immediately after installing.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1 -Launch
#>
[CmdletBinding()]
param([switch]$Launch)
$ErrorActionPreference = "Stop"

# --- self-elevate (visible, so you can watch progress) -----------------------
$principal = New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    $argList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-File", "`"$PSCommandPath`"")
    if ($Launch) { $argList += "-Launch" }
    Start-Process powershell -Verb RunAs -ArgumentList $argList
    exit
}

$root = Split-Path $PSScriptRoot -Parent
function Step($m) { Write-Host "`n==> $m" -ForegroundColor Cyan }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
}

$hasWinget = Have winget
if (-not $hasWinget) {
    Write-Host "winget not found. Install 'App Installer' from the Microsoft Store, " -ForegroundColor Yellow
    Write-Host "or install Python 3.11 and Node LTS manually, then re-run." -ForegroundColor Yellow
}

# --- Python 3.11+ ------------------------------------------------------------
Step "Python 3.11+"
$pyOk = $false
if (Have python) {
    try {
        $pv = & python -c "import sys;print('%d.%d'%sys.version_info[:2])" 2>$null
        if ($pv -and [version]$pv -ge [version]"3.11") { $pyOk = $true; Write-Host "Found Python $pv" }
    } catch { }
}
if (-not $pyOk) {
    if ($hasWinget) {
        winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
        Refresh-Path
    } else { Start-Process "https://www.python.org/downloads/" }
}

# --- Node LTS ----------------------------------------------------------------
Step "Node.js (LTS)"
if (Have node) {
    Write-Host "Found Node $((node --version))"
} elseif ($hasWinget) {
    winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
    Refresh-Path
} else { Start-Process "https://nodejs.org/" }

# --- Npcap (capture driver; not on winget) -----------------------------------
Step "Npcap (capture driver)"
$npcapInstalled = (Test-Path "$env:SystemRoot\System32\Npcap") -or
                  ($null -ne (Get-Service npcap -ErrorAction SilentlyContinue))
if ($npcapInstalled) {
    Write-Host "Npcap already installed."
} else {
    try {
        Write-Host "Finding the latest Npcap..."
        $page = (Invoke-WebRequest "https://npcap.com/" -UseBasicParsing -TimeoutSec 20).Content
        $file = ([regex]::Match($page, 'npcap-[\d.]+\.exe')).Value
        if (-not $file) { throw "could not detect version" }
        $url = "https://npcap.com/dist/$file"
        $dest = Join-Path $env:TEMP $file
        Write-Host "Downloading $url ..."
        Invoke-WebRequest $url -OutFile $dest -UseBasicParsing
        Write-Host "Launching the Npcap installer - click through it (keep the defaults)." -ForegroundColor Yellow
        Start-Process -FilePath $dest -Wait
    } catch {
        Write-Host "Auto-download failed ($($_.Exception.Message))." -ForegroundColor Yellow
        Write-Host "Opening the Npcap download page - install it, then re-run this." -ForegroundColor Yellow
        Start-Process "https://npcap.com/#download"
    }
}

# --- project deps (venv + pip incl. pydivert/WinDivert, npm, env) ------------
Step "Project dependencies"
if (-not (Have python)) {
    Write-Host "Python still isn't on PATH - open a NEW terminal and re-run install.ps1." -ForegroundColor Red
    Read-Host "Press Enter to exit"; exit 1
}
& "$root\scripts\setup.ps1"

# --- shortcuts ---------------------------------------------------------------
Step "Shortcuts"
& "$root\scripts\Install-Shortcut.ps1"

Step "NetWatch is installed"
Write-Host "Start it from the 'NetWatch' Desktop icon (or Start menu)." -ForegroundColor Green
if ($Launch) { & "$root\scripts\launch.ps1" }
