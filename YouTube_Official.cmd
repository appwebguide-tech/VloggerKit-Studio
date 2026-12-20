@echo off
setlocal
:menu
echo 1 Open official YouTube Studio
echo 2 Open official OBS download
echo 3 Install OBS via WinGet
echo 4 Exit
choice /C 1234 /M "Choose"
if errorlevel 4 exit /b 0
if errorlevel 3 goto install
if errorlevel 2 (start "" "https://obsproject.com/download" & exit /b 0)
start "" "https://studio.youtube.com/"
exit /b 0
:install
where winget >nul 2>&1 || (start "" "https://obsproject.com/download" & exit /b 1)
winget install --id OBSProject.OBSStudio --exact --source winget
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
