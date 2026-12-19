@echo off
REM Builds dist\Skydive.exe on a Windows PC with Python 3.12 installed.
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller
.venv\Scripts\python -m PyInstaller --noconsole --onefile --name Skydive ^
  --hidden-import openai --hidden-import anthropic ^
  --collect-all openai --collect-all anthropic gui.py
echo.
echo Done: dist\Skydive.exe
pause
