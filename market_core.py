"""Reliable parsing and matching for visible LIFESTEALPVP market tooltips.

This module deliberately parses one listing tooltip at a time. Never feed an
entire desktop OCR dump to match_listings(): doing so can associate unrelated
prices with unrelated item names.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
import re
from typing import Iterable

from market_enchants import find_enchant, normalize_label


_NUMBER = r"(?:\d+(?:[.,]\d+)?)"
_PRICE_RE = re.compile(r"(?i)(\$\s*)?(" + _NUMBER + r")\s*([kmb])?")
_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10}


def parse_number(value: str) -> float | None:
    """Parse 1.1k / 1,1k / 1100 into a numeric amount."""
    match = _PRICE_RE.search(value.replace(" ", ""))
    if not match:
        return None
    number = float(match.group(2).replace(",", "."))
    suffix = (match.group(3) or "").lower()
    return number * {"": 1, "k": 1_000, "m": 1_000_000, "b": 1_000_000_000}[suffix]


def normalize_enchant(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip())
    match = re.match(r"^(.*?)(?:\s+)([IVX]+|\d+)$", value, re.I)
    if not match:
        return normalize_label(value)
    name, level = match.groups()
    numeric = _ROMAN.get(level.casefold(), int(level) if level.isdigit() else None)
    return f"{normalize_label(name)}:{numeric}" if numeric is not None else normalize_label(value)


@dataclass
class Listing:
    item: str = ""
    price: float | None = None
    seller: str = ""
    expires: str = ""
    repairs: int | None = None
    enchants: list[str] = field(default_factory=list)
    stats: list[str] = field(default_factory=list)
    raw_text: str = ""
    name_color: str = "unknown"
    observed_at: str = ""
    unknown_details: list[str] = field(default_factory=list)
    tooltip_verified: bool = False


def parse_tooltip(text: str) -> Listing:
    """Parse a single OCR text block containing one hovered market listing."""
    lines = [re.sub(r"\s+", " ", x).strip(" •|") for x in text.splitlines()]
    lines = [x for x in lines if x]
    result = Listing(raw_text=text)
    ignored = ("kliknij", "click", "wygasa", "expires", "sprzedawca", "seller",
               "cena", "price", "napraw", "repair", "atak", "attack")
    for line in lines:
        low = line.casefold()
        if not result.item and not any(word in low for word in ignored):
            result.item = line
            continue
        if re.search(r"(?i)^(?:cena|price)\s*:", line):
            result.price = parse_number(line.split(":", 1)[1])
        elif result.price is None and re.search(r"(?i)(?:[$€]\s*)?\d+(?:[.,]\d+)?\s*[kmb]\b", line) and not re.search(r"(?i)(damage|obraż|obrazen|attack|atak|speed|szybkość)", line):
            result.price = parse_number(line)
        elif re.search(r"(?i)^(?:sprzedawca|seller)\s*:", line):
            result.seller = line.split(":", 1)[1].strip()
        elif re.search(r"(?i)^(?:wygasa za|expires in)\s*:", line):
            result.expires = line.split(":", 1)[1].strip()
        elif any(marker in low for marker in ("kliknij", "aby kup", "click", "to buy", "to purchase")):
            continue
        elif re.search(r"(?i)^(?:naprawy|repairs)\s*:", line):
            found = re.search(r"\d+", line)
            result.repairs = int(found.group()) if found else None
        elif find_enchant(re.sub(r"\s+(?:[IVX]+|\d+)$", "", line)):
            # LIFESTEALPVP custom books are Polish names, not vanilla enchantments.
            result.enchants.append(line)
        elif re.search(r"(?i)^(?:obrażenia|obrazenia|szybkość ataku|szybkosc ataku|attack damage|attack speed)", line):
            result.stats.append(line)
        elif re.search(r"(?i)^(sharpness|mending|unbreaking|efficiency|fortune|protection|fire protection|projectile protection|blast protection|thorns|feather falling|looting|sweeping edge|power|punch|flame|infinity|silk touch|aqua affinity|respiration|depth strider|soul speed|swift sneak|knockback|fire aspect|bane of arthropods|smite|curse of)", line):
            result.enchants.append(line)
        else:
            # Unknown tooltip text must not be silently treated as "no enchants".
            result.unknown_details.append(line)
    result.tooltip_verified = bool(result.item and result.price is not None)
    return result



def basic_matches_rule(item: str, price: float | None, name_color: str, rule: dict) -> bool:
    """Cheap card-level filter; detailed enchant/repair checks require a tooltip."""
    if not rule.get("enabled", True) or not item or price is None:
        return False
    name = item.casefold()
    wanted_name = (rule.get("item") or "").casefold()
    if wanted_name and wanted_name not in name:
        return False
    if rule.get("exact_name") and name != wanted_name:
        return False
    if price > float(rule.get("limit", float("inf"))):
        return False
    chromatic = {"red", "green", "blue", "yellow", "purple"}
    if rule.get("ignore_named", True) and name_color in chromatic:
        return False
    wanted_color = rule.get("name_color")
    if wanted_color == "neutral" and name_color in chromatic:
        return False
    if wanted_color and wanted_color != "neutral" and name_color != wanted_color:
        return False
    return True



def tooltip_matches_card(card_item: str, card_price: float, tooltip_item: str,
                         tooltip_price: float, price_tolerance: float = 0.01) -> bool:
    """Reject tooltip OCR that does not describe the card currently under the cursor."""
    import unicodedata

    def normalized(value: str) -> str:
        value = unicodedata.normalize("NFKD", value.casefold())
        return "".join(ch for ch in value if ch.isalnum())

    card_name = normalized(card_item)
    tooltip_name = normalized(tooltip_item)
    if not card_name or not tooltip_name:
        return False
    if card_name not in tooltip_name and tooltip_name not in card_name:
        return False
    if card_price <= 0 or tooltip_price <= 0:
        return False
    return abs(float(card_price) - float(tooltip_price)) <= max(
        1.0, abs(float(card_price)) * max(0.0, float(price_tolerance))
    )


def matches_rule(listing: Listing, rule: dict) -> bool:
    if not rule.get("enabled", True) or not listing.item or listing.price is None:
        return False
    if rule.get("item") and rule["item"].casefold() not in listing.item.casefold():
        return False
    if listing.price > float(rule.get("limit", float("inf"))):
        return False
    if rule.get("exact_name") and listing.item.casefold() != rule["item"].casefold():
        return False
    chromatic = {"red", "green", "blue", "yellow", "purple"}
    if rule.get("ignore_named", True) and listing.name_color in chromatic:
        return False
    wanted_color = rule.get("name_color")
    if wanted_color == "neutral" and listing.name_color in chromatic:
        return False
    if wanted_color and wanted_color != "neutral" and listing.name_color != wanted_color:
        return False
    wanted = [normalize_enchant(x) for x in rule.get("enchants", [])]
    actual = [normalize_enchant(x) for x in listing.enchants]
    enchant_mode = rule.get("enchant_mode", "required" if wanted else "any")
    if enchant_mode == "none" and (not listing.tooltip_verified or actual or listing.unknown_details):
        return False
    if enchant_mode == "required" and (not wanted or any(x not in actual for x in wanted)):
        return False
    if enchant_mode not in {"any", "none", "required"}:
        return False
    min_repairs = rule.get("min_repairs")
    max_repairs = rule.get("max_repairs")
    if min_repairs is not None and (listing.repairs is None or listing.repairs < int(min_repairs)):
        return False
    if max_repairs is not None and (listing.repairs is None or listing.repairs > int(max_repairs)):
        return False
    return True



def listing_seen_key(listing: Listing, observation_key=None) -> tuple:
    """Deduplicate repeated scans of one card slot without merging distinct offers.

    The caller should pass a stable (page signature, slot index) identity when
    available. This preserves two same-name/same-price offers in different
    slots while suppressing the same visible slot on subsequent refresh cycles.
    """
    content = (
        listing.item.casefold(), listing.price, listing.seller,
        tuple(normalize_enchant(x) for x in listing.enchants),
        listing.repairs, listing.name_color,
    )
    # The page signature already contains the card's name and price. Using the
    # stable slot identity alone prevents OCR variation in seller/tooltip text
    # from creating duplicate samples for the same visible offer.
    return ("slot", observation_key) if observation_key is not None else ("content", content)


def comparable_key(listing: Listing) -> tuple:
    return (listing.item.casefold(), tuple(sorted(normalize_enchant(x) for x in listing.enchants)),
            listing.repairs, listing.name_color)


def price_summary(listings: Iterable[Listing]) -> dict:
    """Median, spread and sample freshness for comparable listings."""
    groups: dict[tuple, list[tuple[float, str]]] = {}
    for item in listings:
        if item.price is not None and item.item:
            groups.setdefault(comparable_key(item), []).append(
                (float(item.price), item.observed_at or "")
            )
    summaries = {}
    for key, samples in groups.items():
        prices = [price for price, _ in samples]
        timestamps = sorted(timestamp for _, timestamp in samples if timestamp)
        summaries[key] = {
            "count": len(prices),
            "median": median(prices),
            "minimum": min(prices),
            "maximum": max(prices),
            "newest_sample": timestamps[-1] if timestamps else "",
            "oldest_sample": timestamps[0] if timestamps else "",
        }
    return summaries
