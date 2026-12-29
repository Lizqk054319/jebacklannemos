# Kosa AutoMarket

Windows desktop assistant for the visible Roblox LIFESTEALPVP market by Kofi Studios. The game's public Roblox description confirms that the experience includes money, gear and custom enchantments; market-specific controls are based on the player's supplied in-game description and must be validated against a live screen capture. [Official Roblox experience](https://www.roblox.com/games/131361026511376/Lifesteal-PVP).

## Current implementation

- Dark purple multi-tab desktop UI.
- Consent prompt before full-desktop capture; OCR is processed locally.
- Conservative automatic market-screen diagnostic using multiple text anchors and exclusions for inventory/chest/selling views.
- Guarded page-refresh loop: detects one red and one green candidate near the bottom of the desktop, asks for confirmation, clicks green then re-detects and clicks red; stops if the pair becomes ambiguous.
- Experimental automatic 9×4 grid detection: it requires the market OCR diagnostic plus a strong repeated pattern of 10 vertical and 5 horizontal boundaries. If confidence is insufficient, it refuses to save coordinates; manual selection remains available. The detector has synthetic-image tests, not validation against a live game screenshot.
- A local diagnostic export saves a full-screen PNG plus OCR word coordinates under `%APPDATA%/KosaAutoMarket/diagnostics`; inspect the image for private information before sharing it.
- The scanner now captures the 9×4 grid once per page and OCRs each visible card for its item title and price without moving the mouse. It only hovers a card when a basic item/price filter matches and the selected rule also requires enchantment or repair details. Optional continuous mode can refresh (green → red) after each card pass and repeat; it stops if controls cannot be re-detected.
- Listing parser for item, price, seller, enchantments, repairs and expiry where OCR can read them.
- Filters for item name, maximum price, required enchantments and repair range, exact-name matching, default exclusion of detected colorful/custom names, and optional title-color matching. Color recognition is OCR/image-based and must be validated on the live game UI.
- Floating overlay with manually entered Roblox nickname, balance, purchase count and profit/loss text.
- Manual purchase history plus comparable-item price summaries (sample count, median, minimum and maximum), separated by enchantment/repair/name-color signature.
- Confirmed LIFESTEALPVP enchant catalogue in `market_enchants.py`: Niepodpalenie, Szybkość, Spowolnienie, Wytrzymałość, Otrucie and Obrażenia krytyczne. These names were supplied by the player. Texture-to-enchant mapping is not claimed until reference screenshots are captured from the game.

## Planned next stages

1. Validate the red/green page-button detector, page-change verification, grid detector and card OCR against real LIFESTEALPVP screenshots and tune them for the user's UI scale.
2. Replace manual grid calibration with automatic detection of the market panel.
3. Validate visible listing-card OCR, prices, title colors and tooltip matching against real listing screenshots.
4. Add per-item enchant, custom display-name and name-color matching.
5. Add a cautious purchase flow only after the listing, selected item and green confirmation control can be distinguished reliably from the red Back control.

## Important limitations

- Page refresh is implemented as a guarded experimental feature, but its colour-based button detection has only synthetic unit-test coverage so far. It must be validated in the actual game before relying on it.
- If automatic grid detection rejects the live screen, the listing scanner still needs manual grid calibration. Visible-card OCR accuracy and title/color parsing still require validation against the actual game UI; unreadable cards are skipped rather than guessed.
- A fail-closed purchase-dialog recognizer checks the Polish confirmation/back labels and green-left/red-right button layout. The diagnostic now requires two consecutive captures with closely matching control positions and bounds; it remains read-only and does not click or buy anything. Automatic purchase execution is not implemented.
- The inventory OCR verifier now requires the exact item-name token sequence to be spatially coherent on one visual line, not merely adjacent in the OCR reading order. It remains a manual diagnostic and is not wired to an automatic purchase flow.
- It uses ordinary visible UI interaction only. It does not inject code, inspect Roblox memory, use hidden RemoteEvents or bypass game protections.
- Nickname, balance and profit/loss are entered by the user; the overlay does not log into Roblox or extract account credentials.
- OCR accuracy depends on UI scale, display resolution and text clarity. Detection must be validated in the actual game before treating it as reliable.

## First use

1. Start Roblox and open the LIFESTEALPVP market NPC screen.
2. Open Kosa AutoMarket → **Skaner rynku** and click **AUTOMATYCZNIE WYKRYJ RYNEK**.
3. On first use, approve screen capture. The desktop image is processed locally.
4. In Skaner rynku, try AUTOMATYCZNIE WYKRYJ SIATKĘ 9 × 4. If it refuses because boundaries are unclear, use ZAZNACZ RĘCZNIE. You can save a diagnostic report to help investigate a failed detection. For one-off page refresh, use TESTUJ WYKRYWANIE and START ODŚWIEŻANIA. For continuous monitoring, enable the checkbox that refreshes after each 9×4 scan; the app asks for confirmation, then repeats scan → green next-page → red previous-page. Stop if detected positions look wrong.

## Build and tests

GitHub Actions builds the Windows executable and bundles Tesseract OCR. The artifact is named `KosaAutoMarket-Windows`.

Run unit tests:
```bash
python -m unittest discover -s tests -v
```
