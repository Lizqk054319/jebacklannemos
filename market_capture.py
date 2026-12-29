from __future__ import annotations
from dataclasses import dataclass
import mss
from PIL import Image, ImageOps, ImageEnhance
import pytesseract

@dataclass(frozen=True)
class ScreenRegion:
    left:int
    top:int
    width:int
    height:int
    def validate(self):
        if self.width < 40 or self.height < 40:
            raise ValueError("Zaznaczony obszar jest za mały.")
    def as_dict(self):
        return {"left":self.left,"top":self.top,"width":self.width,"height":self.height}
    @classmethod
    def from_dict(cls,d):
        r=cls(int(d["left"]),int(d["top"]),int(d["width"]),int(d["height"]))
        r.validate()
        return r

def capture_desktop():
    with mss.mss() as s:
        b=s.monitors[0]
        shot=s.grab(b)
        return Image.frombytes("RGB",shot.size,shot.rgb),(b["left"],b["top"])

def capture_tooltip_near(x,y,width=720,height=520):
    with mss.mss() as s:
        b=s.monitors[0]
        left=max(b["left"],x-100); top=max(b["top"],y-70)
        right=min(b["left"]+b["width"],x+width-100)
        bottom=min(b["top"]+b["height"],y+height-70)
        shot=s.grab({"left":left,"top":top,"width":right-left,"height":bottom-top})
    return Image.frombytes("RGB",shot.size,shot.rgb)

def ocr_image(image,language="eng+pol"):
    image=ImageOps.grayscale(image)
    image=ImageEnhance.Contrast(image).enhance(1.8)
    image=ImageEnhance.Sharpness(image).enhance(1.5)
    image=image.resize((image.width*2,image.height*2))
    return pytesseract.image_to_string(image,lang=language,config="--psm 6")


def missing_ocr_languages(installed, required=("eng", "pol")):
    """Return required Tesseract language packs that are not installed."""
    available = {str(language).strip() for language in installed}
    return tuple(language for language in required if language not in available)


def tessdata_path_for_executable(executable):
    """Return the adjacent tessdata directory for a portable Tesseract binary."""
    from pathlib import Path
    if not executable:
        return None
    candidate = Path(executable).expanduser().parent / "tessdata"
    return str(candidate.resolve()) if candidate.is_dir() else None
