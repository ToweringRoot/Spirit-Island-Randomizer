@echo off
setlocal
title Spirit Island Randomizer - fetch icons
cd /d "%~dp0.."

rem  Older route: fetches spirit and adversary images from the open
rem  Tabletop Simulator mod into data\icons\. Existing files are kept.
rem  The newer and better source is _dev\extract_unity.bat - the game itself.

where py >nul 2>nul
if errorlevel 1 goto plain_python
set "PY=py -3"
goto run

:plain_python
where python >nul 2>nul
if errorlevel 1 goto no_python
set "PY=python"

:run
echo.
echo   Fetching images for spirits and adversaries into data\icons\.
echo   Existing files are left untouched.
echo.
%PY% "_dev\fetch_icons.py"
echo.
pause
exit /b 0

:no_python
echo.
echo   Python 3 was not found.
echo   Download: https://www.python.org/downloads/
echo.
pause
exit /b 1
