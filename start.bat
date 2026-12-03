@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

python main.py
if errorlevel 1 (
    echo.
    echo NekoClick 启动失败。请确认已安装 Python 3.10+ 与依赖：
    echo     python -m pip install -r requirements.txt
    echo.
    pause
)
endlocal
