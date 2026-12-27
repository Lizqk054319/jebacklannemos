# Kosa AutoMarket — specification from user's market walkthrough

This document records the user's description so implementation does not depend on further screenshots.

## Listing hover tooltip
When hovering a listing, the game displays:
1. Item name.
2. Enchantments beneath the name (examples: Sharpness I, Mending).
3. Minecraft item attributes, e.g. attack damage and attack speed.
4. "Naprawy" and an integer repair count (number of prior repairs).
5. Listing price (example: 1.1k).
6. Seller username.
7. Expiration countdown (example: 23h 34m; a new listing starts around 23h 59m and counts down from 24h).
8. "Kliknij, aby kupić".

## Purchase confirmation screen
After selecting a listing:
- A large preview of the item appears in the center.
- A green wool block is the confirm-buy control. Hover text includes "Potwierdź zakup", "Cena", seller, and "Kliknij, aby kupić".
- A red wool block is the back/cancel control. Hover text includes "Wróć" and "Kliknij, aby wrócić!".
- Selecting red wool returns to the market listing view.
- Selecting green wool completes the purchase and closes the market.

## Required item filters
Each watched item needs:
- Item name.
- Maximum purchase price.
- Enchantment requirement mode: any / no enchantments / must contain selected enchantments.
- A list of enchantment names and levels, e.g. Sharpness I, Mending.
- Optional repair-count condition (exact, maximum, or range).
- Optional attribute conditions if useful.
- Enable/disable and persistent configuration.

Enchantment matching must be conservative: a listing must not match if a required enchantment or level cannot be confidently read.

## Post-purchase verification
Because a successful purchase closes the market:
1. Capture the player's inventory after the market closes.
2. Verify the acquired item by item identity and, where possible, enchantments.
3. If present, record purchase, close-market event, and reopen market via the normal in-game NPC interaction to continue.
4. If absent, alert that the listing may have been bought by someone else or withdrawn; do not record a successful purchase.
5. Avoid repeated purchases of the same listing using a listing fingerprint (item, enchantments, repairs, price, seller, observed expiry).

## Compact overlay
Optional always-on-top small rectangle containing:
- Roblox player nickname (user-configurable if automatic reading is unreliable).
- Current account balance.
- Items successfully purchased by this app.
- Per-item purchase price and market reference price.
- Estimated profit/loss, with fees and uncertainty shown where known.

## Market price intelligence
- Gather comparable listings across pages and sort modes.
- Compare like-for-like item identity, enchantments, and repair count.
- Track sample size, median, low/high range, last-seen time, and expiration.
- Asking prices are listing prices, not confirmed sale prices.
- Do not claim a listing is profitable based on one sample or stale/expired listings.
- Show confidence/sample size and separate gross estimate from known fees.

## Market navigation already described
- Green control: next page.
- Red control two slots to its left: previous page.
- Magnifying glass: item search.
- Redstone-repeater-like control: sort selector.
- Sort choices: Najnowsze, Najstarsze, Najtańsze, Najdroższe.
- Supplied listing grid: 9 columns by 4 visible rows.

## Implementation constraints
- Use normal visible Roblox UI only; no process injection, memory reading, hidden remotes, or bypassing game protections.
- UI coordinates must be calibrated against the actual Roblox window and current display scale. Do not infer exact click positions from the cropped screenshot.
- Never buy if OCR or inventory verification is ambiguous.
- Do not claim features are implemented or tested until they actually are.
