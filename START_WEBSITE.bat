@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt
py web_app.py
pause
