@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo Khong tim thay moi truong .venv. Thu dung Python 3.12 da cai tren may...
  py -3.12 -m streamlit run applications\ocr_web_app\app.py
  if errorlevel 1 (
    echo Khong chay duoc app. Hay tao lai .venv va cai requirements theo README.
    pause
    exit /b 1
  )
) else (
  .venv\Scripts\python.exe -m streamlit run applications\ocr_web_app\app.py
)
