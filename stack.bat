@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\stack.ps1" %*
exit /b %errorlevel%
