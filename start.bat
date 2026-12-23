@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title EECO-Postline
if exist "%~dp0EECO-Postline.exe" (
    "%~dp0EECO-Postline.exe"
) else (
    if exist "%~dp0.venv\Scripts\python.exe" (
        "%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0launcher.py"
    ) else (
        echo 未找到运行程序。请先完整解压运行包，再双击 start.bat。
        pause
        exit /b 1
    )
)
if errorlevel 1 (
    echo.
    echo 启动失败，请查看上方提示。
    pause
    exit /b 1
)
endlocal
