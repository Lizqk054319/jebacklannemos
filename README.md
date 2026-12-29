# Kosa AutoMarket

Windows desktop assistant for the visible Roblox LIFESTEALPVP market by Kofi Studios. The game's public Roblox description confirms that the experience includes money, gear and custom enchantments; market-specific controls are based on the player's supplied in-game description and must be validated against a live screen capture. [Official Roblox experience](https://www.roblox.com/games/131361026511376/Lifesteal-PVP).

## Current implementation

- Redesigned dark violet desktop command center: persistent left navigation, high-contrast status pill, START SCAN / STOP controls, live desktop preview, activity log and live KPI cards for detected offers, active filters, saved purchases and comparable price groups. The Item Registry supports adding, editing, duplicating, enabling/disabling, removing and searching watch rules; double-click a rule to edit it. The history workspace supports live text filtering, CSV export and confirmed clearing; price groups show both newest and oldest sample timestamps. The manual purchase ledger supports deleting selected entries and clearing the ledger. The floating overlay can be dragged and remembers its position. Scanner timing settings expose functional Refresh Rate, Action Delay and Restart Delay sliders; Confirm Delay is visibly locked while automated buying is disabled. Account overlay, price history and OCR settings remain separate workspace sections.
- Consent prompt before full-desktop capture; OCR is processed locally. The Windows build bundles Tesseract English and Polish (`eng` + `pol`) language data and points the portable OCR engine at its bundled `tessdata` directory. The app checks both language packs before scanning.
- Conservative automatic market-screen diagnostic using multiple text anchors and exclusions for inventory/chest/selling views.
- START now tries automatic full-screen 9×4 grid detection when no saved grid exists, then re-validates that the current desktop still shows the market and that the saved grid fits the current capture. Manual selection remains a fallback when automatic detection cannot decide.
- Guarded page-refresh loop: detects one red and one green candidate near the bottom of the desktop, asks for confirmation, clicks green then re-detects and clicks red; stops if the pair becomes ambiguous.
- Experimental automatic 9×4 grid detection: it requires the market OCR diagnostic plus a strong repeated pattern of 10 vertical and 5 horizontal boundaries. If confidence is insufficient, it refuses to save coordinates; manual selection remains available. The detector has synthetic-image tests, not validation against a live game screenshot.
- A local diagnostic export saves a full-screen PNG plus OCR word coordinates under `%APPDATA%/KosaAutoMarket/diagnostics`; inspect the image for private information before sharing it.
- The scanner captures the 9×4 grid once per page and OCRs each visible card for its item title and price without moving the mouse. It only hovers a card when a basic item/price filter matches and the selected rule also requires enchantment or repair details. Optional continuous mode can refresh (green → red) after each card pass and repeat; it stops if controls cannot be re-detected.
- Listing parser for item, price, seller, enchantments, repairs and expiry where OCR can read them.
- Filters for item name, maximum price, required enchantments and repair range, exact-name matching, default exclusion of detected colorful/custom names, and optional title-color matching. Color recognition is OCR/image-based and must be validated on the live game UI.
- Floating overlay with manually entered Roblox nickname, balance, purchase count and profit/loss text.
- History search is case-insensitive across item, seller, enchant and price-group columns; CSV export uses UTF-8 with BOM and preserves Polish text/enchantment lists. History clearing is confirmed before deletion.
- Manual purchase history plus comparable-item price summaries (sample count, median, minimum, maximum, newest sample and oldest sample), separated by enchantment/repair/name-color signature. Legacy records without dates remain undated.
- Confirmed LIFESTEALPVP enchant catalogue in `market_enchants.py`: Niepodpalenie, Szybkość, Spowolnienie, Wytrzymałość, Otrucie and Obrażenia krytyczne. These names were supplied by the player. Texture-to-enchant mapping is not claimed until reference screenshots are captured from the game.

## Planned next stages

1. Validate the red/green page-button detector, page-change verification, grid detector and card OCR against real LIFESTEALPVP screenshots and tune them for the user's UI scale.
2. Validate visible listing-card OCR, prices, title colors and tooltip matching against real listing screenshots.
3. Add per-item enchant, custom display-name and name-color matching.
4. Validate the connected opt-in purchase flow on real Roblox screenshots, starting with a low-value item and auto-buy disabled until the visual detectors are proven on the user's display.

## Important limitations

- Automatic 9×4 grid detection remains experimental. It has synthetic-image tests, not validation against a live game screenshot. If it refuses the live screen, use manual calibration as a fallback.
- Page refresh is implemented as a guarded experimental feature, but its colour-based button detection has only synthetic unit-test coverage so far. It must be validated in the actual game before relying on it.
- Visible-card OCR accuracy and title/color parsing still require validation against the actual game UI; unreadable cards are skipped rather than guessed.
- The purchase flow is connected to the scanner behind a separate, default-off auto-buy opt-in. Before opening a listing it requires high-confidence tooltip OCR, exact card/tooltip name and price agreement, a recognized seller and a matching enabled rule. It then performs an independent second tooltip read (same item, price and seller) and a fresh full-screen market/origin check immediately before clicking the listing. It then requires two stable confirmation-dialog captures and a third fresh capture immediately before clicking only the detected green confirmation control. It stops after one transaction. Afterward the user manually opens the inventory and hovers the item tooltip; only two stable exact-name OCR captures add the purchase to the ledger.
- The inventory OCR verifier requires the inventory anchor plus an exact, spatially coherent item-name token sequence on one visual line in two stable captures. The user must manually open inventory and hover the purchased item to expose its name tooltip.
- It uses ordinary visible UI interaction only. It does not inject code, inspect Roblox memory, use hidden RemoteEvents or bypass game protections.
- Nickname, balance and profit/loss are entered by the user; the overlay does not log into Roblox or extract account credentials.
- OCR accuracy depends on UI scale, display resolution and text clarity. Detection must be validated in the actual game before treating it as reliable.

## First use

1. Start Roblox and open the LIFESTEALPVP market NPC screen.
2. Start Kosa AutoMarket and approve screen capture when prompted. The desktop image is processed locally.
3. Add at least one item filter.
4. Click **START SCAN** on the Overview screen. The app first tries to detect the market grid automatically and verifies that the live screen is still the market. If the detector cannot identify the grid, use **ZAZNACZ RĘCZNIE** in Skaner rynku as a fallback.
5. For continuous monitoring, enable the checkbox that refreshes after each 9×4 scan; the app asks for confirmation, then repeats scan → green next-page → red previous-page. Stop if detected positions look wrong. Optional auto-buy is wired behind an explicit opt-in and requires a separate confirmation at every START. It verifies the tooltip (including seller and price), matching filter, and two stable confirmation-dialog captures, then a fresh final capture after Confirm Delay immediately before clicking the green confirmation control. It performs at most one purchase per START session, then asks the user to open the Roblox inventory and verifies the exact item in two captures before recording the purchase. NPC return automation is not implemented.

## Build and tests

GitHub Actions builds the Windows executable and bundles Tesseract OCR plus the Polish `pol.traineddata` language pack. The artifact is named `KosaAutoMarket-Windows`. The build verifies that Tesseract reports both `eng` and `pol` before packaging.

The test suite includes `tests/test_market_config.py` for versioned settings backups, invalid ranges and privacy exclusions, plus `tests/test_market_history.py` for history search and CSV export, including Unicode and legacy records with missing enchantment metadata.

For a local Windows build, install Tesseract with both ENG and POL language packs, then run `build_exe.bat`. The script checks OCR languages, compiles all modules, runs the complete test suite and only then builds the portable folder with bundled Tesseract and `START-HERE.txt`. Share the entire `dist/KosaAutoMarket` folder, not only the EXE.

Run unit tests:
```bash
python -m unittest discover -s tests -v
```


## Pierwsze uruchomienie i pełna diagnostyka rynku

Po zaakceptowaniu lokalnego przechwytywania ekranu aplikacja automatycznie rozpoczyna pełną diagnostykę, jeśli rynek LIFESTEALPVP jest już widoczny. Jeśli rynek nie był otwarty albo OCR nie zadziałał, można ponowić diagnostykę przyciskiem w zakładce Skaner rynku. Program próbuje automatycznie rozpoznać rynek i siatkę 9 × 4, odczytuje widoczne karty, a następnie powoli najeżdża na maksymalnie cztery czytelne oferty. Każdy tooltip jest porównywany z nazwą i ceną odpowiadającej mu karty.

Item Registry oraz START są odblokowywane dopiero po uzyskaniu co najmniej trzech zgodnych odczytów tooltipów i wykryciu pola sprzedawcy w co najmniej jednej próbce. Niepowodzenie, nieczytelny tooltip lub niezgodność nazwy/ceny blokują gotowość. Zmiana rozdzielczości wymaga ponownej diagnostyki. Diagnostyka używa wyłącznie widocznego UI, porusza kursorem, ale nie klika ofert ani nie dokonuje zakupów.

Ta procedura jest nowym etapem automatycznego onboardingu, ale nadal wymaga testu na rzeczywistym rynku Roblox użytkownika. Syntetyczne testy jednostkowe nie potwierdzają jeszcze skuteczności OCR na jego ekranie.


### Kryterium pewności OCR
Wynik tooltipa jest uznawany za potwierdzony tylko wtedy, gdy nazwa i cena zgadzają się z kartą, a średnia pewność OCR wynosi co najmniej 55%. Niższa pewność blokuje zaliczenie diagnostyki.


## Kontynuacja po zakupie — aktualny workflow

Po potwierdzeniu zakupu w dwóch klatkach ekwipunku aplikacja pyta, czy wznowić skanowanie. Aby kontynuować, użytkownik przełącza się do Roblox, ręcznie otwiera rynek u NPC i wraca do aplikacji przez Alt+Tab. Po wybraniu TAK program ponownie sprawdza widoczny rynek, rozdzielczość i zapisany profil/siatkę, a dopiero potem uruchamia nową sesję. Aplikacja nie zgaduje pozycji NPC, nie wciska nieznanego klawisza interakcji i nie klika w świat gry.

## Co trzeba jeszcze zrobić przed codziennym użyciem

- Przetestować rozpoznawanie rynku, siatki 9×4, kart, kolorów nazw, tooltipów, przycisków stron i dialogu zakupu na prawdziwych zrzutach z gry w docelowej rozdzielczości i skali UI.
- Zweryfikować polskie/angielskie OCR dla sześciu ksiąg, napraw, cen skróconych (np. 1.1k), sprzedawcy i nazw custom.
- Przetestować zakup na tanim przedmiocie: najpierw auto-buy OFF i same diagnostyki; dopiero po sprawdzeniu wszystkich pozycji włączyć auto-buy.
- Zmierzyć czy po zakupie przedmiot da się stabilnie rozpoznać w ekwipunku przez jego tooltip. Bez tego program nie dopisze zakupu do rejestru.
- Automatyczny powrót do NPC nadal nie istnieje. Aktualnie powrót jest prowadzony ręcznie z ponowną walidacją ekranu; do automatyzacji potrzebne są rzeczywiste zrzuty NPC, jego położenie/rozpoznawalny wygląd i potwierdzony klawisz interakcji.
- Dopiero po powyższych testach można bezpiecznie rozważyć pętlę wielu zakupów bez ręcznego potwierdzania każdego powrotu.


## Calibrated NPC return after a verified purchase

The optional automatic NPC return setting is OFF by default. In Settings, choose the NPC interaction point from a screenshot of the normal Roblox world view (click the NPC that opens the market), then enable the option. The calibration prompt asks you to close the market/inventory and make the NPC visible before capture. After a purchase has been confirmed in two inventory captures, close the inventory and confirm the return prompt. The app hides its own windows, clicks the saved point at most once, and requires two consecutive OCR captures that both recognize the market with unchanged desktop dimensions and monitor origin before resuming the scanner. A changed resolution/monitor origin blocks the click. If market recognition fails, the app does not retry the click or restart scanning.

This automates the NPC interaction/reopening step only; it does not navigate the avatar through the game world or move the camera. The player must still be standing at the NPC with the calibrated view unchanged. The live game cycle must be tested by the player before relying on auto-buy.


## Purchase race guard — 29.12.2026
- Before clicking a listing, the app now re-reads all visible cards from a fresh full-desktop capture and compares the exact original slot against the current slot.
- The guard requires the same normalized full item name, price within one cent, and matching title color whenever the original color was known. Missing/ambiguous OCR or any mismatch stops the scan without clicking the listing or confirmation button.
- This closes a stale-coordinate race where a listing could be bought by another player or the market page could change while tooltip OCR was running.
- Added unit tests for same-slot success, changed item, changed price, changed title color, and unreadable cards. Live Roblox validation remains the user's task; auto-buy remains opt-in and OFF by default.

- Final card revalidation OCR reads only the candidate's one grid slot instead of all 36 cards, reducing the time between the last screenshot and the listing click while preserving fail-closed behavior.


### Zachowanie fokusu Roblox
Po przechwyceniu pulpitu aplikacja przywraca własne okno bez wymuszania przejęcia fokusu. Dzięki temu Roblox może pozostać na pierwszym planie podczas odczytu tooltipów i obsługi widocznych kontrolek. Przycisk STOP nadal przywraca okno aplikacji.
