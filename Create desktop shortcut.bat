@echo off
rem Puts a shortcut with the app icon on the Desktop (see tools\create_shortcut.ps1).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File tools\create_shortcut.ps1
pause
