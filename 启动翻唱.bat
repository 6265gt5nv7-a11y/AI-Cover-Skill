@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "WEB=.venv-web\Scripts\python.exe"
if exist "%WEB%" goto check
echo 欢迎使用声屿翻唱工作室。第一次打开需要安装网页组件，约几十 MB。
echo 文件保存在本文件夹的 .venv-web 中，不会修改系统 Python。
choice /C YN /M "现在联网安装网页组件吗？ Y = 安装 / N = 退出"
if errorlevel 2 exit /b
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
echo 请先安装 Python 3.11，安装时勾选 Add Python to PATH，然后重新双击启动。
echo 可在终端输入 winget install Python.Python.3.11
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
echo 正在打开声屿工作室，请在使用期间保持此窗口开启。
echo 如果浏览器没有自动打开，请访问 http://127.0.0.1:7865/
"%WEB%" -B scripts\studio.py --open
if errorlevel 1 goto failed
exit /b
:failed
echo 启动失败。请查看上方提示，确认网络和安装目录。若已经启动，可直接打开网页。
pause
exit /b 1
