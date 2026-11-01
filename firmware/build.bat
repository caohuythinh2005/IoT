@echo off
setlocal
if /i "%~1"=="--help" goto help
if /i "%~1"=="help" goto help
if "%~1"=="/?" goto help
set "taskTarget=%~1"
if not defined taskTarget set "taskTarget=host"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\build.ps1" -Target "%taskTarget%"
exit /b %errorlevel%

:help
echo Usage: build.bat [host^|test^|firmware^|pipeline^|demo]
echo Default: host - configure and build the PC simulator with CMake.
exit /b 0
