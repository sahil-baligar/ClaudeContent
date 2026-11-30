"""Menu/recap 2x2 grids, Pixelify Sans outlined captions with adaptive dark halo, option cards, and tier stamps."""
import math
import os
import textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "PixelifySans-Bold.ttf")

TIER_COLORS = {
    "SAFE": (110, 230, 150),
    "STORY": (130, 205, 255),
    "MEDIUM": (255, 205, 90),
    "DANGEROUS": (255, 95, 85),
}

_FONT_CACHE = {}
_SPRITE_CACHE = {}


def get_font(px):
    px = max(10, int(round(px)))
    if px not in _FONT_CACHE:
        _FONT_CACHE[px] = ImageFont.truetype(FONT_PATH, px)
    return _FONT_CACHE[px]


def _sprite(txt, px, fill, stroke, spacing):
    key = (txt, int(round(px)), tuple(fill), int(round(stroke)), int(round(spacing)))
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]
    f = get_font(px)
    stroke = max(2, int(round(stroke)))
    pad = stroke * 2 + 36
    tmp = ImageDraw.Draw(Image.new("L", (8, 8)))
    x0, y0, x1, y1 = tmp.multiline_textbbox((0, 0), txt, font=f, anchor="la", align="center",
                                            spacing=spacing, stroke_width=stroke)
    w, h = int(x1 - x0 + 2 * pad), int(y1 - y0 + 2 * pad)
    org = (int(pad - x0), int(pad - y0))
    sh = max(3, stroke)
    body = Image.new("RGBA", (w, h + sh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.multiline_text((org[0] + sh * 0.6, org[1] + sh), txt, font=f, fill=(8, 8, 12, 235),
                      align="center", spacing=spacing, stroke_width=stroke, stroke_fill=(8, 8, 12, 235))
    bd.multiline_text(org, txt, font=f, fill=tuple(fill) + (255,),
                      align="center", spacing=spacing, stroke_width=stroke, stroke_fill=(10, 10, 14, 255))
    m = Image.new("L", (w, h + sh), 0)
    ImageDraw.Draw(m).multiline_text(org, txt, font=f, fill=255, align="center",
                                     spacing=spacing, stroke_width=stroke + 8, stroke_fill=255)
    m = m.filter(ImageFilter.GaussianBlur(15))
    halo = Image.new("RGBA", m.size, (0, 0, 0, 255))
    halo.putalpha(m)
    _SPRITE_CACHE[key] = (halo, body)
    return halo, body


def stext(lay, xy, txt, px, fill=(255, 255, 255), alpha=1.0, stroke=4, spacing=8, base=None):
    """Draw outlined pixel text with hard drop shadow and adaptive luminance halo onto RGBA layer `lay`."""
    a = max(0.0, min(1.0, float(alpha)))
    if a <= 0.005 or not txt:
        return
    halo, body = _sprite(txt, px, fill, stroke, spacing)
    W, H = lay.size
    x = int(round(xy[0] - body.width / 2))
    y = int(round(xy[1] - halo.height / 2))
    ha = 0.56
    if base is not None:
        bx0, by0 = max(0, x), max(0, y)
        bx1, by1 = min(W, x + body.width), min(H, y + halo.height)
        if bx1 > bx0 and by1 > by0:
            lum = float(np.asarray(base.crop((bx0, by0, bx1, by1)).convert("L"), dtype=np.float32).mean())
            ha = 0.50 + 0.42 * min(1.0, max(0.0, (lum - 90.0) / 110.0))
    hh = halo.copy()
    hh.putalpha(hh.getchannel("A").point(lambda v: int(v * ha * a)))
    lay.alpha_composite(hh, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
    bb = body if a >= 0.999 else body.copy()
    if a < 0.999:
        bb.putalpha(bb.getchannel("A").point(lambda v: int(v * a)))
    lay.alpha_composite(bb, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def make_tile(im_rgb, kind, tw, th, lowpixel=False):
    s = max(tw / im_rgb.width, th / im_rgb.height)
    im = im_rgb.resize((max(tw, round(im_rgb.width * s)), max(th, round(im_rgb.height * s))), Image.LANCZOS)
    x0, y0 = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((x0, y0, x0 + tw, y0 + th)).convert("RGBA")
    if lowpixel:
        im = im.resize((max(16, tw // 5), max(16, th // 5)), Image.BOX).resize((tw, th), Image.NEAREST)
    m = Image.new("L", (tw * 4, th * 4), 0)
    d = ImageDraw.Draw(m)
    if kind == "planets":
        d.ellipse((0, 0, tw * 4 - 1, th * 4 - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, tw * 4 - 1, th * 4 - 1), radius=tw * 2, fill=255)
        d.rectangle((0, th * 2, tw * 4, th * 4), fill=255)
    im.putalpha(m.resize((tw, th), Image.LANCZOS))
    return im


class MenuBoard:
    """Floating 2x2 arched-door or planet-sphere selection & recap board."""

    def __init__(self, spec, option_images, size=(1080, 1920), lowpixel=False):
        self.W, self.H = size
        self.S = self.W / 720.0
        self.kind = spec["kind"]
        self.opts = spec["options"]
        rng = np.random.RandomState(7)
        bg = np.zeros((self.H, self.W, 3), np.float32) + 10.0
        if self.kind == "planets":
            for _ in range(220):
                sx, sy = rng.randint(0, self.W), rng.randint(0, self.H)
                bg[sy:sy + 2, sx:sx + 2] = rng.randint(70, 205)
        else:
            bg += 10.0 * (1.0 - np.linspace(0.0, 1.0, self.H)[:, None, None])
        self.bg = Image.fromarray(bg.clip(0, 255).astype(np.uint8))
        self.tw = int((276 if self.kind == "planets" else 220) * self.S)
        self.th = int((276 if self.kind == "planets" else 316) * self.S)
        self.cx = [int(180 * self.S), int(540 * self.S), int(180 * self.S), int(540 * self.S)]
        cy_base = [480, 480, 930, 930] if self.kind == "planets" else [465, 465, 955, 955]
        self.cy = [int(y * (self.H / 1280.0)) for y in cy_base]
        pad_g = int(40 * self.S)
        self.pad_g = pad_g
        self.tiles = []
        for i in range(4):
            tl = make_tile(option_images[i], self.kind, self.tw, self.th, lowpixel=lowpixel)
            gm = Image.new("L", (self.tw + 2 * pad_g, self.th + 2 * pad_g), 0)
            gd = ImageDraw.Draw(gm)
            if self.kind == "planets":
                gd.ellipse((int(pad_g * 0.7), int(pad_g * 0.7), self.tw + int(pad_g * 1.3), self.th + int(pad_g * 1.3)), fill=115)
            else:
                gd.rounded_rectangle((int(pad_g * 0.7), int(pad_g * 0.7), self.tw + int(pad_g * 1.3), self.th + int(pad_g * 1.3)),
                                     radius=self.tw // 2, fill=95)
                gd.rectangle((int(pad_g * 0.7), self.th // 2, self.tw + int(pad_g * 1.3), self.th + int(pad_g * 1.3)), fill=95)
            gm = gm.filter(ImageFilter.GaussianBlur(int(18 * self.S)))
            col = Image.new("RGBA", gm.size, (150, 172, 214, 255))
            col.putalpha(gm)
            self.tiles.append((tl, col))

    def frame(self, t, head=None, sub=None, recap=False, pop=1.0):
        S = self.S
        im = self.bg.copy().convert("RGBA")
        d = ImageDraw.Draw(im)
        for i, (tl, glow) in enumerate(self.tiles):
            ox = 15.0 * S * math.sin(t * 1.35 + i * 1.7)
            oy = 18.0 * S * math.sin(t * 1.08 + i * 2.3)
            x = int(self.cx[i] - tl.width / 2 + ox)
            y = int(self.cy[i] - tl.height / 2 + oy)
            im.alpha_composite(glow, (x - self.pad_g, y - self.pad_g))
            im.alpha_composite(tl, (x, y))
            if self.kind == "doors":
                r_out = tl.width // 2 + int(5 * S)
                d.rounded_rectangle((x - int(5 * S), y - int(5 * S), x + tl.width + int(4 * S), y + tl.height + int(4 * S)),
                                    radius=r_out, outline=(72, 54, 38, 255), width=max(3, int(6 * S)))
            ly = int(self.cy[i] + tl.height / 2 + 32 * S + oy)
            stext(im, (self.cx[i], ly), f"{i + 1:02d}", 34 * S, stroke=3 * S)
            if recap:
                tier = self.opts[i]["tier"]
                lbl = self.opts[i].get("label") or tier
                stext(im, (self.cx[i], ly + int(38 * S)), lbl.upper(), 26 * S,
                      fill=TIER_COLORS.get(tier, (255, 255, 255)), stroke=3 * S)
        if head:
            stext(im, (self.W / 2, 0.105 * self.H), "\n".join(textwrap.wrap(head, 20)), 56 * S, alpha=pop, stroke=4 * S)
        if sub:
            stext(im, (self.W / 2, 0.105 * self.H + 66 * S), "\n".join(textwrap.wrap(sub, 28)), 31 * S, alpha=pop, stroke=3 * S)
        return im.convert("RGB")
