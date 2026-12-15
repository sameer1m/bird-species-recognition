@echo off
cd /d "%~dp0"
set HF_HUB_OFFLINE=1
echo Starting BIRD VISION AI Server at http://127.0.0.1:8000 ...
echo Please wait ~15-20 seconds for EfficientNet-B2 and BioCLIP models to load.
start "" cmd /c "timeout /t 15 /nobreak >nul && start http://127.0.0.1:8000"
.\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
