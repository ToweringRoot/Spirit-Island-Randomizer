@echo off
setlocal
title Spirit Island Randomizer
cd /d "%~dp0"

rem ---------------------------------------------------------------------------
rem  Spirit Island Randomizer - the only file you need in here.
rem  Takes the built exe if there is one, otherwise the Python sources.
rem  Deliberately without bracket blocks: inside them cmd.exe expands every
rem  variable already while reading the line. That falsifies exit codes and can
rem  tear lines apart. Jump labels are uglier, but reliable.
rem ---------------------------------------------------------------------------

set "EXE=dist\SpiritIslandRandomizer\SpiritIslandRandomizer.exe"
if not exist "%EXE%" goto source
start "" "%EXE%"
exit /b 0

:source
if exist "app\main.py" goto find_python
echo.
echo   app\main.py was not found.
echo   This file belongs in the main folder of the app, next to app\ and data\.
echo   Current folder: %CD%
echo.
pause
exit /b 1

:find_python
set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto run
where python >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto run
echo.
echo   Python 3 was not found.
echo.
echo   Download: https://www.python.org/downloads/
echo   During setup, be sure to tick "Add python.exe to PATH".
echo.
pause
exit /b 1

:run
rem  No upfront check for PySide6: that would load all of Qt in a process of
rem  its own and plainly double the start time. If the library is missing,
rem  main.py says so itself with exit code 3.
%PY% "app\main.py"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
if "%RC%"=="3" goto no_qt
goto error

:no_qt
rem  Maybe the other Python launcher already ships PySide6.
if "%PY%"=="python" goto ask
where python >nul 2>nul
if errorlevel 1 goto ask
set "PY=python"
%PY% "app\main.py"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
if not "%RC%"=="3" goto error

:ask
echo.
echo   The UI library PySide6 is missing.
echo   Install it now?  Y = yes, N = no
echo.
choice /c YN /n >nul
if errorlevel 2 exit /b 1
echo.
echo   PySide6 is being downloaded, this takes a minute or two
echo.
%PY% -m pip install PySide6
if errorlevel 1 goto pip_failed
%PY% "app\main.py"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
goto error

:pip_failed
echo.
echo   That did not work - the message from pip is above.
echo.
pause
exit /b 1

:error
echo.
echo   The app exited with an error. See the message above.
echo   Exit code: %RC%
echo.
pause
exit /b 1
