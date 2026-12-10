@echo off
REM Double-click to launch NetWatch headless (engine + dashboard, as Administrator).
REM launch.ps1 handles the UAC prompt and runs everything hidden.
start "" /b powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0scripts\launch.ps1"
exit
