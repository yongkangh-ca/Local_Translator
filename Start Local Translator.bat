@echo off
rem Opens the Local Translator window.
rem uv installs what is missing; the first time this takes a few minutes.
rem "--inexact" keeps the extra packages for the tests, if they are installed.
cd /d "%~dp0"
uv sync --quiet --no-dev --inexact
if errorlevel 1 (
    echo The app could not be set up. Check that uv is installed and that the internet works,
    echo then try again. How to install uv: https://docs.astral.sh/uv/
    pause
    exit /b 1
)
rem pythonw.exe runs the app without a black console window
start "" ".venv\Scripts\pythonw.exe" app.py
