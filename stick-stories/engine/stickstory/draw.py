"""Procedural 16:9 white-ground ink & stick-figure panel illustrator (2360x1328 oversampled)."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

INK = (20, 20, 24)
WHITE = (255, 255, 255)
ROCK = (107, 114, 128)
ROCK_DARK = (75, 85, 99)
GRASS = (74, 163, 82)
AMBER = (245, 158, 11)
GLOW = (254, 240, 138)


def _hex_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def _font(sz: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    here = Path(__file__).resolve().parent.parent
    cands = [
        here / "fonts" / "Montserrat-ExtraBold.ttf",
        here.parents[1] / "cutaway-3d" / "engine" / "assets" / "Montserrat-ExtraBold.ttf",
    ]
    for c in cands:
        if c.exists():
            return ImageFont.truetype(str(c), sz)
    return ImageFont.load_default()


def _stick_person(dr: ImageDraw.ImageDraw, x: int, y: int, scale: float = 1.0, pose: str = "stand", shirt: tuple[int, int, int] = (59, 130, 246)) -> None:
    """Draws an expressive round-head stick character with a clean pastel torso vest and crisp ink limbs."""
    lw = max(4, int(round(8 * scale)))
    r = int(round(36 * scale))
    head_cy = y - int(round(190 * scale))
    neck_y = head_cy + r
    hip_y = y - int(round(78 * scale))

    if pose == "sleep":
        # Lying horizontally on cot
        bx0, by0 = x - int(80 * scale), y - int(36 * scale)
        dr.ellipse([bx0 - r, by0 - r, bx0 + r, by0 + r], fill=WHITE, outline=INK, width=lw)
        dr.line([bx0 - int(12 * scale), by0 - int(5 * scale), bx0 - int(4 * scale), by0 - int(5 * scale)], fill=INK, width=max(3, lw // 2))
        dr.rounded_rectangle([bx0 + r, by0 - int(20 * scale), bx0 + r + int(115 * scale), by0 + int(20 * scale)], radius=10, fill=shirt, outline=INK, width=lw)
        dr.line([bx0 + r + int(115 * scale), by0, bx0 + r + int(185 * scale), by0 + int(8 * scale)], fill=INK, width=lw)
        return

    # Torso pill + ink spine
    tw = int(round(26 * scale))
    dr.rounded_rectangle([x - tw, neck_y + 4, x + tw, hip_y], radius=int(12 * scale), fill=shirt, outline=INK, width=lw)

    # Head + minimal eyes
    dr.ellipse([x - r, head_cy - r, x + r, head_cy + r], fill=WHITE, outline=INK, width=lw)
    ey = head_cy - int(6 * scale) if pose == "look_up" else head_cy - int(2 * scale)
    for sx in (-1, 1):
        ex = x + sx * int(11 * scale)
        dr.ellipse([ex - int(4 * scale), ey - int(5 * scale), ex + int(4 * scale), ey + int(5 * scale)], fill=INK)

    # Legs
    if pose == "sit_desk":
        dr.line([x, hip_y, x + int(46 * scale), hip_y + int(10 * scale)], fill=INK, width=lw)
        dr.line([x + int(46 * scale), hip_y + int(10 * scale), x + int(48 * scale), y], fill=INK, width=lw)
    elif pose == "walk":
        dr.line([x - int(8 * scale), hip_y, x - int(36 * scale), y], fill=INK, width=lw)
        dr.line([x + int(8 * scale), hip_y, x + int(40 * scale), y], fill=INK, width=lw)
    elif pose == "rope":
        dr.line([x - int(8 * scale), hip_y, x - int(24 * scale), y - int(18 * scale)], fill=INK, width=lw)
        dr.line([x + int(8 * scale), hip_y, x + int(22 * scale), y], fill=INK, width=lw)
    else:
        dr.line([x - int(10 * scale), hip_y, x - int(22 * scale), y], fill=INK, width=lw)
        dr.line([x + int(10 * scale), hip_y, x + int(22 * scale), y], fill=INK, width=lw)

    # Arms
    sh_y = neck_y + int(18 * scale)
    if pose == "cheer":
        dr.line([x - tw, sh_y, x - int(64 * scale), sh_y - int(58 * scale)], fill=INK, width=lw)
        dr.line([x + tw, sh_y, x + int(64 * scale), sh_y - int(58 * scale)], fill=INK, width=lw)
    elif pose == "point":
        dr.line([x - tw, sh_y, x - int(40 * scale), sh_y + int(42 * scale)], fill=INK, width=lw)
        dr.line([x + tw, sh_y, x + int(82 * scale), sh_y - int(16 * scale)], fill=INK, width=lw)
    elif pose == "rope":
        dr.line([x - tw, sh_y, x, sh_y - int(62 * scale)], fill=INK, width=lw)
        dr.line([x + tw, sh_y, x, sh_y - int(36 * scale)], fill=INK, width=lw)
    elif pose == "sit_desk":
        dr.line([x + tw, sh_y, x + int(68 * scale), sh_y + int(28 * scale)], fill=INK, width=lw)
    else:
        dr.line([x - tw, sh_y, x - int(44 * scale), sh_y + int(48 * scale)], fill=INK, width=lw)
        dr.line([x + tw, sh_y, x + int(44 * scale), sh_y + int(48 * scale)], fill=INK, width=lw)


def _label_banner(dr: ImageDraw.ImageDraw, text: str, x: int, y: int, accent: tuple[int, int, int]) -> None:
    if not text:
        return
    f = _font(34)
    bb = dr.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 26, 14
    dr.rounded_rectangle([x, y, x + tw + pad_x * 2, y + th + pad_y * 2], radius=12, fill=WHITE, outline=INK, width=5)
    dr.rectangle([x, y, x + 12, y + th + pad_y * 2], fill=accent)
    dr.text((x + pad_x + 4, y + pad_y - 2), text, fill=INK, font=f)


def draw_panel(panel: dict, pw: int = 2360, ph: int = 1328) -> Image.Image:
    sc = panel["scene"]
    preset = sc["preset"]
    accent = _hex_rgb(sc.get("accent", "#3B82F6"))
    pose = sc.get("pose", "stand")
    label = sc.get("label", "")
    day = sc.get("day")

    im = Image.new("RGB", (pw, ph), WHITE)
    dr = ImageDraw.Draw(im)

    if preset == "surface_entry":
        gy = int(ph * 0.68)
        dr.rectangle([0, gy, pw, ph], fill=(238, 242, 246))
        dr.rectangle([0, gy, pw, gy + 18], fill=GRASS)
        dr.line([0, gy, pw, gy], fill=INK, width=7)
        # Cave shaft opening + tripod rig
        sx = int(pw * 0.62)
        dr.ellipse([sx - 130, gy - 26, sx + 130, gy + 36], fill=(35, 38, 46), outline=INK, width=7)
        dr.line([sx - 150, gy, sx, gy - 280], fill=INK, width=8)
        dr.line([sx + 150, gy, sx, gy - 280], fill=INK, width=8)
        dr.line([sx, gy - 280, sx, gy + 30], fill=AMBER, width=6)
        _stick_person(dr, int(pw * 0.38), gy, scale=1.35, pose=pose, shirt=accent)
        _stick_person(dr, int(pw * 0.25), gy, scale=1.25, pose="stand", shirt=(156, 163, 175))

    elif preset == "shaft_descent":
        # Vertical limestone shaft cross-section on pure white margin
        lx, rx = int(pw * 0.30), int(pw * 0.70)
        dr.rectangle([lx - 220, 80, lx, ph - 80], fill=(229, 231, 235), outline=INK, width=6)
        dr.rectangle([rx, 80, rx + 220, ph - 80], fill=(229, 231, 235), outline=INK, width=6)
        dr.rectangle([lx, 80, rx, ph - 80], fill=(248, 250, 252), outline=INK, width=6)
        cx = (lx + rx) // 2
        dr.line([cx, 80, cx, ph - 120], fill=AMBER, width=7)
        _stick_person(dr, cx, int(ph * 0.56), scale=1.35, pose="rope", shirt=accent)
        # Depth ticks
        f_sm = _font(26)
        for idx, dp in enumerate(("100 FT", "250 FT", "440 FT")):
            ty = 240 + idx * 340
            dr.line([rx, ty, rx + 36, ty], fill=INK, width=5)
            dr.text((rx + 48, ty - 16), dp, fill=INK, font=f_sm)

    elif preset == "cutaway_cave":
        # Full underground cross-section diagram: surface above, 440ft shaft, chamber below
        sy = int(ph * 0.24)
        dr.rectangle([120, sy, pw - 120, ph - 90], fill=(236, 239, 244), outline=INK, width=6)
        dr.rectangle([120, sy - 16, pw - 120, sy], fill=GRASS, outline=INK, width=5)
        # Shaft + chamber cutout in crisp white
        cx = int(pw * 0.46)
        dr.rectangle([cx - 55, sy, cx + 55, int(ph * 0.64)], fill=WHITE, outline=INK, width=5)
        dr.rounded_rectangle([cx - 380, int(ph * 0.58), cx + 480, int(ph * 0.86)], radius=90, fill=WHITE, outline=INK, width=6)
        dr.line([cx, sy - 60, cx, int(ph * 0.86)], fill=AMBER, width=5)
        # Tiny tent + stick explorer inside chamber
        ty = int(ph * 0.86)
        dr.polygon([(cx + 120, ty), (cx + 230, ty - 130), (cx + 340, ty)], fill=(254, 215, 170), outline=INK, width=5)
        _stick_person(dr, cx - 120, ty, scale=0.88, pose=pose, shirt=accent)

    elif preset == "tent_camp":
        fy = int(ph * 0.78)
        # Cave arch silhouette on crisp white interior
        dr.arc([140, 90, pw - 140, fy * 2 - 140], start=180, end=0, fill=INK, width=8)
        dr.line([120, fy, pw - 120, fy], fill=INK, width=8)
        # Tent + crate + lamp glow
        tx = int(pw * 0.62)
        dr.polygon([(tx - 260, fy), (tx, fy - 330), (tx + 260, fy)], fill=(253, 230, 138), outline=INK, width=7)
        dr.polygon([(tx - 75, fy), (tx, fy - 190), (tx + 75, fy)], fill=(65, 55, 45), outline=INK, width=5)
        dr.ellipse([int(pw * 0.36) - 110, fy - 420, int(pw * 0.36) + 110, fy - 200], fill=GLOW)
        _stick_person(dr, int(pw * 0.36), fy, scale=1.42, pose=pose, shirt=accent)

    elif preset == "desk_log":
        fy = int(ph * 0.78)
        dr.line([180, fy, pw - 180, fy], fill=INK, width=8)
        dx = int(pw * 0.44)
        # Desk + notebook + rotary phone link to surface
        dr.rectangle([dx, fy - 190, dx + 520, fy - 165], fill=(209, 213, 219), outline=INK, width=6)
        dr.line([dx + 40, fy - 165, dx + 40, fy], fill=INK, width=7)
        dr.line([dx + 480, fy - 165, dx + 480, fy], fill=INK, width=7)
        # Desk lamp + notebook
        dr.polygon([(dx + 360, fy - 310), (dx + 430, fy - 250), (dx + 310, fy - 230)], fill=GLOW, outline=INK, width=5)
        dr.line([dx + 430, fy - 190, dx + 430, fy - 290], fill=INK, width=6)
        dr.rectangle([dx + 120, fy - 220, dx + 250, fy - 190], fill=WHITE, outline=INK, width=5)
        _stick_person(dr, dx - 55, fy, scale=1.42, pose="sit_desk", shirt=accent)

    elif preset == "clock_drift":
        # Split comparison: Surface Calendar vs Cave Perceived Cycle (48-hour body clock)
        sc_k = pw / 2360.0
        mid = pw // 2
        dr.line([mid, int(180 * sc_k), mid, ph - int(140 * sc_k)], fill=INK, width=max(3, int(6 * sc_k)))
        f_big = _font(max(18, int(round(38 * sc_k))))
        cy, r = int(ph * 0.58), int(205 * sc_k)
        for cx, title_t, col_c, ang in [
            (int(pw * 0.27), "SURFACE REALITY (24H)", INK, 60),
            (int(pw * 0.73), "CAVE BODY CLOCK (48H)", accent, 205),
        ]:
            bb = dr.textbbox((0, 0), title_t, font=f_big)
            dr.text((cx - (bb[2] - bb[0]) // 2, cy - r - int(74 * sc_k)), title_t, fill=col_c, font=f_big)
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=col_c, width=max(4, int(9 * sc_k)))
            rad = math.radians(ang)
            dr.line([cx, cy, cx + int(140 * sc_k * math.cos(rad)), cy - int(140 * sc_k * math.sin(rad))], fill=col_c, width=max(4, int(9 * sc_k)))
            dr.line([cx, cy, cx + int(88 * sc_k * math.cos(rad * 0.4)), cy - int(88 * sc_k * math.sin(rad * 0.4))], fill=INK, width=max(4, int(9 * sc_k)))

    elif preset == "isolation_sleep":
        fy = int(ph * 0.76)
        dr.line([200, fy, pw - 200, fy], fill=INK, width=8)
        # Cot + sleeping explorer + electrode leads to recorder box
        cx = int(pw * 0.48)
        dr.rectangle([cx - 210, fy - 78, cx + 240, fy - 52], fill=(229, 231, 235), outline=INK, width=6)
        dr.line([cx - 180, fy - 52, cx - 180, fy], fill=INK, width=7)
        dr.line([cx + 210, fy - 52, cx + 210, fy], fill=INK, width=7)
        _stick_person(dr, cx - 70, fy - 52, scale=1.35, pose="sleep", shirt=accent)
        dr.rounded_rectangle([cx + 340, fy - 190, cx + 520, fy], radius=12, fill=(243, 244, 246), outline=INK, width=6)
        dr.line([cx - 150, fy - 100, cx + 340, fy - 140], fill=(239, 68, 68), width=4)

    else:  # rescue_beam
        fy = int(ph * 0.80)
        dr.line([160, fy, pw - 160, fy], fill=INK, width=8)
        cx = pw // 2
        # Bright golden rescue beam pouring down from shaft
        dr.polygon([(cx - 95, 80), (cx + 95, 80), (cx + 340, fy), (cx - 340, fy)], fill=GLOW)
        dr.line([cx, 80, cx, fy - 120], fill=AMBER, width=7)
        _stick_person(dr, cx, fy, scale=1.45, pose="cheer", shirt=accent)

    banner_txt = label
    if day is not None and f"DAY {day}" not in banner_txt.upper():
        banner_txt = f"{banner_txt}  ·  DAY {day}" if banner_txt else f"DAY {day}"
    if banner_txt:
        _label_banner(dr, banner_txt.upper(), 110, 88, accent)

    return im
