from __future__ import annotations

"""Conservative, read-only detector for a 9x4 listing grid."""
from dataclasses import dataclass, asdict
from bisect import bisect_left
from PIL import Image, ImageFilter


@dataclass(frozen=True)
class GridDetection:
    left: int
    top: int
    width: int
    height: int
    columns: int
    rows: int
    confidence: float
    vertical_boundaries: tuple[int, ...]
    horizontal_boundaries: tuple[int, ...]
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


def _projection(image: Image.Image, axis: str) -> list[float]:
    gray = image.convert("L").filter(ImageFilter.GaussianBlur(radius=0.7))
    w, h = gray.size
    px = gray.load()
    if axis == "x":
        y0, y1 = int(h * 0.10), int(h * 0.86)
        return [sum(abs(px[x, y] - px[x - 1, y]) for y in range(y0, y1)) / max(1, y1-y0) for x in range(1, w)]
    x0, x1 = int(w * 0.05), int(w * 0.95)
    return [sum(abs(px[x, y] - px[x, y - 1]) for x in range(x0, x1)) / max(1, x1-x0) for y in range(1, h)]


def _sequence(profile: list[float], count: int, min_step: int, max_step: int):
    if len(profile) < count * min_step:
        return None
    baseline = sorted(profile)[len(profile)//2] + 0.5
    peaks = []
    for i in range(2, len(profile)-2):
        v = profile[i]
        if v >= baseline * 1.5 and v >= profile[i-1] and v >= profile[i+1] and v >= profile[i-2] and v >= profile[i+2]:
            peaks.append((i+1, v))
    if len(peaks) < count:
        return None
    # Limit candidate starts to strong edges; binary search keeps matching fast
    # even on 4K desktop captures with thousands of small UI edges.
    peaks = sorted(sorted(peaks, key=lambda item: item[1], reverse=True)[:240])
    peak_positions = [item[0] for item in peaks]
    best = None
    for start, _ in peaks:
        for step in range(min_step, max_step+1):
            positions, strengths = [], []
            tolerance = max(2, int(step * 0.055))
            for k in range(count):
                target = start + k * step
                index = bisect_left(peak_positions, target)
                candidates = []
                for j in (index-1, index):
                    if 0 <= j < len(peaks):
                        p0, v0 = peaks[j]
                        if abs(p0-target) <= tolerance:
                            candidates.append((p0, v0))
                if not candidates:
                    break
                p, v = max(candidates, key=lambda item: item[1])
                positions.append(p)
                strengths.append(v)
            if len(positions) != count or len(set(positions)) != count:
                continue
            gaps = [positions[i+1]-positions[i] for i in range(count-1)]
            uniformity = max(0.0, 1.0 - (max(gaps)-min(gaps))/max(1, step*0.12))
            ratio = (sum(strengths)/len(strengths))/baseline
            if ratio < 1.75 or uniformity < 0.55:
                continue
            confidence = min(0.99, 0.55 + min(2.0, ratio-1.0)*0.13 + uniformity*0.16)
            if best is None or confidence > best[0]:
                best = (confidence, positions)
    return best


def detect_listing_grid(image: Image.Image, market_confirmed: bool = False) -> GridDetection | None:
    if not market_confirmed:
        return None
    w, h = image.size
    if w < 640 or h < 480:
        return None
    vx = _sequence(_projection(image, "x"), 10, max(24, w//32), max(25, w//7))
    hy = _sequence(_projection(image, "y"), 5, max(24, h//18), max(25, h//5))
    if vx is None or hy is None:
        return None
    confidence = min(vx[0], hy[0])
    xs, ys = vx[1], hy[1]
    left, right, top, bottom = xs[0], xs[-1], ys[0], ys[-1]
    width, height = right-left, bottom-top
    if width < w*0.28 or width > w*0.94 or height < h*0.18 or height > h*0.82 or confidence < 0.78:
        return None
    return GridDetection(left, top, width, height, 9, 4, confidence, tuple(xs), tuple(ys),
                         "Wykryto regularny układ 10 pionowych i 5 poziomych granic.")
