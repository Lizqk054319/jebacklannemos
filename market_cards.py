from __future__ import annotations

"""Read visible market cards without moving the mouse.

This is deliberately conservative: OCR results are observations, not proof that
a card is purchasable. A card is accepted only when a plausible title and price
are both found. Tooltip OCR remains a separate fallback until live screenshots
confirm which fields are actually rendered on cards.
"""
from dataclasses import dataclass, asdict
import re
from collections import Counter

from PIL import Image, ImageEnhance, ImageOps
import pytesseract
from pytesseract import Output

from market_core import parse_number


@dataclass(frozen=True)
class CardWord:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int
    block_num: int = 0
    par_num: int = 0
    line_num: int = 0


@dataclass(frozen=True)
class VisibleCard:
    index: int
    row: int
    column: int
    item: str
    price: float | None
    title_color: str
    confidence: float
    raw_text: str
    words: tuple[CardWord, ...]

    def to_dict(self) -> dict:
        value = asdict(self)
        value["words"] = [asdict(word) for word in self.words]
        return value


_METADATA = (
    "cena", "price", "sprzedawca", "seller", "wygasa", "expires",
    "naprawy", "repairs", "kliknij", "click", "kup", "buy",
)
_PRICE_LINE = re.compile(r"(?i)(?:\$\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*[kmb]\b|(?:cena|price)\s*:?\s*\$?\s*\d+(?:[.,]\d+)?\s*[kmb]?)")


def _line_groups(words: list[CardWord]) -> list[list[CardWord]]:
    groups: dict[tuple[int, int, int], list[CardWord]] = {}
    if any(word.line_num for word in words):
        for word in words:
            key = (word.block_num, word.par_num, word.line_num)
            groups.setdefault(key, []).append(word)
    else:
        # Fallback for OCR engines/mocks without line metadata.
        for word in words:
            center = word.top + word.height / 2
            key = (round(center / max(8, word.height * 0.75)), 0, 0)
            groups.setdefault(key, []).append(word)
    return [sorted(group, key=lambda x: x.left) for _, group in sorted(groups.items(),
            key=lambda item: min(word.top for word in item[1]))]


def _color_name(image: Image.Image, box: tuple[int, int, int, int]) -> str:
    crop = image.crop(box).convert("RGB")
    counts = Counter()
    for r, g, b in crop.resize((max(1, min(80, crop.width)), max(1, min(30, crop.height)))).getdata():
        hi, lo = max(r, g, b), min(r, g, b)
        if hi < 75 or hi - lo < 45:
            continue
        if r > g * 1.35 and r > b * 1.25:
            counts["red"] += 1
        elif g > r * 1.30 and g > b * 1.18:
            counts["green"] += 1
        elif b > r * 1.25 and b > g * 1.12:
            counts["blue"] += 1
        elif r > 140 and g > 95 and b < 100:
            counts["yellow"] += 1
        elif r > 100 and b > 100 and g < min(r, b) * 0.85:
            counts["purple"] += 1
    if not counts:
        return "unknown"
    name, amount = counts.most_common(1)[0]
    return name if amount >= 3 else "unknown"




def card_identity_matches(expected: VisibleCard, observed: VisibleCard,
                          price_tolerance: float = 0.0) -> bool:
    """Require the same exact listing identity in the same slot before a purchase click.

    Names are normalized for Unicode/spacing differences, but not substring
    matched. Price tolerance defaults to effectively exact (one cent) because
    this is a stale-card race guard, not a fuzzy OCR matcher.
    """
    import unicodedata

    def normalized(value: str) -> str:
        value = unicodedata.normalize("NFKD", str(value).casefold())
        return "".join(ch for ch in value if ch.isalnum())

    expected_name = normalized(expected.item)
    observed_name = normalized(observed.item)
    if not expected_name or expected_name != observed_name:
        return False
    if expected.price is None or observed.price is None:
        return False
    tolerance = max(0.01, abs(float(expected.price)) * max(0.0, float(price_tolerance)))
    if abs(float(expected.price) - float(observed.price)) > tolerance:
        return False
    if expected.title_color not in ("", "unknown") and observed.title_color != expected.title_color:
        return False
    return True


def page_signature(cards: list[VisibleCard]) -> tuple:
    """Stable per-slot identity snapshot used to verify pagination transitions."""
    import unicodedata
    signature = []
    for card in cards:
        name = unicodedata.normalize("NFKD", card.item.casefold())
        name = "".join(ch for ch in name if ch.isalnum())
        price = None if card.price is None else round(float(card.price), 2)
        signature.append((name, price) if name and price is not None else None)
    return tuple(signature)


def page_change_observed(before: tuple, after: tuple, min_comparable: int = 4,
                         min_changed: int = 2) -> bool:
    """Require several readable, same-slot changes before accepting a new page."""
    if len(before) != len(after) or not before:
        return False
    pairs = [(a, b) for a, b in zip(before, after) if a is not None and b is not None]
    if len(pairs) < min_comparable:
        return False
    changed = sum(a != b for a, b in pairs)
    return changed >= min_changed


def page_return_observed(before: tuple, after: tuple, min_comparable: int = 4) -> bool:
    """Confirm a return to the original page; uncertain OCR must stop the cycle."""
    if len(before) != len(after) or not before:
        return False
    pairs = [(a, b) for a, b in zip(before, after) if a is not None and b is not None]
    if len(pairs) < min_comparable:
        return False
    changed = sum(a != b for a, b in pairs)
    return changed <= max(1, len(pairs) // 5)



def read_visible_card(
    image: Image.Image,
    grid: tuple[int, int, int, int],
    index: int,
    columns: int = 9,
    rows: int = 4,
    language: str = "eng+pol",
    min_word_confidence: float = 35.0,
) -> VisibleCard:
    """OCR only one selected slot for a fast final pre-click identity check."""
    if columns < 1 or rows < 1:
        raise ValueError("Liczba kolumn i rzędów musi być dodatnia.")
    if index < 0 or index >= columns * rows:
        raise ValueError("Indeks karty znajduje się poza siatką.")
    left, top, width, height = (int(v) for v in grid)
    if left < 0 or top < 0 or width <= 0 or height <= 0:
        raise ValueError("Nieprawidłowy prostokąt siatki.")
    if left + width > image.width or top + height > image.height:
        raise ValueError("Siatka wykracza poza przechwycony obraz.")
    row, column = divmod(index, columns)
    cell_w, cell_h = width / columns, height / rows
    x0 = round(left + column * cell_w)
    y0 = round(top + row * cell_h)
    x1 = round(left + (column + 1) * cell_w)
    y1 = round(top + (row + 1) * cell_h)
    crop = image.crop((x0, y0, x1, y1))
    parsed = read_visible_cards(
        crop, (0, 0, crop.width, crop.height), 1, 1,
        language=language, min_word_confidence=min_word_confidence,
    )[0]
    return VisibleCard(
        index, row, column, parsed.item, parsed.price, parsed.title_color,
        parsed.confidence, parsed.raw_text, parsed.words,
    )


def read_visible_cards(
    image: Image.Image,
    grid: tuple[int, int, int, int],
    columns: int = 9,
    rows: int = 4,
    language: str = "eng+pol",
    min_word_confidence: float = 35.0,
) -> list[VisibleCard]:
    """OCR each visible card crop. grid is (left, top, width, height)."""
    if columns < 1 or rows < 1:
        raise ValueError("Liczba kolumn i rzędów musi być dodatnia.")
    left, top, width, height = (int(v) for v in grid)
    if left < 0 or top < 0 or width <= 0 or height <= 0:
        raise ValueError("Nieprawidłowy prostokąt siatki.")
    if left + width > image.width or top + height > image.height:
        raise ValueError("Siatka wykracza poza przechwycony obraz.")

    cards: list[VisibleCard] = []
    cell_w, cell_h = width / columns, height / rows
    for row in range(rows):
        for col in range(columns):
            x0 = round(left + col * cell_w)
            y0 = round(top + row * cell_h)
            x1 = round(left + (col + 1) * cell_w)
            y1 = round(top + (row + 1) * cell_h)
            original = image.crop((x0, y0, x1, y1))
            # Ignore a thin outer border, preserving nearly all card content.
            pad_x = max(1, round(original.width * 0.035))
            pad_y = max(1, round(original.height * 0.035))
            inner = original.crop((pad_x, pad_y, max(pad_x + 1, original.width-pad_x),
                                   max(pad_y + 1, original.height-pad_y)))
            prepared = ImageOps.grayscale(inner)
            prepared = ImageEnhance.Contrast(prepared).enhance(1.8)
            prepared = ImageEnhance.Sharpness(prepared).enhance(1.5)
            scale = 3 if max(inner.size) < 180 else 2
            prepared = prepared.resize((prepared.width*scale, prepared.height*scale))
            data = pytesseract.image_to_data(prepared, lang=language, config="--psm 11",
                                             output_type=Output.DICT)
            words: list[CardWord] = []
            for i, raw in enumerate(data.get("text", [])):
                text = str(raw).strip()
                try:
                    conf = float(data["conf"][i])
                except (ValueError, TypeError, KeyError):
                    conf = -1.0
                if not text or conf < min_word_confidence:
                    continue
                words.append(CardWord(text, conf,
                    max(0, int(data["left"][i] / scale) + pad_x),
                    max(0, int(data["top"][i] / scale) + pad_y),
                    max(1, int(data["width"][i] / scale)),
                    max(1, int(data["height"][i] / scale)),
                    int(data.get("block_num", [0] * len(data["text"]))[i]),
                    int(data.get("par_num", [0] * len(data["text"]))[i]),
                    int(data.get("line_num", [0] * len(data["text"]))[i])))

            lines = _line_groups(words)
            line_texts = [" ".join(w.text for w in line).strip() for line in lines]
            raw_text = "\n".join(line_texts)
            price = None
            for line in line_texts:
                if _PRICE_LINE.search(line):
                    candidate = parse_number(line)
                    if candidate is not None:
                        price = candidate
                        break

            title_line = ""
            for line in line_texts:
                folded = line.casefold()
                if any(marker in folded for marker in _METADATA):
                    continue
                if _PRICE_LINE.search(line):
                    continue
                if len(re.sub(r"[^a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ0-9 ]", "", line).strip()) >= 3:
                    title_line = line
                    break

            relevant = [w.confidence for w in words if w.text]
            confidence = (sum(relevant) / len(relevant) / 100.0) if relevant else 0.0
            title_words = next((line for line in lines if " ".join(w.text for w in line) == title_line), [])
            if title_words:
                tx0 = max(0, min(w.left for w in title_words)-2)
                ty0 = max(0, min(w.top for w in title_words)-2)
                tx1 = min(original.width, max(w.left+w.width for w in title_words)+2)
                ty1 = min(original.height, max(w.top+w.height for w in title_words)+2)
                title_color = _color_name(original, (tx0, ty0, tx1, ty1))
            else:
                title_color = "unknown"

            # A blank/partial card is retained for diagnostics, but callers
            # must require both title and price before treating it as a listing.
            cards.append(VisibleCard(row*columns+col, row, col, title_line, price,
                                     title_color, confidence, raw_text, tuple(words)))
    return cards
