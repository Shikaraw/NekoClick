@echo off
cd /d "%~dp0"
echo Starting NekoClick ...
python main.py
if errorlevel 1 (
    echo.
    echo Failed to start! Make sure Python is installed and run:
    echo   pip install pyautogui
    pause
)
