@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo Khong tim thay .venv\Scripts\python.exe. Hay kich hoat moi truong Python da cai PaddleOCR.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m streamlit run applications\ocr_web_app\app.py
