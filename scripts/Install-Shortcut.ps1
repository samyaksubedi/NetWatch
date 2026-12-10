<#
.SYNOPSIS
  Create "NetWatch" and "Stop NetWatch" shortcuts on the Desktop AND in the
  Start menu (so NetWatch is searchable and can be pinned to Start/taskbar).
.DESCRIPTION
  "NetWatch" launches the headless engine + dashboard as Administrator (one
  click, no terminal windows, opens the browser). "Stop NetWatch" shuts it down.
  Both run hidden and carry the run-as-admin flag. Re-run anytime to refresh.
.EXAMPLE
  .\scripts\Install-Shortcut.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$powershell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$ws = New-Object -ComObject WScript.Shell

$desktop = [Environment]::GetFolderPath("Desktop")
$startMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\NetWatch"
New-Item -ItemType Directory -Force -Path $startMenu | Out-Null

function New-NetWatchShortcut([string]$dir, [string]$name, [string]$script, [string]$icon, [string]$desc) {
    $lnkPath = Join-Path $dir "$name.lnk"
    $lnk = $ws.CreateShortcut($lnkPath)
    $lnk.TargetPath = $powershell
    $lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = $icon
    $lnk.Description = $desc
    $lnk.WindowStyle = 7
    $lnk.Save()
    # Flip the 'Run as administrator' bit (byte 0x15, flag 0x20).
    $bytes = [IO.File]::ReadAllBytes($lnkPath)
    $bytes[0x15] = $bytes[0x15] -bor 0x20
    [IO.File]::WriteAllBytes($lnkPath, $bytes)
}

$start = Join-Path $root "scripts\launch.ps1"
$stop = Join-Path $root "scripts\Stop-NetWatch.ps1"
$startIcon = "$env:SystemRoot\System32\shell32.dll,18"
$stopIcon = "$env:SystemRoot\System32\shell32.dll,27"

foreach ($dir in @($desktop, $startMenu)) {
    New-NetWatchShortcut $dir "NetWatch" $start $startIcon "Launch NetWatch (engine + dashboard) as Administrator"
    New-NetWatchShortcut $dir "Stop NetWatch" $stop $stopIcon "Stop a running NetWatch"
}

Write-Host "Created shortcuts on the Desktop and in the Start menu (NetWatch folder)." -ForegroundColor Green
Write-Host "To pin: press Start, type 'NetWatch', right-click it -> Pin to taskbar / Pin to Start." -ForegroundColor Cyan
