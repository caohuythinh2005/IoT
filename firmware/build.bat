@echo off
setlocal
if /i "%~1"=="--help" goto help
if /i "%~1"=="help" goto help
if "%~1"=="/?" goto help
set "taskTarget=%~1"
if not defined taskTarget set "taskTarget=test"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\build.ps1" -Target "%taskTarget%"
exit /b %errorlevel%

:help
echo Usage: build.bat [test^|firmware^|pipeline^|flash^|monitor^|smoke]
echo Default: test - build the portable core for the PC and run the unit tests.
echo flash/monitor use the serial port in %%PORT%%, or the one PlatformIO detects.
exit /b 0
