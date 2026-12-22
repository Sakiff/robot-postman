@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-robot-postman.ps1" %*
exit /b %errorlevel%
