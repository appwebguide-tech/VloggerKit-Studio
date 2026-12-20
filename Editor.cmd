@echo off
cd /d "%~dp0"
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
 py -3 launcher.py editor
) else (
 python launcher.py editor
)
if errorlevel 1 pause
