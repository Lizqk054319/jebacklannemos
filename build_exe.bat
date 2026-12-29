@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "TESS=%ProgramFiles%\Tesseract-OCR"
set "TESS_EXE=%TESS%\tesseract.exe"

if not exist "%TESS_EXE%" (
    for /f "delims=" %%i in ('where tesseract 2^>nul') do (
        set "TESS_EXE=%%i"
        set "TESS=%%~dpi"
        goto :tesseract_found
    )
)
:tesseract_found
if not exist "%TESS_EXE%" (
    echo Nie znaleziono Tesseract OCR.
    echo Zainstaluj Tesseract z jezykami ENG i POL, a nastepnie uruchom ten skrypt ponownie.
    pause
    exit /b 1
)

"%TESS_EXE%" --list-langs | findstr /x "eng" >nul
if errorlevel 1 (echo Brak jezyka ENG w Tesseract. & pause & exit /b 1)
"%TESS_EXE%" --list-langs | findstr /x "pol" >nul
if errorlevel 1 (echo Brak jezyka POL w Tesseract. & pause & exit /b 1)

py -3.11 -m pip install --upgrade pip
py -3.11 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (echo Instalacja zaleznosci nie powiodla sie. & pause & exit /b 1)

py -3.11 -m py_compile main.py market_core.py market_capture.py market_vision.py market_enchants.py market_navigation.py market_grid.py market_cards.py market_purchase.py market_purchase_flow.py market_inventory.py market_start.py market_history.py market_config.py market_onboarding.py market_npc.py
if errorlevel 1 (echo Kontrola skladni nie powiodla sie. & pause & exit /b 1)

py -3.11 -m unittest discover -s tests -v
if errorlevel 1 (echo Testy nie przeszly. EXE nie zostanie zbudowane. & pause & exit /b 1)

py -3.11 -m PyInstaller --noconfirm --clean --windowed --name KosaAutoMarket --collect-all PySide6 --collect-all mss --collect-all pytesseract --collect-all pyautogui --hidden-import market_grid --hidden-import market_cards --hidden-import market_purchase --hidden-import market_inventory --hidden-import market_start --hidden-import market_history --hidden-import market_config --hidden-import market_onboarding --hidden-import market_purchase_flow --hidden-import market_npc --add-data "%TESS%;Tesseract-OCR" main.py
if errorlevel 1 (echo Budowanie EXE nie powiodlo sie. & pause & exit /b 1)

> "dist\KosaAutoMarket\START-HERE.txt" echo KOSA AUTOMARKET
>> "dist\KosaAutoMarket\START-HERE.txt" echo 1. Run KosaAutoMarket.exe.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 2. Open the LIFESTEALPVP market in Roblox.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 3. Approve local screen capture when prompted.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 4. Open the LIFESTEALPVP market before launching the app. After screen-capture consent, full diagnostics start automatically; use the Scanner tab to retry if needed.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 5. Add filters after diagnostics pass, then press START SCAN on Overview.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 6. Auto-buy is opt-in and OFF by default.
>> "dist\KosaAutoMarket\START-HERE.txt" echo 7. Calibrate the NPC point from a screenshot in Settings and enable automatic NPC return. The app clicks once and requires two market-positive captures.

if not exist "dist\KosaAutoMarket\KosaAutoMarket.exe" (echo EXE nie zostal znaleziony po budowaniu. & pause & exit /b 1)
echo Gotowe: dist\KosaAutoMarket\KosaAutoMarket.exe
echo Folder zawiera tez Tesseract OCR i START-HERE.txt. Spakuj caly folder, nie sam plik EXE.
pause
