@echo off
setlocal

cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
set "SCRIPT=%~dp0mouse_jiggler.py"

if exist "%PYTHON%" (
    start "Mouse Jiggler" /min "%PYTHON%" "%SCRIPT%"
) else (
    start "Mouse Jiggler" /min py "%SCRIPT%"
)

endlocal
