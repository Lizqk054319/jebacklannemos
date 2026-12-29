from __future__ import annotations

"""Pure geometry guards for saved market-grid coordinates."""


def grid_bounds_in_capture(
    grid: tuple[int, int, int, int],
    image_size: tuple[int, int],
    desktop_offset: tuple[int, int] = (0, 0),
) -> tuple[int, int, int, int] | None:
    """Convert desktop-space grid bounds to capture-local bounds.

    Returns None for empty, negative, stale, or out-of-capture rectangles.
    """
    left, top, width, height = (int(value) for value in grid)
    image_width, image_height = (int(value) for value in image_size)
    offset_x, offset_y = (int(value) for value in desktop_offset)
    if width <= 0 or height <= 0 or image_width <= 0 or image_height <= 0:
        return None
    local_left = left - offset_x
    local_top = top - offset_y
    if local_left < 0 or local_top < 0:
        return None
    if local_left + width > image_width or local_top + height > image_height:
        return None
    return local_left, local_top, width, height
