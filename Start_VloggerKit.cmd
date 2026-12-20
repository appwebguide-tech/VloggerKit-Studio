@echo off
cd /d "%~dp0"
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
 py -3 launcher.py studio
) else (
 python launcher.py studio
)
if errorlevel 1 pause
