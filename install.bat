@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.11 -m pip install --upgrade pip
py -3.11 -m pip install -r requirements.txt
if errorlevel 1 (echo Instalacja nie powiodla sie. Sprawdz Python 3.11+ & pause & exit /b 1)
echo Gotowe. Uruchom start.bat
pause
