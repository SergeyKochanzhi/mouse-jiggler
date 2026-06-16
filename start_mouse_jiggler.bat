@echo off
setlocal

cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
set "SCRIPT=%~dp0mouse_jiggler.py"
set "ARGS=-i 60"

if exist "%PYTHON%" (
    start "Mouse Jiggler" /min "%PYTHON%" "%SCRIPT%" %ARGS%
) else if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "Mouse Jiggler" /min "%~dp0.venv\Scripts\pythonw.exe" "%SCRIPT%" %ARGS%
) else (
    start "Mouse Jiggler" /min py "%SCRIPT%" %ARGS%
)

endlocal
