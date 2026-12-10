@echo off
setlocal
set "PIPER_PYTHON=%~dp0.piper-venv\Scripts\python.exe"

if not exist "%PIPER_PYTHON%" (
    echo Piper's Python environment was not found. Run Setup Piper.bat first.
    pause
    exit /b 1
)

"%PIPER_PYTHON%" -B "%~dp0piper_app.py" --open-browser
if errorlevel 1 pause
