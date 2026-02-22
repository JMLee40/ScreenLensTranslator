# ScreenLens - Desktop shortcut installer
# Run from PowerShell: .\setup_shortcut.ps1

$BaseDir    = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonW    = Join-Path $BaseDir "venv\Scripts\pythonw.exe"
$MainScript = Join-Path $BaseDir "main.py"
$IconPath   = Join-Path $BaseDir "assets\icon.ico"

# Generate icon if missing
if (-not (Test-Path $IconPath)) {
    Write-Host "Generating icon..."
    & (Join-Path $BaseDir "venv\Scripts\python.exe") (Join-Path $BaseDir "assets\make_icon.py")
}

# Desktop shortcut
$DesktopPath  = [System.Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $DesktopPath "ScreenLens.lnk"

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath       = $PythonW
$Shortcut.Arguments        = "`"$MainScript`""
$Shortcut.WorkingDirectory = $BaseDir
$Shortcut.IconLocation     = $IconPath
$Shortcut.Description      = "Screen real-time translation overlay (ScreenLens)"
$Shortcut.Save()
Write-Host "Desktop shortcut created: $ShortcutPath"

# Start menu shortcut
$StartMenuDir  = Join-Path ([System.Environment]::GetFolderPath("StartMenu")) "Programs"
$StartShortcut = Join-Path $StartMenuDir "ScreenLens.lnk"

$Shortcut2 = $WshShell.CreateShortcut($StartShortcut)
$Shortcut2.TargetPath       = $PythonW
$Shortcut2.Arguments        = "`"$MainScript`""
$Shortcut2.WorkingDirectory = $BaseDir
$Shortcut2.IconLocation     = $IconPath
$Shortcut2.Description      = "Screen real-time translation overlay (ScreenLens)"
$Shortcut2.Save()
Write-Host "Start menu shortcut created: $StartShortcut"

# Optional: run at Windows startup
$AutoStart = Read-Host "`nRun ScreenLens automatically at Windows startup? (y/N)"
if ($AutoStart -eq "y" -or $AutoStart -eq "Y") {
    $StartupDir      = [System.Environment]::GetFolderPath("Startup")
    $StartupShortcut = Join-Path $StartupDir "ScreenLens.lnk"
    $Shortcut3 = $WshShell.CreateShortcut($StartupShortcut)
    $Shortcut3.TargetPath       = $PythonW
    $Shortcut3.Arguments        = "`"$MainScript`""
    $Shortcut3.WorkingDirectory = $BaseDir
    $Shortcut3.IconLocation     = $IconPath
    $Shortcut3.Save()
    Write-Host "Startup entry created: $StartupShortcut"
} else {
    Write-Host "Startup entry skipped."
}

Write-Host ""
Write-Host "Done! Double-click the ScreenLens icon on your desktop to launch."
Write-Host "(First launch downloads the AI model and may take 30-60 seconds to load)"
