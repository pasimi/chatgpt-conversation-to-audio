@echo off
setlocal
set "KOKORO_HOME=C:\Repositories\tts"
set "KOKORO_PYTHON=%KOKORO_HOME%\.venv\Scripts\python.exe"

if not exist "%KOKORO_PYTHON%" (
    echo Kokoro's Python environment was not found at "%KOKORO_PYTHON%".
    pause
    exit /b 1
)

"%KOKORO_PYTHON%" -B "%~dp0kokoro_app.py" --models "%KOKORO_HOME%\models" --open-browser
if errorlevel 1 pause
