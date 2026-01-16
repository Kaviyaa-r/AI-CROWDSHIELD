@echo off
echo ==========================================
echo   🚀 AI CrowdShield Quickstart 🛡️
echo ==========================================

:: Activate Virtual Environment
if exist ".venv\Scripts\activate.bat" (
    echo [1/3] Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment (.venv) not found!
    echo Please ensure you are in the project root directory.
    pause
    exit /b
)

:: Install core requirements if missing
echo [2/3] Checking dependencies...
pip install streamlit fastapi uvicorn ultralytics python-multipart opencv-python pandas altair requests

:: Start Services
echo [3/3] Launching AI CrowdShield Services...

:: Start API in a new window
echo Launching AI Detection API in background terminal...
start "AI Detection API" cmd /k "uvicorn api.main:app --host 0.0.0.0 --port 8000"

:: Start Streamlit
echo Launching Dashboard...
streamlit run app.py

echo ==========================================
echo   ✅ System initialization complete!
echo ==========================================
pause
