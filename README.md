# Kosa AutoMarket

Windows desktop assistant for the visible Roblox LIFESTEALPVP market.

## Current redesigned build

- Dark purple multi-tab desktop UI.
- Captures the complete virtual desktop for a visual preview and OCR diagnostics.
- Calibrates the visible market grid once, then scans the 9 × 4 listing slots by moving the mouse over each slot and reading its visible tooltip.
- Reads listing fields using OCR and the market parser: item, compact price, seller, enchantments, repairs and expiry where the game text is readable.
- Item filters: name, maximum price, required enchantments and repair range.
- Floating always-on-top overlay with manually entered Roblox nickname, balance, purchase count and profit/loss text.
- Purchase history can be recorded manually after the user confirms a purchase in-game.
- Settings and history are saved under %APPDATA%\\KosaAutoMarket.

## First use

1. Start Roblox and open the LIFESTEALPVP market NPC screen.
2. Open Kosa AutoMarket → **Skaner rynku**.
3. Click **ZAZNACZ SIATKĘ RYNKU 9 × 4**. Drag a rectangle around the visible item grid only; do not include the bottom navigation controls.
4. In **Filtry**, add the item(s) and maximum prices you want to watch.
5. In **Konto / overlay**, enter your Roblox nickname, current balance and balance/profit text.
6. Return to Dashboard and press **START — SKANUJ CAŁY RYNEK**. The app hides its main window, shows the small overlay and moves the mouse over each visible slot. The floating STOP button interrupts the scan.
7. Use **PODGLĄD EKRANU** before scanning if you want to verify what the OCR can see.

## Important limitations

- The scanner reads the visible page only. It does not yet turn market pages, select sort modes, search the market or buy listings.
- It uses ordinary visible UI hover movement only. It does not click offers, confirm purchases, inject code, inspect Roblox memory, use hidden RemoteEvents or bypass game protections.
- Nickname, balance and profit/loss are entered by the user; the overlay does not log into Roblox or extract account credentials.
- OCR accuracy depends on game UI scale, display resolution, tooltip position and text clarity. If the OCR cannot confidently read a tooltip, the slot is reported as unreadable rather than inventing a listing.
- The current implementation is a rebuilt scanning foundation and must be validated in the actual game before treating its detections as reliable.

## Build

The GitHub Actions workflow builds the Windows executable and bundles Tesseract OCR. The artifact is named `KosaAutoMarket-Windows`.

Parser tests:
```bash
python -m unittest discover -s tests -v
```
