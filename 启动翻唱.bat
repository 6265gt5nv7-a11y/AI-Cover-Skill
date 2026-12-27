@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "WEB=.venv-web\Scripts\python.exe"
if exist "%WEB%" goto check
type "web\setup.txt"
choice /C YN /M "Install now?"
if errorlevel 3 goto failed
if errorlevel 2 exit /b 0
if not errorlevel 1 goto failed
echo Preparing Python environment...
py -3.11 -V >nul 2>&1
if not errorlevel 1 (
  py -3.11 -m venv .venv-web
  goto check
)
python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python -m venv .venv-web
  goto check
)
echo Please install Python 3.11, select "Add Python to PATH", then start again.
echo You can also run: winget install Python.Python.3.11
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1
:check
if not exist "%WEB%" goto failed
"%WEB%" -c "import fastapi,uvicorn,pydantic;assert int(pydantic.VERSION.split('.')[0]) >= 2" >nul 2>&1
if errorlevel 1 (
  "%WEB%" -m pip install --disable-pip-version-check -r requirements-web.txt
  if errorlevel 1 goto failed
)
echo Starting studio. Keep this window open.
"%WEB%" -B scripts\studio.py --open
if errorlevel 1 goto failed
exit /b
:failed
echo Startup failed. Please check the messages above.
pause
exit /b 1
