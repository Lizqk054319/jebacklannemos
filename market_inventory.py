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
    observed = [(_tokens(word.text), word) for word in words]
    flat = [(token, word) for tokens, word in observed for token in tokens]
    inventory_detected = any(token in INVENTORY_ANCHORS for token, _ in flat)
    if not expected:
        return InventoryVerification(inventory_detected, expected_item, False, (),
                                     "Nie podano poprawnej nazwy oczekiwanego przedmiotu.")
    if not inventory_detected:
        return InventoryVerification(False, expected_item, False, (),
                                     "Nie wykryto etykiety Ekwipunek / Inventory.")
    for start in range(0, len(flat) - len(expected) + 1):
        candidate = flat[start:start + len(expected)]
        if [token for token, _ in candidate] != expected:
            continue
        boxes = [word for _, word in candidate]
        # All parts of a multi-word item name must be on one visual text line
        # and reasonably close horizontally. OCR order alone is insufficient:
        # otherwise unrelated words elsewhere on the screen could be joined.
        max_height = max(max(1, word.height) for word in boxes)
        centers_y = [word.top + word.height / 2 for word in boxes]
        if max(centers_y) - min(centers_y) > max(6, max_height * 0.8):
            continue
        if any(right.left < left.left for left, right in zip(boxes, boxes[1:])):
            continue
        if any(right.left - (left.left + left.width) > max(60, max_height * 5)
               for left, right in zip(boxes, boxes[1:])):
            continue
        matched = tuple(token for token, _ in candidate)
        return InventoryVerification(True, expected_item, True, matched,
                                     "Nazwa przedmiotu została odczytana jako jeden spójny tekst na ekranie ekwipunku.")
    return InventoryVerification(True, expected_item, False, (),
                                 "Ekwipunek wykryto, ale nie odczytano dokładnej nazwy przedmiotu.")


def analyse_inventory_screen(image: Image.Image, expected_item: str,
                             language: str = "eng+pol") -> InventoryVerification:
    return verify_inventory_words(read_screen_words(image, language), expected_item)


@dataclass(frozen=True)
class StableInventoryVerification:
    """Two-frame evidence that an expected item is visible in the inventory."""
    item_found: bool
    expected_item: str
    first: InventoryVerification
    second: InventoryVerification
    reason: str


def analyse_inventory_stable(first_image: Image.Image, second_image: Image.Image,
                             expected_item: str,
                             language: str = "eng+pol") -> StableInventoryVerification:
    """Require the same exact item name in two consecutive, same-sized captures.

    This is still observational evidence only. It does not click, infer that a
    transaction happened, or authorize a purchase action.
    """
    first = analyse_inventory_screen(first_image, expected_item, language)
    second = analyse_inventory_screen(second_image, expected_item, language)
    if first_image.size != second_image.size:
        return StableInventoryVerification(False, expected_item, first, second,
            "Rozmiar kolejnych zrzutów ekranu jest różny; wynik odrzucono.")
    if not first.inventory_detected or not second.inventory_detected:
        return StableInventoryVerification(False, expected_item, first, second,
            "Ekwipunek nie został jednoznacznie wykryty na obu kolejnych zrzutach.")
    if not first.item_found or not second.item_found:
        return StableInventoryVerification(False, expected_item, first, second,
            "Dokładna nazwa przedmiotu nie została odczytana na obu kolejnych zrzutach.")
    if first.matched_words != second.matched_words:
        return StableInventoryVerification(False, expected_item, first, second,
            "Odczyt nazwy przedmiotu różni się między zrzutami.")
    return StableInventoryVerification(True, expected_item, first, second,
        "Ekwipunek i dokładna nazwa przedmiotu zostały potwierdzone w dwóch kolejnych zrzutach.")
