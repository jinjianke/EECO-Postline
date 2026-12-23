@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo 请先准备项目的 Python 虚拟环境，详见 DEPLOYMENT.md。
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -X utf8 build_package.py
if errorlevel 1 (
    echo 打包失败，请查看上方提示。
    pause
    exit /b 1
)
echo 打包完成，文件位于 release 文件夹。
pause
