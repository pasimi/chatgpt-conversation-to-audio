@echo off
setlocal
set "PIPER_PYTHON=%~dp0.piper-venv\Scripts\python.exe"

if exist "%PIPER_PYTHON%" (
    "%PIPER_PYTHON%" -B "%~dp0start_piper.py"
) else (
    py -B "%~dp0start_piper.py"
)

if errorlevel 1 pause
