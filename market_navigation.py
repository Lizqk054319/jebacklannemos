from __future__ import annotations
"""Strict, read-only locator for visible red/green market navigation buttons."""
from dataclasses import dataclass
from PIL import Image
@dataclass(frozen=True)
class ButtonPair:
    previous: tuple[int,int]
    next: tuple[int,int]
    confidence: float
def _components(image,kind):
    scale=2; im=image.convert("RGB").resize((max(1,image.width//scale),max(1,image.height//scale)))
    w,h=im.size; px=im.load(); y0=int(h*.68); seen=bytearray(w*h); out=[]
    def ok(r,g,b): return (g>=105 and g>r*1.35 and g>b*1.12) if kind=="green" else (r>=115 and r>g*1.35 and r>b*1.25)
    for y in range(y0,h):
        for x in range(w):
            p=y*w+x
            if seen[p]: continue
            seen[p]=1; r,g,b=px[x,y]
            if not ok(r,g,b): continue
            q=[(x,y)]; head=0; x0=x1=x; yy0=yy1=y; area=0
            while head<len(q):
                cx,cy=q[head]; head+=1; area+=1; x0=min(x0,cx); x1=max(x1,cx); yy0=min(yy0,cy); yy1=max(yy1,cy)
                for ny in range(max(y0,cy-1),min(h,cy+2)):
                    for nx in range(max(0,cx-1),min(w,cx+2)):
                        z=ny*w+nx
                        if seen[z]: continue
                        seen[z]=1; rr,gg,bb=px[nx,ny]
                        if ok(rr,gg,bb): q.append((nx,ny))
            bw=x1-x0+1; bh=yy1-yy0+1
            if 35<=area<=5000 and 7<=bw<=90 and 7<=bh<=90 and .62<=bw/max(1,bh)<=1.62: out.append((x0*2,yy0*2,bw*2,bh*2,area))
    return out
def detect_navigation_buttons(image):
    greens=_components(image,"green"); reds=_components(image,"red")
    if len(greens)!=1 or len(reds)!=1: return None
    gx,gy,gw,gh,ga=greens[0]; rx,ry,rw,rh,ra=reds[0]
    green=(gx+gw//2,gy+gh//2); red=(rx+rw//2,ry+rh//2)
    if red[0]>=green[0] or abs(red[1]-green[1])>max(18,int(image.height*.025)): return None
    gap=green[0]-red[0]; avg=(rw+gw)/2
    if not 2.0*avg<=gap<=4.0*avg or min(ra,ga)/max(ra,ga)<.35: return None
    return ButtonPair(red,green,min(.99,.72+.2*min(ra,ga)/max(ra,ga)))


def detect_market_navigation(image: Image.Image, market_confirmed: bool = False):
    """Return page controls only after the caller independently confirms the market UI."""
    if not market_confirmed:
        return None
    return detect_navigation_buttons(image)
