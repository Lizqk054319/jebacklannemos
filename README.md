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


## Market parsing engine (new)

`market_core.py` adds a structured parser for a **single listing tooltip**:
- item name, explicit price (including compact values such as `1.1k`), seller and expiry;
- enchantment names/levels and repair count;
- rule matching for item, maximum price, required enchantments and repair range;
- comparable-price summaries grouped by item, enchantments and repair count (median, min/max and sample count).
- `market_capture.py` captures and OCR-reads only a user-calibrated tooltip rectangle; `market_capture.example.json` documents the config shape.

Important: the parser must receive OCR text from one calibrated tooltip region, not a full-screen OCR dump. The current desktop UI has not yet been wired to this parser, and the game-specific OCR layout still needs calibration against a live listing. No purchase automation is enabled.

### Run parser tests

```bash
python -m unittest discover -s tests -v
```
