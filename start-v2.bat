@echo off
cd /d "%~dp0"
set STUDIO_LOCAL=1
if not exist ".venv\Scripts\python.exe" (
 echo Extract this update beside your existing .venv directory.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
pause
