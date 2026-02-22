@echo off
echo Clearing Windows icon cache...

:: Stop Explorer
taskkill /f /im explorer.exe >nul 2>&1

:: Delete icon cache files
del /f /q "%localappdata%\Microsoft\Windows\Explorer\iconcache*" >nul 2>&1
del /f /q "%localappdata%\Microsoft\Windows\Explorer\thumbcache*" >nul 2>&1

:: Recreate desktop shortcut with new icon
set "BASE_DIR=%~dp0"
powershell -ExecutionPolicy Bypass -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\ScreenLens.lnk'); $s.TargetPath='%BASE_DIR%venv\Scripts\pythonw.exe'; $s.Arguments='\""%BASE_DIR%main.py\"'; $s.WorkingDirectory='%BASE_DIR%'; $s.IconLocation='%BASE_DIR%assets\icon.ico'; $s.Save()"

:: Restart Explorer
start explorer.exe

echo Done. Icon cache cleared and shortcut recreated.
timeout /t 2 >nul
