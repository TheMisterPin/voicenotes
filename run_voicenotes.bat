@echo off
setlocal
set "PY=%~dp0.venv\Scripts\python.exe"

if not exist "%PY%" goto missing

pushd "%~dp0"
"%PY%" "%~dp0voicenotes_app.py"
if errorlevel 1 (
	echo The app exited with an error. Output above should indicate the problem.
	pause
)
popd
goto :eof

:missing
echo Virtual environment python not found at %PY%.
echo Please create the venv first (python -m venv .venv) and install requirements.
pause
