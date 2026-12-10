<#
.SYNOPSIS
  Create "NetWatch" and "Stop NetWatch" shortcuts on your Desktop.
.DESCRIPTION
  "NetWatch" launches the headless engine + dashboard as Administrator (one
  click, no terminal windows, opens the browser). "Stop NetWatch" shuts it down.
  Both carry the run-as-admin flag and run hidden. Re-run anytime to refresh.
.EXAMPLE
  .\scripts\Install-Shortcut.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$desktop = [Environment]::GetFolderPath("Desktop")
$powershell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$ws = New-Object -ComObject WScript.Shell

function New-NetWatchShortcut([string]$name, [string]$script, [string]$icon, [string]$desc) {
    $lnkPath = Join-Path $desktop "$name.lnk"
    $lnk = $ws.CreateShortcut($lnkPath)
    $lnk.TargetPath = $powershell
    $lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = $icon
    $lnk.Description = $desc
    $lnk.WindowStyle = 7   # minimized (the PS window is hidden anyway)
    $lnk.Save()
    # Flip the 'Run as administrator' bit (byte 0x15, flag 0x20).
    $bytes = [IO.File]::ReadAllBytes($lnkPath)
    $bytes[0x15] = $bytes[0x15] -bor 0x20
    [IO.File]::WriteAllBytes($lnkPath, $bytes)
    Write-Host "Created: $lnkPath" -ForegroundColor Green
}

New-NetWatchShortcut "NetWatch" (Join-Path $root "scripts\launch.ps1") `
    "$env:SystemRoot\System32\shell32.dll,18" "Launch NetWatch (engine + dashboard) as Administrator"
New-NetWatchShortcut "Stop NetWatch" (Join-Path $root "scripts\Stop-NetWatch.ps1") `
    "$env:SystemRoot\System32\shell32.dll,27" "Stop a running NetWatch"

Write-Host "`nDouble-click 'NetWatch' on your Desktop to start, 'Stop NetWatch' to stop." -ForegroundColor Cyan
