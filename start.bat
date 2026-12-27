@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto launch
py -3.12 -m venv .venv || python -m venv .venv || goto fail
:launch
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
exit /b
:fail
echo Check Python installation and internet access.
pause
