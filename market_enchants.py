"""Confirmed LIFESTEALPVP custom-enchantment catalogue.

Names below were supplied directly by the player. Texture matching is deliberately
not guessed: each entry can later be linked to a captured in-game reference image.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Enchant:
    key: str
    display_name: str
    aliases: tuple[str, ...] = ()


CONFIRMED_ENCHANTS: tuple[Enchant, ...] = (
    Enchant("niepodpalenie", "Niepodpalenie", ("niepodpalanie",)),
    Enchant("szybkosc", "Szybkość", ("szybkosc",)),
    Enchant("spowolnienie", "Spowolnienie"),
    Enchant("wytrzymalosc", "Wytrzymałość", ("wytrzymalosc",)),
    Enchant("otrucie", "Otrucie"),
    Enchant("obrazenia_krytyczne", "Obrażenia krytyczne", ("obrazenia krytyczne",)),
)


def normalize_label(value: str) -> str:
    """Case/diacritic-insensitive key suitable for OCR and search."""
    import unicodedata
    value = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def find_enchant(value: str) -> Enchant | None:
    candidate = normalize_label(value)
    for enchant in CONFIRMED_ENCHANTS:
        if candidate == normalize_label(enchant.display_name):
            return enchant
        if any(candidate == normalize_label(alias) for alias in enchant.aliases):
            return enchant
    return None


def search_enchants(query: str = "") -> list[Enchant]:
    candidate = normalize_label(query)
    if not candidate:
        return list(CONFIRMED_ENCHANTS)
    return [
        enchant for enchant in CONFIRMED_ENCHANTS
        if candidate in normalize_label(enchant.display_name)
        or any(candidate in normalize_label(alias) for alias in enchant.aliases)
    ]
