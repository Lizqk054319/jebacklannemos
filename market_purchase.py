from __future__ import annotations

"""Fail-closed visual recognition for the LIFESTEALPVP purchase dialog.

This module only identifies the confirmation controls. It never clicks. The
caller must keep purchase automation disabled unless both localized labels and
their corresponding green/red controls are independently recognized.
"""
from dataclasses import dataclass
import re
import unicodedata

from PIL import Image
import pytesseract
from pytesseract import Output


@dataclass(frozen=True)
class PurchaseControl:
    center: tuple[int, int]
    bounds: tuple[int, int, int, int]
    color: str


@dataclass(frozen=True)
class PurchaseDialog:
    confirm: PurchaseControl
    back: PurchaseControl
    confidence: float
    confirm_label: str
    back_label: str


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _components(image: Image.Image, color: str):
    small = image.convert("RGB").resize((max(1, image.width//2), max(1, image.height//2)))
    w, h = small.size
    pixels = small.load()
    seen = bytearray(w*h)
    found = []

    def matches(r, g, b):
        if color == "green":
            return g >= 105 and g > r*1.35 and g > b*1.15
        return r >= 115 and r > g*1.35 and r > b*1.20

    for y in range(h):
        for x in range(w):
            pos = y*w+x
            if seen[pos]:
                continue
            seen[pos] = 1
            if not matches(*pixels[x, y]):
                continue
            queue = [(x, y)]
            head = 0
            x0=x1=x
            y0=y1=y
            area=0
            while head < len(queue):
                cx, cy = queue[head]
                head += 1
                area += 1
                x0=min(x0,cx); x1=max(x1,cx)
                y0=min(y0,cy); y1=max(y1,cy)
                for ny in range(max(0,cy-1),min(h,cy+2)):
                    for nx in range(max(0,cx-1),min(w,cx+2)):
                        q=ny*w+nx
                        if seen[q]:
                            continue
                        seen[q]=1
                        if matches(*pixels[nx,ny]):
                            queue.append((nx,ny))
            bw=x1-x0+1; bh=y1-y0+1
            ratio=bw/max(1,bh)
            if 30 <= area <= 6000 and 8 <= bw <= 100 and 8 <= bh <= 100 and .62 <= ratio <= 1.62:
                found.append((x0*2,y0*2,bw*2,bh*2,area))
    return found


def _label_bounds(image: Image.Image, language: str = "eng+pol"):
    data = pytesseract.image_to_data(image, lang=language, config="--psm 11",
                                     output_type=Output.DICT)
    lines = {}
    for i, raw in enumerate(data.get("text", [])):
        text = str(raw).strip()
        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError, KeyError):
            confidence = -1
        if not text or confidence < 45:
            continue
        key = (int(data.get("block_num", [0]*len(data["text"]))[i]),
               int(data.get("par_num", [0]*len(data["text"]))[i]),
               int(data.get("line_num", [0]*len(data["text"]))[i]))
        lines.setdefault(key, []).append((text, int(data["left"][i]), int(data["top"][i]),
                                           int(data["width"][i]), int(data["height"][i])))
    output = []
    for words in lines.values():
        words.sort(key=lambda word: word[1])
        joined = _norm(" ".join(word[0] for word in words))
        x0=min(w[1] for w in words); y0=min(w[2] for w in words)
        x1=max(w[1]+w[3] for w in words); y1=max(w[2]+w[4] for w in words)
        line_confidence = sum(
            max(0.0, float(data["conf"][i])) for i in range(len(data["text"]))
            if str(data["text"][i]).strip()
            and (int(data.get("block_num", [0]*len(data["text"]))[i]),
                 int(data.get("par_num", [0]*len(data["text"]))[i]),
                 int(data.get("line_num", [0]*len(data["text"]))[i])) == key
        ) / max(1, len(words))
        output.append((joined,(x0,y0,x1,y1),min(1.0,line_confidence/100.0)))
    return output


def detect_purchase_dialog(image: Image.Image, language: str = "eng+pol") -> PurchaseDialog | None:
    labels = _label_bounds(image, language)

    def label_record(predicate):
        for record in labels:
            # Three-field records carry real Tesseract confidence. Two-field
            # records are accepted only for older callers/tests and are treated
            # conservatively as untrusted rather than receiving invented certainty.
            if len(record) >= 3:
                text, bounds, confidence = record[0], record[1], float(record[2])
            else:
                text, bounds, confidence = record[0], record[1], 0.0
            if predicate(text):
                return bounds, confidence
        return None

    confirm_record = label_record(lambda text: "potwierdz zakup" in text)
    back_record = label_record(lambda text: text == "wroc" or "kliknij aby wrocic" in text)
    if confirm_record is None or back_record is None:
        return None
    confirm_label, confirm_ocr_confidence = confirm_record
    back_label, back_ocr_confidence = back_record
    if min(confirm_ocr_confidence, back_ocr_confidence) < 0.85:
        return None
    if confirm_label is None or back_label is None:
        return None

    greens = _components(image, "green")
    reds = _components(image, "red")
    if len(greens) != 1 or len(reds) != 1:
        return None
    gx,gy,gw,gh,ga = greens[0]
    rx,ry,rw,rh,ra = reds[0]
    green_center=(gx+gw//2,gy+gh//2)
    red_center=(rx+rw//2,ry+rh//2)
    if green_center[0] >= red_center[0]:
        return None
    if abs(green_center[1]-red_center[1]) > max(24,int(image.height*.035)):
        return None

    def near(label, center, bounds):
        lx0,ly0,lx1,ly1=label
        bx0,by0,bx1,by1=bounds
        # The label must sit in the same button column, not merely anywhere
        # on the confirmation screen.
        label_x=(lx0+lx1)//2
        label_y=(ly0+ly1)//2
        # Keep OCR text tightly associated with its own wool button. The old
        # 130/150 px fallback could accept unrelated labels elsewhere in the
        # dialog, which is unsafe for any future click automation.
        return (abs(label_x-center[0]) <= max(90,(bx1-bx0)*1.5)
                and abs(label_y-center[1]) <= max(105,(by1-by0)*2.5))

    if not near(confirm_label,green_center,(gx,gy,gx+gw,gy+gh)):
        return None
    if not near(back_label,red_center,(rx,ry,rx+rw,ry+rh)):
        return None
    balance=min(ga,ra)/max(1,max(ga,ra))
    # Confidence is grounded in the actual OCR word confidence, then reduced
    # by disagreement between the two independently segmented controls.
    confidence=min(confirm_ocr_confidence,back_ocr_confidence)*balance
    if confidence < .85:
        return None
    return PurchaseDialog(
        PurchaseControl(green_center,(gx,gy,gx+gw,gy+gh),"green"),
        PurchaseControl(red_center,(rx,ry,rx+rw,ry+rh),"red"),
        confidence, "Potwierdź zakup", "Wróć"
    )



def purchase_dialogs_stable(first: PurchaseDialog | None,
                            second: PurchaseDialog | None,
                            max_center_delta: int = 8,
                            max_bounds_delta: int = 12) -> PurchaseDialog | None:
    """Accept a dialog only when two consecutive captures agree closely.

    This is a read-only stability gate. It does not click or imply that a
    purchase is safe to execute; it only reduces transient OCR/color matches.
    """
    if first is None or second is None:
        return None
    if first.confidence < 0.85 or second.confidence < 0.85:
        return None
    if _norm(first.confirm_label) != _norm(second.confirm_label):
        return None
    if _norm(first.back_label) != _norm(second.back_label):
        return None
    if _norm(second.confirm_label) != "potwierdz zakup" or _norm(second.back_label) != "wroc":
        return None
    if first.confirm.color != "green" or second.confirm.color != "green":
        return None
    if first.back.color != "red" or second.back.color != "red":
        return None

    def close(a: PurchaseControl, b: PurchaseControl) -> bool:
        if any(abs(x-y) > max_center_delta for x, y in zip(a.center, b.center)):
            return False
        return all(abs(x-y) <= max_bounds_delta for x, y in zip(a.bounds, b.bounds))

    if not close(first.confirm, second.confirm) or not close(first.back, second.back):
        return None
    if second.confirm.center[0] >= second.back.center[0]:
        return None
    if abs(second.confirm.center[1] - second.back.center[1]) > max_center_delta * 2:
        return None
    return PurchaseDialog(second.confirm, second.back,
                          min(first.confidence, second.confidence),
                          second.confirm_label, second.back_label)
