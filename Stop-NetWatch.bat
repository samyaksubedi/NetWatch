@echo off
REM Double-click to stop a running headless NetWatch.
start "" /b powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0scripts\Stop-NetWatch.ps1"
exit
