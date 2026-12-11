@echo off
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
if not exist foodcrew.db python import_excel.py
start "" http://localhost:3000
python app.py
pause
