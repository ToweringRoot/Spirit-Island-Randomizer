@echo off
setlocal
title Spirit Island Randomizer - build
cd /d "%~dp0.."

rem  Builds a standalone exe with PyInstaller into dist\.
rem  No bracket blocks - cmd.exe expands variables inside them while reading,
rem  which breaks return values and can tear lines apart.

where py >nul 2>nul
if errorlevel 1 goto plain_python
set "PY=py -3"
goto check

:plain_python
where python >nul 2>nul
if errorlevel 1 goto no_python
set "PY=python"

:check
%PY% -m PyInstaller --version >nul 2>nul
if not errorlevel 1 goto build
echo.
echo   Installing PyInstaller
echo.
%PY% -m pip install pyinstaller
if errorlevel 1 goto pip_failed

:build
%PY% "_dev\build.py"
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

:pip_failed
echo.
echo   PyInstaller could not be installed - see the message above.
echo.
pause
exit /b 1
