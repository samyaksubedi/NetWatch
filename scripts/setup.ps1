<#
.SYNOPSIS
  One-shot, idempotent setup for NetWatch (engine + dashboard).
.DESCRIPTION
  Creates the engine virtualenv, installs Python deps, installs dashboard
  npm deps, and seeds .env files from the examples. Safe to re-run.
.EXAMPLE
  .\scripts\setup.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }

# --- prerequisites -----------------------------------------------------------
Step "Checking prerequisites"
foreach ($tool in @("python", "node", "npm")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Required tool '$tool' not found on PATH. Install it and re-run."
    }
}
Write-Host ("python {0}" -f (python --version))
Write-Host ("node   {0}" -f (node --version))

# --- engine ------------------------------------------------------------------
Step "Setting up engine (Python venv + deps)"
Push-Location "$root\engine"
if (-not (Test-Path ".venv")) { python -m venv .venv }
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --quiet --upgrade pip
& $py -m pip install --quiet -r requirements-dev.txt
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env"; Write-Host "Created engine\.env" }
Pop-Location

# --- dashboard ---------------------------------------------------------------
Step "Setting up dashboard (npm deps)"
Push-Location "$root\dashboard"
npm install
if (-not (Test-Path ".env.local")) { Copy-Item ".env.example" ".env.local"; Write-Host "Created dashboard\.env.local" }
Pop-Location

Step "Setup complete"
Write-Host "Next:" -ForegroundColor Green
Write-Host "  .\scripts\verify.ps1   # run all linters + tests + build"
Write-Host "  .\scripts\dev.ps1      # launch engine + dashboard"
Write-Host ""
Write-Host "For live capture/control: install Npcap (+ WinDivert for throttle/block)"
Write-Host "and run the engine from an Administrator terminal."
