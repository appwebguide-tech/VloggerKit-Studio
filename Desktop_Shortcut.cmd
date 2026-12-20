@echo off
set "STUDIO_PATH=%~dp0"
powershell.exe -NoProfile -Command "$s = New-Object -ComObject WScript.Shell; $link = $s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'VloggerKit Studio.lnk')); $link.TargetPath = (Join-Path $env:STUDIO_PATH 'Start_VloggerKit.cmd'); $link.WorkingDirectory = $env:STUDIO_PATH; $link.Save()"
if errorlevel 1 pause
