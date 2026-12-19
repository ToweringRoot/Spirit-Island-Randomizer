@echo off
setlocal
title Spirit Island Randomizer - extract portraits
cd /d "%~dp0.."

rem  Pulls the round spirit and aspect portraits out of the installed game.
rem  Optional: pass the game folder as an argument.
rem  No bracket blocks - see Start.bat.

where py >nul 2>nul
if errorlevel 1 goto plain_python
set "PY=py -3"
goto check

:plain_python
set "PY=python"

:check
%PY% -c "import UnityPy" >nul 2>nul
if not errorlevel 1 goto extract
echo.
echo   Installing UnityPy
echo.
%PY% -m pip install UnityPy
if errorlevel 1 goto pip_failed

:extract
%PY% "_dev\extract_unity.py" %1
echo.
pause
exit /b 0

:pip_failed
echo.
echo   UnityPy could not be installed - see the message above.
echo.
pause
exit /b 1
