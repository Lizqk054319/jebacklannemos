from __future__ import annotations

"""Guided, read-only onboarding diagnostics for the visible Roblox market.

The module plans a small set of hover samples and validates each tooltip against
the card that was actually under the pointer. It never clicks or purchases.
"""
from dataclasses import dataclass, asdict
import unicodedata

from market_core import Listing, parse_tooltip, tooltip_matches_card


MIN_TOOLTIP_CONFIDENCE = 0.55


@dataclass(frozen=True)
class TooltipSample:
    slot_index: int
    item: str
    card_price: float
    tooltip_item: str
    tooltip_price: float
    seller_detected: bool
    repairs_detected: bool
    enchants_detected: bool
    confidence: float
    verified: bool
    reason: str
    seller: str = ""
    expires: str = ""
    repairs: int | None = None
    enchants: tuple[str, ...] = ()
    stats: tuple[str, ...] = ()
    unknown_details: tuple[str, ...] = ()
    name_color: str = "unknown"

    def to_dict(self) -> dict:
        return asdict(self)


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or "").casefold())
    return "".join(ch for ch in value if ch.isalnum())


def choose_sample_cards(cards, limit: int = 4):
    """Choose readable, distinct visible cards; never infer coordinates."""
    selected = []
    seen = set()
    for card in cards:
        item = str(getattr(card, "item", "") or "").strip()
        price = getattr(card, "price", None)
        key = (_norm(item), round(float(price), 2) if price is not None else None)
        if not item or price is None or price <= 0 or not key[0] or key in seen:
            continue
        seen.add(key)
        selected.append(card)
        if len(selected) >= max(1, int(limit)):
            break
    return selected


def validate_tooltip_sample(card, tooltip_text: str, confidence: float = 0.0) -> TooltipSample:
    listing: Listing = parse_tooltip(tooltip_text or "")
    confidence = max(0.0, min(1.0, float(confidence)))
    card_matches = bool(
        listing.tooltip_verified
        and tooltip_matches_card(
            str(getattr(card, "item", "")),
            float(getattr(card, "price", 0) or 0),
            listing.item,
            float(listing.price or 0),
        )
    )
    verified = card_matches and confidence >= MIN_TOOLTIP_CONFIDENCE
    if not card_matches:
        reason = "Tooltip nie zawiera jednocześnie zgodnej nazwy i ceny karty."
    elif confidence < MIN_TOOLTIP_CONFIDENCE:
        reason = f"Pewność OCR {confidence:.0%} jest niższa od wymaganego progu {MIN_TOOLTIP_CONFIDENCE:.0%}."
    else:
        reason = "Tooltip zgodny z kartą i wystarczająca pewność OCR."
    return TooltipSample(
        slot_index=int(getattr(card, "index", -1)),
        item=str(getattr(card, "item", "")),
        card_price=float(getattr(card, "price", 0) or 0),
        tooltip_item=listing.item,
        tooltip_price=float(listing.price or 0),
        seller_detected=bool(listing.seller),
        repairs_detected=listing.repairs is not None,
        enchants_detected=bool(listing.enchants),
        confidence=confidence,
        verified=verified,
        reason=reason,
        seller=listing.seller,
        expires=listing.expires,
        repairs=listing.repairs,
        enchants=tuple(listing.enchants),
        stats=tuple(listing.stats),
        unknown_details=tuple(listing.unknown_details),
        name_color=str(getattr(card, "title_color", "unknown")),
    )


def build_market_profile(report, grid, samples, min_verified: int = 3) -> dict | None:
    """Return a readiness profile only after stable market + grid + tooltip evidence."""
    if not getattr(report, "market_detected", False) or grid is None:
        return None
    verified = [
        sample for sample in samples
        if getattr(sample, "verified", False)
        and float(getattr(sample, "confidence", 0.0)) >= MIN_TOOLTIP_CONFIDENCE
    ]
    if len(verified) < max(1, int(min_verified)):
        return None
    if len({sample.slot_index for sample in verified}) != len(verified):
        return None
    if not any(sample.seller_detected for sample in verified):
        return None
    return {
        "version": 1,
        "market_detected": True,
        "screen_width": int(report.screen_width),
        "screen_height": int(report.screen_height),
        "market_score": int(report.market_score),
        "anchors_found": list(report.anchors_found),
        "grid": grid.as_dict(),
        "columns": 9,
        "rows": 4,
        "verified_tooltips": [sample.to_dict() for sample in verified],
        "ready": True,
    }


def profile_matches_screen(profile: dict | None, width: int, height: int) -> bool:
    if not isinstance(profile, dict) or profile.get("version") != 1 or not profile.get("ready"):
        return False
    return profile.get("screen_width") == int(width) and profile.get("screen_height") == int(height)
