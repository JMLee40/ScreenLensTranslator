@echo off
set "BASE_DIR=%~dp0"
powershell -ExecutionPolicy Bypass -File "%BASE_DIR%setup_shortcut.ps1"
pause
