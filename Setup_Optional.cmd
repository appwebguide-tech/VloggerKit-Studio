@echo off
cd /d "%~dp0"
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
 py -3 launcher.py setup %*
) else (
 python launcher.py setup %*
)
set "SETUP_RC=%ERRORLEVEL%"
if not "%~1"=="--auto" pause
exit /b %SETUP_RC%
