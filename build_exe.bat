@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.11 -m pip install -r requirements.txt pyinstaller
py -3.11 -m PyInstaller --noconfirm --clean --windowed --name KosaAutoMarket --collect-all PySide6 main.py
if errorlevel 1 (echo Budowanie EXE nie powiodlo sie. & pause & exit /b 1)
echo Gotowe: dist\KosaAutoMarket\KosaAutoMarket.exe
pause
