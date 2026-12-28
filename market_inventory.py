from __future__ import annotations

"""Fail-closed OCR evidence for checking whether an expected item is visible in inventory."""

from dataclasses import dataclass
import re
import unicodedata

from PIL import Image
from market_vision import ScreenWord, read_screen_words

INVENTORY_ANCHORS = {"ekwipunek", "inventory"}


def _tokens(value: str) -> list[str]:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.findall(r"[a-z0-9]+", value)


@dataclass(frozen=True)
class InventoryVerification:
    inventory_detected: bool
    expected_item: str
    item_found: bool
    matched_words: tuple[str, ...]
    reason: str


def verify_inventory_words(words: list[ScreenWord], expected_item: str) -> InventoryVerification:
    """Require both an inventory anchor and an exact contiguous OCR word sequence."""
    expected = _tokens(expected_item)
    observed = [_tokens(word.text) for word in words]
    flat = [token for group in observed for token in group]
    inventory_detected = any(token in INVENTORY_ANCHORS for token in flat)
    if not expected:
        return InventoryVerification(inventory_detected, expected_item, False, (),
                                     "Nie podano poprawnej nazwy oczekiwanego przedmiotu.")
    if not inventory_detected:
        return InventoryVerification(False, expected_item, False, (),
                                     "Nie wykryto etykiety Ekwipunek / Inventory.")
    for start in range(0, len(flat) - len(expected) + 1):
        if flat[start:start + len(expected)] == expected:
            matched = tuple(flat[start:start + len(expected)])
            return InventoryVerification(True, expected_item, True, matched,
                                         "Nazwa przedmiotu została odczytana na ekranie ekwipunku.")
    return InventoryVerification(True, expected_item, False, (),
                                 "Ekwipunek wykryto, ale nie odczytano dokładnej nazwy przedmiotu.")


def analyse_inventory_screen(image: Image.Image, expected_item: str,
                             language: str = "eng+pol") -> InventoryVerification:
    return verify_inventory_words(read_screen_words(image, language), expected_item)
