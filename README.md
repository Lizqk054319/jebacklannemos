# Kosa AutoMarket

Windows desktop watcher for Roblox LIFESTEALPVP.

## Features
- Dark purple Windows desktop interface.
- Item watchlist with individual maximum prices.
- Screen capture and OCR scanning, configurable interval, alerts and history.
- Dashboard counters and OCR test.
- Settings saved under %APPDATA%\\KosaAutoMarket.

## Market layout recorded from supplied screenshots
- 9-column item grid, with up to 36 visible listings in the shown view.
- Green bottom icon: next page.
- Red control two slots to its left: previous page.
- Magnifying glass: item search.
- Redstone-repeater-like icon: sort selector.
- Sort modes: Najnowsze, Najstarsze, Najtańsze, Najdroższe.

## Known limitation
The screenshots show the listing grid and sort selector, but not a selected listing's detail/price panel. OCR can read visible text and prices, but cannot reliably identify item icons or associate a price with an icon when the game shows no readable item name/price. This build is read-only: it does not automate clicks or purchases, inject into Roblox, inspect game memory, or bypass protections. Exact item-icon recognition and market-specific price parsing need screenshots of listing details.

## Install (Windows 10/11)
1. Install Python 3.11+ and enable Add Python to PATH.
2. Install Tesseract OCR for Windows (English and Polish language data recommended).
3. Run install.bat, then start.bat.
4. If Tesseract is not detected, select tesseract.exe under Settings.

Manual: `python -m pip install -r requirements.txt`, then `python main.py`.
