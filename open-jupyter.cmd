@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Project environment missing. See docs\RECREATE.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m jupyterlab --ServerApp.ip=127.0.0.1 --ServerApp.root_dir=. --ServerApp.default_url=/lab/tree/NapaScraper_V4_0.ipynb %*
if errorlevel 1 pause
