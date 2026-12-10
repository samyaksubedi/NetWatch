<#
.SYNOPSIS
  Stop a headless NetWatch started by launch.ps1 (engine + dashboard + children).
.DESCRIPTION
  Reads the PID file written by launch.ps1 and kills each process tree.
  Self-elevates because the engine runs as Administrator.
#>
[CmdletBinding()]
param()
$ErrorActionPreference = "SilentlyContinue"

$principal = New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -Verb RunAs -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
        "-File", "`"$PSCommandPath`""
    )
    exit
}

$pidFile = Join-Path (Join-Path $env:LOCALAPPDATA "NetWatch") "pids.json"
$shell = New-Object -ComObject WScript.Shell

if (-not (Test-Path $pidFile)) {
    $shell.Popup("NetWatch doesn't appear to be running.", 0, "NetWatch", 0x40) | Out-Null
    exit 0
}

$info = Get-Content $pidFile -Raw | ConvertFrom-Json
foreach ($procId in @($info.engine, $info.dashboard)) {
    if ($procId) { & taskkill /PID $procId /T /F 2>$null | Out-Null }
}
Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
$shell.Popup("NetWatch stopped.", 0, "NetWatch", 0x40) | Out-Null
