# Kosa AutoMarket

Windows desktop watcher for Roblox LIFESTEALPVP.

## Features
- Dark purple Windows desktop interface.
- Item watchlist with individual maximum prices.
- Screen capture and OCR scanning, configurable interval, alerts and history.
- Live tooltip OCR test, selectable screen-region calibration, filters for enchantments and repair count, alerts and history.
- Settings saved under %APPDATA%\\KosaAutoMarket.

## Market layout recorded from supplied screenshots
- 9-column item grid, with up to 36 visible listings in the shown view.
- Green bottom icon: next page.
- Red control two slots to its left: previous page.
- Magnifying glass: item search.
- Redstone-repeater-like icon: sort selector.
- Sort modes: Najnowsze, Najstarsze, Najtańsze, Najdroższe.

## Known limitation
The application reads only one user-selected tooltip rectangle. Keep the tooltip for one listing inside that rectangle while scanning. If the game displays the price or item name differently from the parser's expected labels, OCR may not recognize it; use Test Region OCR to inspect the raw result. This build is read-only: it does not automate clicks or purchases, inject into Roblox, inspect game memory, or bypass protections.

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

The main desktop UI is now wired to the parser and capture module. On first launch: open the market in Roblox, hover one listing so its full tooltip is visible, open Settings → Choose Tooltip Region, drag around that tooltip, add a filter, then use Test Region OCR. Start scanning only after the test recognizes the tooltip. The application does not yet navigate market pages or buy listings; those require reliable UI calibration and separate end-to-end testing. The Windows Actions build packages the Tesseract OCR runtime into the app bundle so the user does not need to install Python or Tesseract separately.

### Run parser tests

```bash
python -m unittest discover -s tests -v
```
