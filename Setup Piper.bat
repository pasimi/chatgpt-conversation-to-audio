@echo off
setlocal
pushd "%~dp0" || exit /b 1

py --version >nul 2>&1
if errorlevel 1 (
    where uv >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.12 with the Windows py launcher. See README.md.
        goto failed
    )
    uv run --no-project --python 3.12 python -B setup_piper.py || goto failed
) else (
    py -B setup_piper.py || goto failed
)
popd
exit /b 0

:failed
echo Piper setup did not complete. Check the error above and run Setup Piper.bat again.
popd
pause
exit /b 1
