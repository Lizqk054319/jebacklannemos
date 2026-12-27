"""Calibrated-region screen capture for the Kosa AutoMarket OCR pipeline.

Coordinates are relative to the primary display's top-left corner. The user
must calibrate the rectangle while Roblox is visible; no guessed coordinates
are shipped. This module only observes pixels and never clicks the game.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json

import mss
import pytesseract
from PIL import Image, ImageOps, ImageEnhance


@dataclass(frozen=True)
class ScreenRegion:
    left: int
    top: int
    width: int
    height: int

    def validate(self) -> None:
        if self.left < 0 or self.top < 0 or self.width < 20 or self.height < 20:
            raise ValueError("Region must have non-negative origin and be at least 20x20 pixels.")

    def as_dict(self) -> dict:
        return {"left": self.left, "top": self.top,
                "width": self.width, "height": self.height}

    @classmethod
    def from_dict(cls, data: dict) -> "ScreenRegion":
        region = cls(int(data["left"]), int(data["top"]),
                     int(data["width"]), int(data["height"]))
        region.validate()
        return region


def save_region(path: str | Path, region: ScreenRegion) -> None:
    region.validate()
    target = Path(path)
    data = {}
    if target.exists():
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    data["tooltip_region"] = region.as_dict()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_region(path: str | Path) -> ScreenRegion | None:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        raw = data.get("tooltip_region")
        return ScreenRegion.from_dict(raw) if raw else None
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None


def read_region(region: ScreenRegion, language: str = "eng+pol") -> tuple[Image.Image, str]:
    """Return the captured image and OCR text for exactly the calibrated region."""
    region.validate()
    with mss.mss() as screen:
        bounds = screen.monitors[0]
        if (region.left + region.width > bounds["width"] or
                region.top + region.height > bounds["height"]):
            raise ValueError("Calibrated region extends beyond the primary display.")
        shot = screen.grab({"left": region.left, "top": region.top,
                            "width": region.width, "height": region.height})
    image = Image.frombytes("RGB", shot.size, shot.rgb)
    image = ImageOps.grayscale(image)
    image = ImageEnhance.Contrast(image).enhance(1.7)
    image = image.resize((image.width * 2, image.height * 2))
    text = pytesseract.image_to_string(image, lang=language, config="--psm 6")
    return image, text
