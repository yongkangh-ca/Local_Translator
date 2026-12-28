@echo off
rem Runs every automatic test (see tests\run_tests.py).
rem uv picks the right Python and packages from pyproject.toml and uv.lock.
cd /d "%~dp0"
uv run python tests\run_tests.py
pause
