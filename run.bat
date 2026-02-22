@echo off
:: 콘솔 창 없이 실행 (pythonw)
set "BASE_DIR=%~dp0"
"%BASE_DIR%venv\Scripts\pythonw.exe" "%BASE_DIR%main.py"
