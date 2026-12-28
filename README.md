# Kosa AutoMarket

Windows desktop assistant for the visible Roblox LIFESTEALPVP market.

## Current redesigned build

- Dark purple multi-tab desktop UI.
- Adds a consent prompt before full-desktop capture; OCR is processed locally.
- Includes a conservative automatic market-screen diagnostic that looks for multiple market text anchors and rejects visible inventory/chest/selling labels.
- Calibrates the visible market grid once, then scans the 9 × 4 listing slots by moving the mouse over each slot and reading its visible tooltip.
- Reads listing fields using OCR and the market parser: item, compact price, seller, enchantments, repairs and expiry where the game text is readable.
- Item filters: name, maximum price, required enchantments and repair range.
- Floating always-on-top overlay with manually entered Roblox nickname, balance, purchase count and profit/loss text.
- Purchase history can be recorded manually after the user confirms a purchase in-game.
- Settings and history are saved under %APPDATA%\\KosaAutoMarket.

## First use

1. Start Roblox and open the LIFESTEALPVP market NPC screen.
2. Open Kosa AutoMarket → **Skaner rynku** and click **AUTOMATYCZNIE WYKRYJ RYNEK**.
3. On first use, approve screen capture. The desktop image is processed locally by OCR.
4. Review the diagnostic result. It requires multiple independent text anchors; a lone search tooltip is not enough.
5. This diagnostic is the first migration step. The existing listing scanner still uses the old manual grid calibration; do not treat the new page-refresh or automatic-buy flow as implemented yet.

## Important limitations

- The new full-screen diagnostic only identifies a likely market view from OCR text. It does not yet identify the green next-page / red previous-page buttons or automate page refresh.
- The legacy listing scanner still uses manual grid calibration and hover OCR. It has not yet been replaced by the requested no-calibration page-refresh scanner.
- Automatic purchasing and green-wool confirmation are not implemented. No purchase action is issued by the current build.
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
