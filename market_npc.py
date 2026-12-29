from __future__ import annotations

"""Fail-closed helpers for a calibrated, visible NPC interaction point."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class NPCInteractionPoint:
    """A point selected on a desktop capture, bound to its exact geometry."""

    x: int
    y: int
    screen_width: int
    screen_height: int
    origin_x: int
    origin_y: int

    def __post_init__(self):
        if self.screen_width <= 0 or self.screen_height <= 0:
            raise ValueError("Nieprawidłowy rozmiar ekranu.")
        if not (0 <= self.x < self.screen_width and 0 <= self.y < self.screen_height):
            raise ValueError("Punkt NPC znajduje się poza przechwyconym ekranem.")

    def as_dict(self) -> dict:
        return {
            "x": self.x, "y": self.y,
            "screen_width": self.screen_width, "screen_height": self.screen_height,
            "origin_x": self.origin_x, "origin_y": self.origin_y,
        }

    @classmethod
    def from_dict(cls, value: dict) -> "NPCInteractionPoint":
        if not isinstance(value, dict):
            raise ValueError("Brak zapisanej kalibracji NPC.")
        try:
            return cls(
                x=int(value["x"]), y=int(value["y"]),
                screen_width=int(value["screen_width"]),
                screen_height=int(value["screen_height"]),
                origin_x=int(value["origin_x"]), origin_y=int(value["origin_y"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Zapisany punkt NPC jest nieprawidłowy.") from error

    def global_position(self, image_size: tuple[int, int],
                        origin: tuple[int, int]) -> Optional[tuple[int, int]]:
        """Resolve only when the exact capture geometry still matches."""
        if tuple(image_size) != (self.screen_width, self.screen_height):
            return None
        if tuple(origin) != (self.origin_x, self.origin_y):
            return None
        if not (0 <= self.x < image_size[0] and 0 <= self.y < image_size[1]):
            return None
        return self.origin_x + self.x, self.origin_y + self.y


def map_picker_point(display_x: float, display_y: float,
                     display_width: int, display_height: int,
                     image_width: int, image_height: int) -> Optional[tuple[int, int]]:
    """Map a click on a letterboxed preview back to source-image coordinates."""
    if min(display_width, display_height, image_width, image_height) <= 0:
        return None
    scale = min(display_width / image_width, display_height / image_height)
    rendered_width = image_width * scale
    rendered_height = image_height * scale
    offset_x = (display_width - rendered_width) / 2
    offset_y = (display_height - rendered_height) / 2
    source_x = (display_x - offset_x) / scale
    source_y = (display_y - offset_y) / scale
    if not (0 <= source_x < image_width and 0 <= source_y < image_height):
        return None
    return int(source_x), int(source_y)


def market_return_verified(first_detected: bool, second_detected: bool,
                           first_size: tuple[int, int], second_size: tuple[int, int],
                           first_origin: tuple[int, int],
                           second_origin: tuple[int, int]) -> bool:
    """Require two market-positive captures with unchanged desktop geometry."""
    return bool(
        first_detected and second_detected
        and tuple(first_size) == tuple(second_size)
        and tuple(first_origin) == tuple(second_origin)
    )
