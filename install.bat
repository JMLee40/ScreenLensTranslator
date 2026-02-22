@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo  ScreenLens - Install Script
echo ============================================================
echo.

set "BASE_DIR=%~dp0"
set "BASE_DIR=%BASE_DIR:~0,-1%"
set "VENV_DIR=%BASE_DIR%\venv"
set "PYTHON=%VENV_DIR%\Scripts\python.exe"
set "PIP=%VENV_DIR%\Scripts\pip.exe"

:: 1. Check Python
echo [1/5] Checking Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed.
    echo         Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=*" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
echo        Found: %PY_VER%

:: 2. Create virtual environment
if exist "%VENV_DIR%\Scripts\python.exe" (
    echo [2/5] Virtual environment already exists. Skipping.
) else (
    echo [2/5] Creating virtual environment...
    python -m venv "%VENV_DIR%"
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo        Done: %VENV_DIR%
)

:: 3. Upgrade pip
echo [3/5] Upgrading pip...
"%PYTHON%" -m pip install --upgrade pip --quiet
echo        Done.

:: 4. Install PyTorch (CUDA 12.8 Nightly - Blackwell GPU support)
echo [4/5] Checking PyTorch...
"%PYTHON%" -c "import torch; print('       PyTorch ' + torch.__version__ + ' already installed')" 2>nul
if %errorlevel% neq 0 (
    echo        PyTorch not found. Installing CUDA 12.8 Nightly...
    echo        (RTX 4000 series or older: see comments in this file for alternative)
    echo.
    echo        Downloading ~2.5GB, this may take a while...
    "%PIP%" install torch --pre --index-url https://download.pytorch.org/whl/nightly/cu128
    if %errorlevel% neq 0 (
        echo.
        echo [WARNING] CUDA 12.8 Nightly install failed.
        echo           For RTX 3000/4000 (CUDA 12.1), run manually:
        echo           %VENV_DIR%\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
        pause
        exit /b 1
    )
) else (
    echo        Already installed. Skipping.
)

:: 5. Install remaining packages
echo [5/5] Installing required packages...
"%PIP%" install -r "%BASE_DIR%\requirements.txt" --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Package installation failed.
    pause
    exit /b 1
)
echo        Done.

:: Create shortcuts
echo.
echo ── Shortcuts ────────────────────────────────────────────────
set /p SHORTCUT="Create desktop / start menu shortcuts? (y/N): "
if /i "%SHORTCUT%"=="y" (
    powershell -ExecutionPolicy Bypass -File "%BASE_DIR%\setup_shortcut.ps1"
)

:: Done
echo.
echo ============================================================
echo  Installation complete!
echo ============================================================
echo.
echo  How to run:
echo    Option 1: Double-click the ScreenLens shortcut on the desktop
echo    Option 2: Run run.bat
echo    Option 3: %VENV_DIR%\Scripts\pythonw.exe "%BASE_DIR%\main.py"
echo.
echo  Note: The AI model will be downloaded on first launch (~8GB).
echo        Subsequent launches load in 30-60 seconds.
echo.
pause
