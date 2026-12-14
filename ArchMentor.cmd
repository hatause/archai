@echo off
cd /d "%~dp0"
uv run --no-project open_site.py
if errorlevel 1 pause
