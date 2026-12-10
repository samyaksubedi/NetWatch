<#
.SYNOPSIS
  Run every quality gate: ruff + pytest (engine), eslint + build (dashboard).
.DESCRIPTION
  Exits non-zero if any gate fails, so it doubles as a CI command. Assumes
  setup.ps1 has been run (venv + node_modules present).
.EXAMPLE
  .\scripts\verify.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$failed = @()

function Gate($name, $block) {
    Write-Host "`n==> $name" -ForegroundColor Cyan
    try { & $block; if ($LASTEXITCODE -ne 0) { $script:failed += $name } }
    catch { $script:failed += $name; Write-Host $_.Exception.Message -ForegroundColor Red }
}

$py = "$root\engine\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "engine venv missing - run .\scripts\setup.ps1 first." }

Gate "engine: ruff"   { Push-Location "$root\engine"; & $py -m ruff check app tests; Pop-Location }
Gate "engine: pytest" { Push-Location "$root\engine"; & $py -m pytest -q; Pop-Location }
Gate "dashboard: eslint" { Push-Location "$root\dashboard"; npm run lint; Pop-Location }
Gate "dashboard: build"  { Push-Location "$root\dashboard"; npm run build; Pop-Location }

Write-Host ""
if ($failed.Count -eq 0) {
    Write-Host "ALL GATES PASSED" -ForegroundColor Green
    exit 0
} else {
    Write-Host ("FAILED: {0}" -f ($failed -join ", ")) -ForegroundColor Red
    exit 1
}
