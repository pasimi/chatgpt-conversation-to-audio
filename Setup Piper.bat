@echo off
setlocal
pushd "%~dp0" || exit /b 1

where uv >nul 2>&1
if errorlevel 1 (
    echo Install uv from https://docs.astral.sh/uv/getting-started/installation/ and reopen this script.
    goto failed
)

if not exist ".piper-venv\Scripts\python.exe" (
    uv venv --python 3.12 .piper-venv || goto failed
)
uv pip install --python ".piper-venv\Scripts\python.exe" -r piper-requirements.txt || goto failed
".piper-venv\Scripts\python.exe" -B -m piper_tts.download_voices --data-dir .piper-voices en_US-hfc_female-medium en_US-hfc_male-medium || goto failed

echo Setup complete. Double-click Start Piper.bat to open the app.
popd
exit /b 0

:failed
echo Piper setup did not complete. Check the error above and run Setup Piper.bat again.
popd
pause
exit /b 1
