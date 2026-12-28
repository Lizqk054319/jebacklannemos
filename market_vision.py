from __future__ import annotations

"""Conservative full-desktop OCR diagnostics for the visible Roblox market.

No clicks are issued here. The app must positively identify a control in a live
screen capture before any future navigation or purchase action is enabled.
"""
from dataclasses import dataclass, asdict
import mss
from PIL import Image, ImageEnhance, ImageOps
import pytesseract
from pytesseract import Output

SEARCH = {"szukaj", "search"}
SELLER = {"sprzedawca", "seller"}
PRICE = {"cena", "price"}
EXPIRY = {"wygasa", "expires"}
REPAIRS = {"naprawy", "repairs"}
EXCLUDED = {"ekwipunek", "inventory", "skrzynia", "chest", "wystawione", "sprzedane", "wystaw", "sprzedaż", "selling"}


def norm(value: str) -> str:
    return "".join(c for c in value.casefold() if c.isalnum() or c in "ąćęłńóśźż")


@dataclass(frozen=True)
class ScreenWord:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int


@dataclass
class MarketScreenReport:
    screen_width: int
    screen_height: int
    monitor_count: int
    market_score: int
    market_detected: bool
    excluded_ui_detected: list[str]
    anchors_found: list[str]
    words: list[dict]
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


def capture_all_screens() -> tuple[Image.Image, int]:
    with mss.mss() as grabber:
        bounds = grabber.monitors[0]
        shot = grabber.grab(bounds)
        return Image.frombytes("RGB", shot.size, shot.rgb), max(0, len(grabber.monitors) - 1)


def read_screen_words(image: Image.Image, language: str = "eng+pol") -> list[ScreenWord]:
    prepared = ImageOps.grayscale(image)
    prepared = ImageEnhance.Contrast(prepared).enhance(1.7)
    prepared = ImageEnhance.Sharpness(prepared).enhance(1.4)
    data = pytesseract.image_to_data(prepared, lang=language, config="--psm 11", output_type=Output.DICT)
    words = []
    for i, raw in enumerate(data.get("text", [])):
        text = str(raw).strip()
        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError, KeyError):
            confidence = -1
        if not text or confidence < 30:
            continue
        words.append(ScreenWord(text, confidence, int(data["left"][i]), int(data["top"][i]), int(data["width"][i]), int(data["height"][i])))
    return words


def analyse_market_screen(image: Image.Image, words=None, monitor_count: int = 1) -> MarketScreenReport:
    found = list(words if words is not None else read_screen_words(image))
    tokens = {norm(item.text) for item in found}
    anchors = []
    for label, vocabulary in (("search", SEARCH), ("seller", SELLER), ("price", PRICE), ("expiry", EXPIRY), ("repairs", REPAIRS)):
        if tokens.intersection(vocabulary):
            anchors.append(label)
    excluded = sorted(item.text for item in found if norm(item.text) in EXCLUDED)
    score = len(anchors) * 2
    if tokens.intersection({"najnowsze", "najstarsze", "najtansze", "najdrozsze"}):
        score += 2
    detected = score >= 6 and len(anchors) >= 3 and not excluded
    if detected:
        message = "Wykryto prawdopodobny rynek. Przyciski nawigacji wymagają osobnej weryfikacji."
    elif excluded:
        message = "Wykryto ekwipunek/skrzynkę/sprzedaż. Ten widok nie został uznany za rynek."
    else:
        message = "Nie potwierdzono rynku. Otwórz rynek NPC i ponów diagnostykę."
    return MarketScreenReport(image.width, image.height, monitor_count, score, detected, excluded, anchors, [asdict(x) for x in found], message)


def diagnose_desktop() -> MarketScreenReport:
    image, monitor_count = capture_all_screens()
    return analyse_market_screen(image, monitor_count=monitor_count)
