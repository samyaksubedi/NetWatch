<#
.SYNOPSIS
  Create a "NetWatch" shortcut on your Desktop that launches engine + dashboard
  as Administrator with one click.
.DESCRIPTION
  The shortcut runs scripts\launch.ps1 and carries the "run as administrator"
  flag, so clicking it prompts UAC and then starts everything. Re-run to refresh.
.EXAMPLE
  .\scripts\Install-Shortcut.ps1
#>
[CmdletBinding()]
param(
    [string]$Name = "NetWatch"
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$launch = Join-Path $root "scripts\launch.ps1"
$desktop = [Environment]::GetFolderPath("Desktop")
$lnkPath = Join-Path $desktop "$Name.lnk"

$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut($lnkPath)
$lnk.TargetPath = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$launch`""
$lnk.WorkingDirectory = $root
$lnk.IconLocation = "$env:SystemRoot\System32\shell32.dll,18"
$lnk.Description = "Launch NetWatch (engine + dashboard) as Administrator"
$lnk.Save()

# Flip the 'Run as administrator' bit (byte 0x15, flag 0x20) in the .lnk.
$bytes = [IO.File]::ReadAllBytes($lnkPath)
$bytes[0x15] = $bytes[0x15] -bor 0x20
[IO.File]::WriteAllBytes($lnkPath, $bytes)

Write-Host "Created shortcut: $lnkPath" -ForegroundColor Green
Write-Host "Double-click 'NetWatch' on your Desktop to start everything." -ForegroundColor Cyan
