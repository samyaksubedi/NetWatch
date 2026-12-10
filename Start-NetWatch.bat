@echo off
REM Double-click to launch NetWatch (engine + dashboard, as Administrator).
REM Delegates to scripts\launch.ps1, which handles the UAC elevation prompt.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch.ps1"
