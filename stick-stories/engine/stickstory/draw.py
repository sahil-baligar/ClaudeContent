"""Procedural 16:9 illustrated stick-figure & cutaway diagram renderer (2360x1328 oversampled, 30fps animated)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

INK = (20, 20, 24)
WHITE = (255, 255, 255)
SKY_TOP = (125, 196, 248)
SKY_LOW = (178, 222, 252)
GRASS = (88, 168, 74)
GRASS_DARK = (62, 132, 52)
EARTH_A = (126, 86, 58)
EARTH_B = (104, 70, 46)
EARTH_C = (84, 56, 38)
CAVE_BG = (42, 46, 56)
CAVE_WALL = (58, 64, 78)
WOOD_TOP = (176, 124, 78)
WOOD_SIDE = (142, 96, 58)
WOOD_DARK = (108, 72, 42)
VEST_TAN = (212, 188, 138)
HAT_TAN = (198, 172, 118)
AMBER = (245, 158, 11)
GLOW_OUTER = (254, 243, 176)
GLOW_INNER = (254, 249, 208)

_FONT_CACHE: dict[int, ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def hex_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def get_font(sz: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if sz in _FONT_CACHE:
        return _FONT_CACHE[sz]
    here = Path(__file__).resolve().parent.parent
    cands = [
        here / "fonts" / "Montserrat-ExtraBold.ttf",
        here.parents[1] / "cutaway-3d" / "engine" / "assets" / "Montserrat-ExtraBold.ttf",
    ]
    for c in cands:
        if c.exists():
            f = ImageFont.truetype(str(c), sz)
            _FONT_CACHE[sz] = f
            return f
    f = ImageFont.load_default()
    _FONT_CACHE[sz] = f
    return f


def _joint_limb(
    dr: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    lw: int,
    col: tuple[int, int, int] = INK,
) -> None:
    x0, y0 = int(round(p0[0])), int(round(p0[1]))
    x1, y1 = int(round(p1[0])), int(round(p1[1]))
    x2, y2 = int(round(p2[0])), int(round(p2[1]))
    dr.line([x0, y0, x1, y1], fill=col, width=lw)
    dr.line([x1, y1, x2, y2], fill=col, width=lw)
    jr = max(2, lw // 2)
    dr.ellipse([x1 - jr, y1 - jr, x1 + jr, y1 + jr], fill=col)


def draw_stick_actor(
    dr: ImageDraw.ImageDraw,
    x: float,
    y: float,
    scale: float = 1.8,
    pose: str = "stand",
    vest: tuple[int, int, int] = VEST_TAN,
    t_s: float = 0.0,
    talk: float = 0.0,
    hat: str | None = "safari",
    facing: int = 1,
    mood: str = "focused",
) -> None:
    """Draws an expressive round-head stick character with collared vest, animated joints, blinking eyes, and speech mouth."""
    lw = max(5, int(round(7.5 * scale)))
    r = int(round(62 * scale))
    bob = math.sin(t_s * 3.4) * 4.0 * scale if pose not in ("sleep", "sit_desk") else math.sin(t_s * 2.2) * 2.0 * scale

    if pose == "sleep":
        # Lying on cot with rising/falling chest and closed peaceful eyes
        breath = math.sin(t_s * 2.1) * 5.0 * scale
        hx = int(round(x - 135 * scale))
        hy = int(round(y - 44 * scale))
        # Torso under blanket
        tx0, ty0 = hx + int(round(r * 0.85)), int(round(y - 54 * scale - max(0.0, breath)))
        tx1, ty1 = hx + int(round(260 * scale)), int(round(y - 6 * scale))
        dr.rounded_rectangle([tx0, ty0, tx1, ty1], radius=int(18 * scale), fill=vest, outline=INK, width=lw)
        # Legs extending to boots
        dr.line([tx1, int(y - 24 * scale), tx1 + int(85 * scale), int(y - 18 * scale)], fill=INK, width=lw)
        dr.ellipse([tx1 + int(78 * scale), int(y - 42 * scale), tx1 + int(102 * scale), int(y - 8 * scale)], fill=INK)
        # Head on pillow
        dr.rounded_rectangle([hx - int(r * 1.15), hy + int(r * 0.45), hx + int(r * 0.9), int(y)], radius=int(12 * scale), fill=WHITE, outline=INK, width=max(4, lw - 2))
        dr.ellipse([hx - r, hy - r, hx + r, hy + r], fill=WHITE, outline=INK, width=lw)
        # Closed curved eyes
        for sx in (-1, 1):
            ex = hx + sx * int(20 * scale)
            ey = hy - int(4 * scale)
            dr.arc([ex - int(11 * scale), ey - int(8 * scale), ex + int(11 * scale), ey + int(8 * scale)], start=15, end=165, fill=INK, width=max(3, lw // 2))
        return

    if pose == "walk":
        stride = math.sin(t_s * 6.8)
        bob = abs(math.cos(t_s * 6.8)) * -9.0 * scale
    else:
        stride = 0.0

    hip_y = y - int(round(128 * scale)) + bob
    neck_y = hip_y - int(round(134 * scale))
    head_cy = neck_y - r + int(round(6 * scale))
    cx = int(round(x))

    # Legs (before torso so vest overlaps cleanly)
    if pose == "sit_desk":
        knee_x = cx + facing * int(68 * scale)
        knee_y = hip_y + int(14 * scale)
        _joint_limb(dr, (cx - 8 * scale, hip_y), (knee_x - 10 * scale, knee_y), (knee_x - 8 * scale, y), lw)
        _joint_limb(dr, (cx + 8 * scale, hip_y), (knee_x + 12 * scale, knee_y), (knee_x + 14 * scale, y), lw)
    elif pose == "walk":
        for side, ph in ((-1, stride), (1, -stride)):
            hip_pt = (cx + side * 10 * scale, hip_y)
            kn_x = cx + facing * (ph * 36 * scale + 8 * scale)
            kn_y = hip_y + 64 * scale - max(0.0, ph) * 14 * scale
            ft_x = cx + facing * (ph * 56 * scale)
            ft_y = y - max(0.0, ph) * 12 * scale
            _joint_limb(dr, hip_pt, (kn_x, kn_y), (ft_x, ft_y), lw)
            dr.line([int(ft_x), int(ft_y), int(ft_x + facing * 22 * scale), int(ft_y)], fill=INK, width=lw)
    elif pose == "rope":
        kick = math.sin(t_s * 5.2) * 18 * scale
        _joint_limb(dr, (cx - 12 * scale, hip_y), (cx - 42 * scale, hip_y + 52 * scale), (cx - 18 * scale, y - 22 * scale + kick), lw)
        _joint_limb(dr, (cx + 12 * scale, hip_y), (cx + 44 * scale, hip_y + 56 * scale), (cx + 16 * scale, y - 8 * scale - kick), lw)
    else:
        sway = math.sin(t_s * 2.4) * 5.0 * scale
        _joint_limb(dr, (cx - 14 * scale, hip_y), (cx - 22 * scale + sway * 0.4, hip_y + 64 * scale), (cx - 30 * scale, y), lw)
        _joint_limb(dr, (cx + 14 * scale, hip_y), (cx + 22 * scale + sway * 0.4, hip_y + 64 * scale), (cx + 30 * scale, y), lw)
        dr.line([int(cx - 30 * scale), int(y), int(cx - 50 * scale), int(y)], fill=INK, width=lw)
        dr.line([int(cx + 30 * scale), int(y), int(cx + 50 * scale), int(y)], fill=INK, width=lw)

    # Explorer collared vest / torso (huynh reference style)
    vw = int(round(44 * scale))
    vy0, vy1 = int(round(neck_y + 6 * scale)), int(round(hip_y + 6 * scale))
    dr.rounded_rectangle([cx - vw, vy0, cx + vw, vy1], radius=int(14 * scale), fill=vest, outline=INK, width=lw)
    # Center placket & pocket detail
    mid_vx = cx + facing * int(4 * scale)
    dr.line([mid_vx, vy0 + int(18 * scale), mid_vx, vy1 - int(4 * scale)], fill=INK, width=max(3, lw // 2))
    # V-neck white undershirt collar
    dr.polygon([(cx - int(16 * scale), vy0), (cx + int(16 * scale), vy0), (mid_vx, vy0 + int(26 * scale))], fill=WHITE, outline=INK, width=max(3, lw // 2))
    px0 = cx - vw + int(10 * scale)
    py0 = vy0 + int(42 * scale)
    dr.rectangle([px0, py0, px0 + int(22 * scale), py0 + int(24 * scale)], outline=INK, width=max(2, lw // 3))

    # Arms
    sh_y = vy0 + int(20 * scale)
    sh_l = (cx - vw, sh_y)
    sh_r = (cx + vw, sh_y)
    if pose == "sit_desk":
        # Left hand holds notebook, right hand actively writes across page
        wr_x = math.sin(t_s * 9.5) * 18 * scale
        wr_y = math.cos(t_s * 19.0) * 4 * scale
        _joint_limb(dr, sh_l, (cx - vw - 34 * scale, sh_y + 52 * scale), (cx - 18 * scale + wr_x, sh_y + 92 * scale + wr_y), lw)
        _joint_limb(dr, sh_r, (cx + vw + 34 * scale, sh_y + 54 * scale), (cx + 36 * scale, sh_y + 94 * scale), lw)
        # Pen in writing hand
        hx_p = int(cx - 18 * scale + wr_x)
        hy_p = int(sh_y + 92 * scale + wr_y)
        dr.line([hx_p - int(16 * scale), hy_p - int(34 * scale), hx_p + int(6 * scale), hy_p + int(6 * scale)], fill=(45, 55, 72), width=max(4, lw - 2))
    elif pose == "cheer":
        pump = math.sin(t_s * 6.5) * 16 * scale
        _joint_limb(dr, sh_l, (cx - vw - 44 * scale, sh_y - 36 * scale), (cx - vw - 64 * scale, sh_y - 98 * scale + pump), lw)
        _joint_limb(dr, sh_r, (cx + vw + 44 * scale, sh_y - 36 * scale), (cx + vw + 64 * scale, sh_y - 98 * scale - pump), lw)
    elif pose == "point":
        gest = math.sin(t_s * 4.5) * 12 * scale
        _joint_limb(dr, sh_l, (cx - vw - 26 * scale, sh_y + 46 * scale), (cx - vw - 18 * scale, sh_y + 92 * scale), lw)
        _joint_limb(dr, sh_r, (cx + vw + 48 * scale, sh_y + 6 * scale), (cx + vw + 112 * scale, sh_y - 24 * scale + gest), lw)
    elif pose == "rope":
        pull = math.sin(t_s * 5.2) * 22 * scale
        _joint_limb(dr, sh_l, (cx - vw - 24 * scale, sh_y - 28 * scale), (cx, sh_y - 84 * scale + pull), lw)
        _joint_limb(dr, sh_r, (cx + vw + 24 * scale, sh_y - 12 * scale), (cx, sh_y - 46 * scale - pull), lw)
    elif pose == "walk":
        sw = math.sin(t_s * 6.8) * 34 * scale
        _joint_limb(dr, sh_l, (cx - vw - 12 * scale - sw * 0.5, sh_y + 46 * scale), (cx - vw - sw, sh_y + 92 * scale), lw)
        _joint_limb(dr, sh_r, (cx + vw + 12 * scale + sw * 0.5, sh_y + 46 * scale), (cx + vw + sw, sh_y + 92 * scale), lw)
    else:
        gest = math.sin(t_s * 3.6) * 10 * scale
        _joint_limb(dr, sh_l, (cx - vw - 28 * scale, sh_y + 48 * scale), (cx - vw - 18 * scale, sh_y + 96 * scale), lw)
        _joint_limb(dr, sh_r, (cx + vw + 32 * scale, sh_y + 38 * scale), (cx + vw + 48 * scale, sh_y + 72 * scale + gest), lw)

    # Big round expressive white head
    hcy = int(round(head_cy))
    dr.ellipse([cx - r, hcy - r, cx + r, hcy + r], fill=WHITE, outline=INK, width=lw)

    # Eyes + periodic natural blink
    blink_phase = (t_s + 0.7) % 2.85
    is_blink = 0.0 <= blink_phase < 0.11
    eye_dx = int(round(21 * scale))
    eye_y = hcy - int(round(10 * scale if pose == "look_up" else 4 * scale))
    er = int(round(13 * scale))
    gaze_x = facing * int(round(4 * scale + math.sin(t_s * 1.9) * 2.5 * scale))
    for sx in (-1, 1):
        ex = cx + sx * eye_dx + facing * int(4 * scale)
        if is_blink:
            dr.line([ex - er, eye_y, ex + er, eye_y], fill=INK, width=max(3, lw // 2))
        else:
            dr.ellipse([ex - er, eye_y - er, ex + er, eye_y + er], fill=WHITE, outline=INK, width=max(3, lw // 2))
            pr = max(3, int(round(4.5 * scale)))
            dr.ellipse([ex + gaze_x - pr, eye_y - pr, ex + gaze_x + pr, eye_y + pr], fill=INK)
        # Eyebrows
        by0 = eye_y - er - int(round(9 * scale))
        if mood == "shocked":
            dr.arc([ex - er, by0 - int(10 * scale), ex + er, by0 + int(6 * scale)], start=195, end=345, fill=INK, width=max(3, lw // 2))
        elif mood == "worried":
            sl = int(6 * scale) * (-sx)
            dr.line([ex - er, by0 - sl, ex + er, by0 + sl], fill=INK, width=max(3, lw // 2))
        else:
            dr.line([ex - er + 2, by0, ex + er - 2, by0 - int(3 * scale)], fill=INK, width=max(3, lw // 2))

    # Mouth (speech-synced or expression)
    my = hcy + int(round(24 * scale))
    mx = cx + facing * int(4 * scale)
    if talk > 0.14:
        mw = int(round((7.5 + 5.5 * min(1.0, talk)) * scale))
        mh = int(round((3.5 + 6.5 * min(1.0, talk)) * scale))
        dr.ellipse([mx - mw, my - mh, mx + mw, my + mh], fill=(125, 42, 42), outline=INK, width=max(3, lw // 2))
    elif mood == "cheer" or pose == "cheer":
        dr.arc([mx - int(20 * scale), my - int(12 * scale), mx + int(20 * scale), my + int(14 * scale)], start=10, end=170, fill=INK, width=max(3, lw // 2))
    elif mood == "shocked":
        dr.ellipse([mx - int(11 * scale), my - int(13 * scale), mx + int(11 * scale), my + int(13 * scale)], fill=(125, 42, 42), outline=INK, width=max(3, lw // 2))
    else:
        dr.line([mx - int(12 * scale), my, mx + int(12 * scale), my], fill=INK, width=max(3, lw // 2))

    # Optional hat / caving helmet
    if hat == "safari":
        brim_y = hcy - int(round(r * 0.72))
        dr.polygon(
            [
                (cx - int(r * 0.85), brim_y),
                (cx - int(r * 0.52), brim_y - int(r * 0.68)),
                (cx + int(r * 0.52), brim_y - int(r * 0.68)),
                (cx + int(r * 0.85), brim_y),
            ],
            fill=HAT_TAN,
            outline=INK,
            width=lw,
        )
        dr.line([cx - int(r * 0.76), brim_y - int(r * 0.16), cx + int(r * 0.76), brim_y - int(r * 0.16)], fill=WOOD_DARK, width=max(4, lw - 2))
        dr.ellipse([cx - int(r * 1.48), brim_y - int(14 * scale), cx + int(r * 1.48), brim_y + int(18 * scale)], fill=HAT_TAN, outline=INK, width=lw)
    elif hat == "helmet":
        cap_y = hcy - int(round(r * 0.58))
        dr.pieslice([cx - int(r * 1.08), cap_y - int(r * 0.65), cx + int(r * 1.08), cap_y + int(r * 0.55)], start=180, end=360, fill=(245, 190, 28), outline=INK, width=lw)
        dr.line([cx - int(r * 1.18), cap_y, cx + int(r * 1.18), cap_y], fill=INK, width=lw)
        # Headlamp housing
        lx = cx + facing * int(r * 0.72)
        dr.rounded_rectangle([lx - int(14 * scale), cap_y - int(32 * scale), lx + int(14 * scale), cap_y - int(8 * scale)], radius=5, fill=WHITE, outline=INK, width=max(3, lw // 2))


def _draw_earth_strata(dr: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, seed: int = 7) -> None:
    """Draws rich flat-shaded soil/limestone strata with stones and ink cracks (up27_shaft style)."""
    h = max(1, y1 - y0)
    b1 = y0 + int(h * 0.34)
    b2 = y0 + int(h * 0.68)
    dr.rectangle([x0, y0, x1, b1], fill=EARTH_A)
    dr.rectangle([x0, b1, x1, b2], fill=EARTH_B)
    dr.rectangle([x0, b2, x1, y1], fill=EARTH_C)
    rng = random.Random(seed)
    for yb in (b1, b2):
        pts = []
        for sx in range(x0, x1 + 80, 90):
            pts.append((min(x1, sx), yb + rng.randint(-12, 12)))
        if len(pts) >= 2:
            dr.line(pts, fill=INK, width=4)
    # Stones & ink fracture ticks
    area_n = max(14, ((x1 - x0) * (y1 - y0)) // 48000)
    for _ in range(area_n):
        rx = rng.randint(x0 + 24, max(x0 + 28, x1 - 36))
        ry = rng.randint(y0 + 24, max(y0 + 28, y1 - 36))
        rw = rng.randint(14, 34)
        rh = rng.randint(10, 22)
        dr.ellipse([rx - rw, ry - rh, rx + rw, ry + rh], fill=(148, 108, 78), outline=INK, width=4)
    for _ in range(area_n // 2):
        cx0 = rng.randint(x0 + 30, max(x0 + 40, x1 - 60))
        cy0 = rng.randint(y0 + 30, max(y0 + 40, y1 - 40))
        dr.line([cx0, cy0, cx0 + rng.randint(25, 65), cy0 + rng.randint(-14, 14)], fill=INK, width=3)


def _draw_cave_shell(dr: ImageDraw.ImageDraw, pw: int, ph: int, fy: int, seed: int = 11) -> None:
    """Draws an atmospheric underground limestone chamber with stalactites and rock ribs."""
    dr.rectangle([0, 0, pw, ph], fill=CAVE_BG)
    # Inner lighter rock wall arch
    dr.pieslice([80, 70, pw - 80, fy * 2 - 120], start=180, end=360, fill=CAVE_WALL, outline=INK, width=8)
    # Stalactites along ceiling
    rng = random.Random(seed)
    for sx in range(240, pw - 220, 150):
        jx = sx + rng.randint(-30, 30)
        sh = rng.randint(75, 165)
        sw = rng.randint(22, 42)
        dr.polygon([(jx - sw, 78), (jx + sw, 78), (jx, 78 + sh)], fill=(74, 82, 98), outline=INK, width=6)
    # Cave floor rock slab
    dr.rectangle([0, fy, pw, ph], fill=EARTH_B)
    dr.rectangle([0, fy, pw, fy + 24], fill=EARTH_A)
    dr.line([0, fy, pw, fy], fill=INK, width=8)
    for k in range(18):
        rx = rng.randint(80, pw - 80)
        ry = rng.randint(fy + 38, ph - 28)
        dr.ellipse([rx - 22, ry - 12, rx + 22, ry + 12], fill=EARTH_C, outline=INK, width=4)


def build_panel_backdrop(panel: dict, pw: int = 2360, ph: int = 1328) -> Image.Image:
    """Builds the static environment backdrop once per panel so 30fps animation stays blazing fast."""
    sc = panel["scene"]
    preset = sc["preset"]
    accent = hex_rgb(sc.get("accent", "#3B82F6"))

    im = Image.new("RGB", (pw, ph), WHITE)
    dr = ImageDraw.Draw(im)

    if preset == "surface_entry":
        gy = int(ph * 0.67)
        # Crisp illustrated desert/yard sky + distant mesa + plank fence + lush turf + soil cutaway lip
        dr.rectangle([0, 0, pw, gy], fill=SKY_TOP)
        dr.rectangle([0, int(gy * 0.52), pw, gy], fill=SKY_LOW)
        # Distant flat-shaded hills
        dr.polygon([(0, gy), (380, gy - 170), (760, gy - 150), (1080, gy), (0, gy)], fill=(196, 164, 124), outline=INK, width=6)
        dr.polygon([(1420, gy), (1760, gy - 195), (2120, gy - 175), (pw, gy)], fill=(186, 152, 112), outline=INK, width=6)
        # Wooden perimeter fence along horizon (huynh_yard style)
        fy_top = gy - 140
        dr.rectangle([0, fy_top, pw, gy], fill=WOOD_TOP, outline=INK, width=6)
        for fx in range(0, pw, 92):
            dr.line([fx, fy_top, fx, gy], fill=INK, width=4)
        # Grass + soil cross-section strip at bottom
        dr.rectangle([0, gy, pw, gy + 58], fill=GRASS, outline=INK, width=6)
        _draw_earth_strata(dr, 0, gy + 58, pw, ph, seed=3)
        dr.line([0, gy + 58, pw, gy + 58], fill=INK, width=7)
        # Grass tufts
        rng = random.Random(5)
        for gx in range(90, pw - 90, 140):
            if abs(gx - int(pw * 0.66)) < 220:
                continue
            ty = gy + rng.randint(12, 42)
            dr.line([gx - 14, ty, gx - 6, ty - 22, gx + 2, ty, gx + 10, ty - 18, gx + 18, ty], fill=GRASS_DARK, width=5)
        # Sinkhole shaft & steel A-frame winch tripod
        sx = int(pw * 0.66)
        dr.ellipse([sx - 165, gy - 16, sx + 165, gy + 48], fill=(28, 30, 38), outline=INK, width=8)
        dr.line([sx - 195, gy + 12, sx, gy - 360], fill=(75, 85, 99), width=14)
        dr.line([sx + 195, gy + 12, sx, gy - 360], fill=(75, 85, 99), width=14)
        dr.line([sx - 195, gy + 12, sx, gy - 360], fill=INK, width=5)
        dr.line([sx + 195, gy + 12, sx, gy - 360], fill=INK, width=5)
        dr.ellipse([sx - 34, gy - 390, sx + 34, gy - 322], fill=AMBER, outline=INK, width=7)

    elif preset == "shaft_descent":
        # Full-bleed earth cross-section with corrugated steel/limestone vertical shaft (up27_shaft style)
        lx, rx = int(pw * 0.31), int(pw * 0.69)
        _draw_earth_strata(dr, 0, 0, lx, ph, seed=12)
        _draw_earth_strata(dr, rx, 0, pw, ph, seed=19)
        # Shaft interior walls with vertical rib lines
        dr.rectangle([lx, 0, rx, ph], fill=(226, 232, 240))
        for vx in range(lx + 56, rx, 64):
            dr.line([vx, 0, vx, ph], fill=(192, 202, 216), width=4)
        dr.line([lx, 0, lx, ph], fill=INK, width=10)
        dr.line([rx, 0, rx, ph], fill=INK, width=10)
        # Steel ladder on left shaft wall
        lad_x = lx + 78
        dr.line([lad_x - 28, 0, lad_x - 28, ph], fill=(71, 85, 105), width=9)
        dr.line([lad_x + 28, 0, lad_x + 28, ph], fill=(71, 85, 105), width=9)
        for ry_rung in range(48, ph, 68):
            dr.line([lad_x - 28, ry_rung, lad_x + 28, ry_rung], fill=INK, width=7)
        # Depth ruler plaques on right rock wall
        ticks = sc.get("ticks") or ["100 FT", "250 FT", "440 FT"]
        f_sm = get_font(30)
        for idx, dp in enumerate(ticks[:4]):
            ty = int(ph * (0.22 + idx * 0.27))
            dr.line([rx, ty, rx + 46, ty], fill=WHITE, width=7)
            dr.rounded_rectangle([rx + 52, ty - 28, rx + 238, ty + 28], radius=10, fill=WHITE, outline=INK, width=5)
            dr.text((rx + 72, ty - 18), str(dp), fill=INK, font=f_sm)

    elif preset == "cutaway_cave":
        # Wide architectural/geological cross-section: sunny surface above + deep earth + lit chamber below
        sy = int(ph * 0.24)
        dr.rectangle([0, 0, pw, sy], fill=SKY_LOW)
        dr.rectangle([0, sy - 24, pw, sy], fill=GRASS, outline=INK, width=6)
        _draw_earth_strata(dr, 0, sy, pw, ph, seed=23)
        cx = int(pw * 0.45)
        # Vertical shaft & spacious cavern chamber
        dr.rectangle([cx - 62, sy, cx + 62, int(ph * 0.58)], fill=(214, 222, 234), outline=INK, width=7)
        ch_x0, ch_y0, ch_x1, ch_y1 = cx - 540, int(ph * 0.52), cx + 680, int(ph * 0.91)
        dr.rounded_rectangle([ch_x0, ch_y0, ch_x1, ch_y1], radius=84, fill=WHITE, outline=INK, width=9)
        # Wooden floor deck inside chamber
        fy = ch_y1 - 26
        dr.rectangle([ch_x0 + 60, fy - 18, ch_x1 - 60, fy], fill=WOOD_TOP, outline=INK, width=5)
        # Nylon tent + stacked food crates inside chamber
        tx = cx + 310
        dr.polygon([(tx - 185, fy - 18), (tx, fy - 245), (tx + 185, fy - 18)], fill=(251, 191, 36), outline=INK, width=7)
        dr.polygon([(tx - 54, fy - 18), (tx, fy - 135), (tx + 54, fy - 18)], fill=(55, 48, 42), outline=INK, width=5)
        dr.rectangle([cx + 515, fy - 118, cx + 615, fy - 18], fill=WOOD_TOP, outline=INK, width=5)
        # Depth callout badge inside earth (positioned safely inside wide/detail crop bounds)
        ticks_c = sc.get("ticks")
        if ticks_c:
            depth_tag = str(ticks_c[-1]).upper()
        else:
            raw_l = (sc.get("label") or "").upper()
            cand = raw_l.split("·")[-1].strip()
            if ":" in cand:
                cand = cand.split(":")[-1].strip()
            depth_tag = cand if any(u in cand for u in ("FT", "KM", "METER", "DAY")) else "DEEP CHAMBER"
        f_md, tw_d, th_d = _fit_text(dr, depth_tag, 184, 26)
        bx0_d, by0_d = ch_x0 - 235, int(ph * 0.66)
        dr.rounded_rectangle([bx0_d, by0_d, ch_x0 - 24, by0_d + 60], radius=12, fill=WHITE, outline=INK, width=5)
        dr.text((bx0_d + (211 - tw_d) // 2, by0_d + (56 - th_d) // 2), depth_tag, fill=accent, font=f_md)
        dr.line([ch_x0 - 24, by0_d + 30, ch_x0 - 4, by0_d + 30], fill=WHITE, width=6)

    elif preset == "tent_camp":
        fy = int(ph * 0.80)
        _draw_cave_shell(dr, pw, ph, fy, seed=31)
        # Wooden camp platform
        dr.rectangle([220, fy - 28, pw - 220, fy], fill=WOOD_TOP, outline=INK, width=6)
        for px in range(280, pw - 240, 120):
            dr.line([px, fy - 28, px, fy], fill=INK, width=4)
        # Warm glowing camp tent + supply crates
        tx = int(pw * 0.67)
        dr.polygon([(tx - 330, fy - 28), (tx, fy - 430), (tx + 330, fy - 28)], fill=(245, 168, 42), outline=INK, width=8)
        dr.polygon([(tx - 95, fy - 28), (tx, fy - 240), (tx + 95, fy - 28)], fill=(48, 42, 38), outline=INK, width=6)
        # Stacked supply crates on left
        for ci, (cx0, cy0) in enumerate([(270, fy - 148), (270, fy - 262), (430, fy - 148)]):
            dr.rectangle([cx0, cy0, cx0 + 148, cy0 + 120], fill=WOOD_TOP if ci % 2 == 0 else WOOD_SIDE, outline=INK, width=6)
            dr.line([cx0 + 14, cy0 + 14, cx0 + 134, cy0 + 106], fill=WOOD_DARK, width=4)

    elif preset == "desk_log":
        # Pure #FFFFFF room ground in exact huynh_desk.png style: wall bookshelf, framing lines, wide wooden desk
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        # Subtle clean ink wainscot / architectural baseboard line so wide shots read grounded
        dr.line([140, int(ph * 0.84), pw - 140, int(ph * 0.84)], fill=(212, 218, 226), width=5)
        # Floating wooden bookshelf on upper-right wall (huynh_desk reference!)
        sx0, sy0 = int(pw * 0.68), int(ph * 0.28)
        dr.rectangle([sx0, sy0 + 145, sx0 + 440, sy0 + 172], fill=WOOD_TOP, outline=INK, width=6)
        dr.polygon([(sx0 + 36, sy0 + 172), (sx0 + 78, sy0 + 172), (sx0 + 48, sy0 + 224)], fill=WOOD_SIDE, outline=INK, width=5)
        dr.polygon([(sx0 + 362, sy0 + 172), (sx0 + 404, sy0 + 172), (sx0 + 374, sy0 + 224)], fill=WOOD_SIDE, outline=INK, width=5)
        books = [
            (sx0 + 28, 48, 142, (168, 98, 92)),
            (sx0 + 78, 38, 128, (112, 156, 108)),
            (sx0 + 120, 44, 136, (118, 134, 168)),
            (sx0 + 172, 42, 120, (208, 168, 98)),
        ]
        for bx, bw, bh, bcol in books:
            dr.rectangle([bx, sy0 + 145 - bh, bx + bw, sy0 + 145], fill=bcol, outline=INK, width=5)
        # Stacked horizontal notebooks on shelf
        dr.rectangle([sx0 + 245, sy0 + 112, sx0 + 405, sy0 + 145], fill=(196, 108, 98), outline=INK, width=5)
        dr.rectangle([sx0 + 258, sy0 + 82, sx0 + 392, sy0 + 112], fill=(138, 164, 112), outline=INK, width=5)
        # Wall field-phone junction box on upper-left
        wx0, wy0 = int(pw * 0.14), int(ph * 0.24)
        dr.rounded_rectangle([wx0, wy0, wx0 + 210, wy0 + 250], radius=16, fill=(241, 245, 249), outline=INK, width=6)
        dr.ellipse([wx0 + 55, wy0 + 42, wx0 + 155, wy0 + 142], fill=WHITE, outline=INK, width=5)
        dr.line([wx0 + 105, wy0 + 92, wx0 + 135, wy0 + 68], fill=accent, width=6)
        dr.rectangle([wx0 + 42, wy0 + 172, wx0 + 168, wy0 + 212], fill=accent, outline=INK, width=4)

    elif preset == "clock_drift":
        # Pure #FFFFFF comparative science diagram canvas with crisp architectural framing
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([110, 120, pw - 110, ph - 110], radius=28, fill=(248, 250, 252), outline=INK, width=6)
        dr.rectangle([136, 146, pw // 2 - 24, ph - 136], fill=WHITE, outline=(203, 213, 225), width=4)
        dr.rectangle([pw // 2 + 24, 146, pw - 136, ph - 136], fill=WHITE, outline=(203, 213, 225), width=4)
        dr.line([pw // 2, 155, pw // 2, ph - 145], fill=INK, width=7)

    elif preset == "isolation_sleep":
        # Pure #FFFFFF clinical/expedition telemetry room view with cave stone arch border at top
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        fy = int(ph * 0.79)
        dr.arc([120, 70, pw - 120, fy * 2 - 140], start=185, end=355, fill=(148, 163, 184), width=7)
        dr.rectangle([160, fy, pw - 160, fy + 26], fill=WOOD_TOP, outline=INK, width=6)
        if sc.get("pose", "sleep") == "sleep":
            # Camp cot frame for human isolation / sleep telemetry
            cx = int(pw * 0.40)
            dr.rounded_rectangle([cx - 320, fy - 112, cx + 310, fy - 72], radius=10, fill=(226, 232, 240), outline=INK, width=7)
            dr.line([cx - 265, fy - 72, cx - 295, fy], fill=INK, width=9)
            dr.line([cx + 255, fy - 72, cx + 285, fy], fill=INK, width=9)
        else:
            # Geophysical / instrument sensor winch & pressure manifold on left
            rx0 = int(pw * 0.43)
            dr.rounded_rectangle([rx0 - 130, fy - 310, rx0 + 130, fy], radius=16, fill=(226, 232, 240), outline=INK, width=7)
            dr.ellipse([rx0 - 72, fy - 258, rx0 + 72, fy - 114], fill=WHITE, outline=INK, width=6)
            dr.ellipse([rx0 - 24, fy - 210, rx0 + 24, fy - 162], fill=AMBER, outline=INK, width=5)
            dr.rectangle([rx0 - 92, fy - 78, rx0 + 92, fy - 34], fill=accent, outline=INK, width=5)
        # Telemetry monitor console on right
        mx0, my0 = int(pw * 0.66), fy - 390
        dr.rounded_rectangle([mx0, my0, mx0 + 430, fy], radius=18, fill=(241, 245, 249), outline=INK, width=7)
        dr.rounded_rectangle([mx0 + 34, my0 + 36, mx0 + 396, my0 + 236], radius=12, fill=(17, 24, 39), outline=INK, width=6)
        for gx in range(mx0 + 74, mx0 + 390, 48):
            dr.line([gx, my0 + 40, gx, my0 + 232], fill=(31, 41, 55), width=2)

    else:  # rescue_beam
        fy = int(ph * 0.82)
        _draw_cave_shell(dr, pw, ph, fy, seed=44)
        cx = pw // 2
        # Open skylight hatch at top of cave ceiling showing bright Texas sky
        dr.rectangle([cx - 145, 0, cx + 145, 118], fill=SKY_TOP, outline=INK, width=7)
        # Golden sunbeam cone pouring down to cave floor
        dr.polygon([(cx - 140, 96), (cx + 140, 96), (cx + 470, fy), (cx - 470, fy)], fill=GLOW_OUTER)
        dr.polygon([(cx - 78, 96), (cx + 78, 96), (cx + 255, fy), (cx - 255, fy)], fill=GLOW_INNER)
        dr.line([cx - 140, 96, cx - 470, fy], fill=AMBER, width=4)
        dr.line([cx + 140, 96, cx + 470, fy], fill=AMBER, width=4)

    return im


def render_animated_panel(
    backdrop: Image.Image,
    panel: dict,
    t_s: float = 0.0,
    u_panel: float = 0.0,
    talk_amp: float = 0.0,
) -> Image.Image:
    """Composites live 30fps animated stick characters, instruments, cables, clocks, and desk props onto backdrop."""
    im = backdrop.copy()
    dr = ImageDraw.Draw(im)
    pw, ph = im.size
    sc = panel["scene"]
    preset = sc["preset"]
    accent = hex_rgb(sc.get("accent", "#3B82F6"))
    pose = sc.get("pose", "stand")
    day = sc.get("day")

    if preset == "surface_entry":
        gy = int(ph * 0.67) + 26
        sx = int(pw * 0.66)
        # Animated steel winch cable
        dr.line([sx, gy - 356, sx, gy + 24], fill=AMBER, width=8)
        # Explorer walking purposefully toward the cave rig + surface crew teammate waving/monitoring
        hero_x = pw * (0.28 + 0.16 * u_panel)
        draw_stick_actor(dr, pw * 0.16, gy, scale=1.72, pose="point", vest=(148, 163, 184), t_s=t_s * 0.8, talk=0.0, hat="safari", facing=1)
        draw_stick_actor(dr, hero_x, gy, scale=1.95, pose="walk" if pose == "walk" else pose, vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1)

    elif preset == "shaft_descent":
        cx = pw // 2
        # Explorer smoothly descending down the vertical cable with full helmet headroom inside camera crop
        desc_y = ph * (0.64 + 0.23 * u_panel)
        dr.line([cx, 0, cx, int(desc_y - 110)], fill=AMBER, width=9)
        dr.line([cx, int(desc_y - 110), cx, ph], fill=(156, 163, 175), width=5)
        sway_x = math.sin(t_s * 2.6) * 65
        lamp_x, lamp_y = int(cx + 72), int(desc_y - 515)
        dr.polygon(
            [
                (lamp_x, lamp_y),
                (int(cx + 340 + sway_x), int(desc_y - 50)),
                (int(cx - 40 + sway_x), int(desc_y + 20)),
            ],
            fill=GLOW_OUTER,
        )
        draw_stick_actor(dr, cx, desc_y, scale=1.48, pose="rope", vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1)

    elif preset == "cutaway_cave":
        sy = int(ph * 0.24)
        cx = int(pw * 0.45)
        fy = int(ph * 0.91) - 44
        # Cable from surface rig all the way into chamber + pulsing lamp glow inside chamber
        dr.line([cx, sy - 48, cx, fy], fill=AMBER, width=7)
        pulse = int(12 * math.sin(t_s * 4.0))
        lx, ly = cx - 40, fy - 220
        dr.ellipse([lx - 115 - pulse, ly - 115 - pulse, lx + 115 + pulse, ly + 115 + pulse], fill=GLOW_OUTER)
        walk_dx = math.sin(t_s * 1.8) * 38
        draw_stick_actor(dr, cx - 155 + walk_dx, fy, scale=1.18, pose="point" if pose == "stand" else pose, vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1)
        # Surface crew observer at top (sized cleanly inside sky strip)
        draw_stick_actor(dr, cx - 220, sy - 22, scale=0.48, pose="stand", vest=(148, 163, 184), t_s=t_s, talk=0.0, hat="safari", facing=1)

    elif preset == "tent_camp":
        fy = int(ph * 0.80) - 28
        # Hanging camp bulb offset between explorer and tent so face reads crisp against dark rock
        lx = int(pw * 0.51)
        pulse = int(16 * math.sin(t_s * 5.0))
        dr.line([lx, 82, lx, fy - 520], fill=INK, width=6)
        dr.polygon([(lx - 34, fy - 520), (lx + 34, fy - 520), (lx + 250 + pulse, fy), (lx - 250 - pulse, fy)], fill=GLOW_OUTER)
        dr.ellipse([lx - 24, fy - 536, lx + 24, fy - 488], fill=WHITE, outline=INK, width=6)
        # Falling water droplets from cave stalactites on left/right
        for di, dx_drop in enumerate((620, 1880)):
            prog = (t_s * 0.85 + di * 0.47) % 1.0
            dy_drop = int(210 + prog * (fy - 230))
            dr.ellipse([dx_drop - 8, dy_drop - 14, dx_drop + 8, dy_drop + 14], fill=(96, 165, 250), outline=INK, width=3)
        hero_x = pw * (0.33 + 0.04 * math.sin(t_s * 1.5))
        draw_stick_actor(dr, hero_x, fy, scale=1.98, pose=pose, vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1)

    elif preset == "desk_log":
        # Exact huynh_desk.png hero composition: scientist behind wide perspective wooden desk, hands writing ON open logbook
        desk_y = int(ph * 0.68)
        hero_x = pw * 0.48
        mood = "shocked" if (day and day >= 170) else "focused"
        draw_stick_actor(dr, hero_x, desk_y + 235, scale=2.30, pose="sit_desk", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1, mood=mood)
        # 3D perspective wooden desk top + front apron
        dx0, dx1 = int(pw * 0.21), int(pw * 0.79)
        dr.polygon([(dx0 + 85, desk_y - 95), (dx1 - 85, desk_y - 95), (dx1, desk_y + 38), (dx0, desk_y + 38)], fill=WOOD_TOP, outline=INK, width=8)
        dr.rectangle([dx0, desk_y + 38, dx1, desk_y + 84], fill=WOOD_SIDE, outline=INK, width=8)
        dr.rectangle([dx0 + 54, desk_y + 84, dx1 - 54, ph], fill=WOOD_DARK, outline=INK, width=8)
        # Open white logbook on desk with animated ink lines appearing as he writes
        bx, by = int(pw * 0.48), desk_y - 34
        dr.polygon([(bx - 135, by + 42), (bx - 12, by + 32), (bx - 4, by - 46), (bx - 118, by - 38)], fill=WHITE, outline=INK, width=5)
        dr.polygon([(bx - 12, by + 32), (bx + 118, by + 42), (bx + 104, by - 38), (bx - 4, by - 46)], fill=WHITE, outline=INK, width=5)
        n_lines = 2 + int(u_panel * 5)
        for li in range(n_lines):
            ly_ln = by - 26 + li * 12
            if li < 4:
                dr.line([bx - 102, ly_ln, bx - 26, ly_ln - 3], fill=INK, width=3)
            else:
                w_prog = min(1.0, (u_panel * 5 - (li - 2)))
                dr.line([bx + 8, by - 26 + (li - 4) * 14, bx + 8 + int(82 * w_prog), by - 24 + (li - 4) * 14], fill=accent, width=4)
        # Foreground forearms, hands & writing pen resting ON TOP of the desk & open logbook (huynh_desk style!)
        wr_x = int(math.sin(t_s * 9.5) * 32)
        wr_y = int(math.cos(t_s * 19.0) * 6)
        dr.line([int(hero_x - 165), desk_y - 92, bx - 44 + wr_x, by - 4 + wr_y], fill=INK, width=16)
        dr.line([int(hero_x + 165), desk_y - 92, bx + 68, by + 6], fill=INK, width=16)
        dr.ellipse([bx - 64 + wr_x, by - 22 + wr_y, bx - 24 + wr_x, by + 14 + wr_y], fill=WHITE, outline=INK, width=5)
        dr.ellipse([bx + 48, by - 12, bx + 88, by + 24], fill=WHITE, outline=INK, width=5)
        dr.line([bx - 68 + wr_x, by - 68 + wr_y, bx - 30 + wr_x, by + 8 + wr_y], fill=(30, 41, 59), width=9)
        # Wooden nameplate on left of desk (huynh_desk reference!)
        np_txt = sc.get("nameplate") or (f"LOG · DAY {day}" if day else "MICHEL SIFFRE")
        f_np = get_font(28)
        dr.polygon([(dx0 + 68, desk_y + 18), (dx0 + 378, desk_y + 18), (dx0 + 362, desk_y - 46), (dx0 + 84, desk_y - 46)], fill=VEST_TAN, outline=INK, width=6)
        dr.polygon([(dx0 + 378, desk_y + 18), (dx0 + 404, desk_y + 18), (dx0 + 362, desk_y - 46)], fill=WOOD_DARK, outline=INK, width=5)
        dr.text((dx0 + 98, desk_y - 31), np_txt[:18].upper(), fill=INK, font=f_np)
        # Red field telephone on right of desk (vibrating subtly on call beats!)
        ring_j = int(math.sin(t_s * 28.0) * 5) if (day and day >= 170) else 0
        px_ph, py_ph = dx1 - 265 + ring_j, desk_y - 26
        dr.rounded_rectangle([px_ph - 68, py_ph - 42, px_ph + 68, py_ph + 22], radius=14, fill=(220, 38, 38), outline=INK, width=6)
        dr.ellipse([px_ph - 28, py_ph - 26, px_ph + 28, py_ph + 14], fill=WHITE, outline=INK, width=4)
        dr.rounded_rectangle([px_ph - 82, py_ph - 64, px_ph + 82, py_ph - 38], radius=12, fill=(185, 28, 28), outline=INK, width=6)
        if day and day >= 170:
            for sgn in (-1, 1):
                dr.arc([px_ph + sgn * 88 - 22, py_ph - 92, px_ph + sgn * 88 + 22, py_ph - 44], start=200, end=340, fill=(220, 38, 28), width=5)

    elif preset == "clock_drift":
        # Animated dual-dial comparison + puzzled stick observer at bottom center
        f_hd = get_font(36)
        cy = int(ph * 0.50)
        r_clk = 215
        left_lbl = sc.get("left_label") or "SURFACE REALITY (24H)"
        right_lbl = sc.get("right_label") or "CAVE BODY CLOCK (48H)"
        sub_l = "BASELINE REFERENCE" if sc.get("left_label") else "16H AWAKE + 8H SLEEP"
        sub_r = "MEASURED EXTREME" if sc.get("right_label") else "36H AWAKE + 12H SLEEP"

        ang_l = -90.0 + t_s * 115.0
        ang_r = -90.0 + t_s * 57.5
        for cx, title_t, col_c, ang_deg, sub_stat in (
            (int(pw * 0.27), left_lbl, INK, ang_l, sub_l),
            (int(pw * 0.73), right_lbl, accent, ang_r, sub_r),
        ):
            bb = dr.textbbox((0, 0), title_t, font=f_hd)
            dr.text((cx - (bb[2] - bb[0]) // 2, cy - r_clk - 88), title_t, fill=col_c, font=f_hd)
            dr.ellipse([cx - r_clk, cy - r_clk, cx + r_clk, cy + r_clk], fill=WHITE, outline=col_c, width=10)
            for tick_i in range(12):
                ta = math.radians(tick_i * 30)
                dr.line(
                    [
                        cx + int((r_clk - 24) * math.cos(ta)),
                        cy + int((r_clk - 24) * math.sin(ta)),
                        cx + int((r_clk - 6) * math.cos(ta)),
                        cy + int((r_clk - 6) * math.sin(ta)),
                    ],
                    fill=INK,
                    width=5,
                )
            rad_m = math.radians(ang_deg)
            rad_h = math.radians(ang_deg * 0.25)
            dr.line([cx, cy, cx + int(156 * math.cos(rad_m)), cy + int(156 * math.sin(rad_m))], fill=col_c, width=10)
            dr.line([cx, cy, cx + int(98 * math.cos(rad_h)), cy + int(98 * math.sin(rad_h))], fill=INK, width=10)
            dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=INK)
            f_sub = get_font(26)
            bbs = dr.textbbox((0, 0), sub_stat, font=f_sub)
            dr.rounded_rectangle([cx - (bbs[2] - bbs[0]) // 2 - 22, cy + r_clk + 34, cx + (bbs[2] - bbs[0]) // 2 + 22, cy + r_clk + 88], radius=12, fill=(241, 245, 249), outline=col_c, width=4)
            dr.text((cx - (bbs[2] - bbs[0]) // 2, cy + r_clk + 45), sub_stat, fill=col_c, font=f_sub)

        draw_stick_actor(dr, pw * 0.50, ph - 118, scale=1.42, pose="look_up", vest=VEST_TAN, t_s=t_s, talk=talk_amp, hat="safari", facing=1, mood="shocked")
        f_tag = get_font(30)
        tag = "ANOMALY" if sc.get("right_label") else "2X STRETCH"
        bbt = dr.textbbox((0, 0), tag, font=f_tag)
        tw = bbt[2] - bbt[0]
        dr.rounded_rectangle([pw // 2 - tw // 2 - 24, 256, pw // 2 + tw // 2 + 24, 316], radius=14, fill=accent, outline=INK, width=5)
        dr.text((pw // 2 - tw // 2, 269), tag, fill=WHITE, font=f_tag)

    elif preset == "isolation_sleep":
        fy = int(ph * 0.79)
        mx0, my0 = int(pw * 0.66), fy - 390
        if sc.get("pose", "sleep") == "sleep":
            cx = int(pw * 0.40)
            # Sleeping explorer with gentle breathing + sensor leads to live ECG wave
            draw_stick_actor(dr, cx - 20, fy - 72, scale=1.95, pose="sleep", vest=accent, t_s=t_s, talk=0.0, hat=None)
            dr.line([int(cx - 25), int(fy - 148), mx0 + 18, my0 + 160], fill=(239, 68, 68), width=5)
            dr.line([int(cx + 35), int(fy - 142), mx0 + 18, my0 + 188], fill=(59, 130, 246), width=5)
            bpm_txt = f"PULSE: 54 BPM  ·  DAY {day}" if day else "PULSE: 54 BPM"
        else:
            rx0 = int(pw * 0.43)
            # Standing scientist monitoring armored borehole sensor cables
            ang_sp = math.radians(t_s * 160.0)
            dr.line([rx0, fy - 186, rx0 + int(56 * math.cos(ang_sp)), fy - 186 + int(56 * math.sin(ang_sp))], fill=INK, width=6)
            dr.line([rx0 + 130, fy - 200, mx0 + 18, my0 + 160], fill=(239, 68, 68), width=6)
            dr.line([rx0 + 130, fy - 165, mx0 + 18, my0 + 192], fill=(59, 130, 246), width=6)
            draw_stick_actor(dr, pw * 0.24, fy, scale=1.95, pose=pose, vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1, mood="worried")
            bpm_txt = str(sc.get("nameplate") or "SENSOR TELEMETRY").upper()
        # Live scrolling waveform inside dark monitor screen
        pts = []
        sx0, sx1 = mx0 + 44, mx0 + 386
        base_y = my0 + 142
        for px in range(sx0, sx1, 6):
            ph_w = ((px - sx0) / 110.0 - t_s * 1.45) % 1.0
            if 0.42 < ph_w < 0.48:
                dy = -68
            elif 0.48 <= ph_w < 0.54:
                dy = 42
            elif 0.62 < ph_w < 0.72:
                dy = -18
            else:
                dy = int(math.sin(ph_w * math.pi * 2) * 3)
            pts.append((px, base_y + dy))
        if len(pts) >= 2:
            dr.line(pts, fill=(52, 211, 153), width=5)
        f_m, _, _ = _fit_text(dr, bpm_txt, 345, 26)
        dr.text((mx0 + 42, my0 + 266), bpm_txt, fill=INK, font=f_m)

    else:  # rescue_beam
        fy = int(ph * 0.82)
        cx = pw // 2
        # Rising winch cable + floating golden dust motes + cheering explorer & surface crew
        dr.line([cx, 0, cx, fy - 240], fill=AMBER, width=8)
        rng = random.Random(77)
        for _ in range(18):
            mx_d = cx + rng.randint(-320, 320)
            my_d = int((rng.randint(120, fy - 40) - t_s * 65) % (fy - 140)) + 110
            dr.ellipse([mx_d - 6, my_d - 6, mx_d + 6, my_d + 6], fill=WHITE)
        draw_stick_actor(dr, cx, fy, scale=2.12, pose="cheer", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1, mood="cheer")
        draw_stick_actor(dr, cx - 440, fy, scale=1.68, pose="cheer", vest=(148, 163, 184), t_s=t_s + 0.4, talk=0.0, hat="helmet", facing=1, mood="cheer")
        draw_stick_actor(dr, cx + 440, fy, scale=1.68, pose="point", vest=(96, 165, 250), t_s=t_s + 0.8, talk=0.0, hat="helmet", facing=-1, mood="cheer")

    return im


def _fit_text(dr: ImageDraw.ImageDraw, text: str, max_w: int, base_sz: int = 28, min_sz: int = 16) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, int, int]:
    for sz in range(base_sz, min_sz - 1, -2):
        f = get_font(sz)
        bb = dr.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= max_w:
            return f, tw, th
    f = get_font(min_sz)
    bb = dr.textbbox((0, 0), text, font=f)
    return f, bb[2] - bb[0], bb[3] - bb[1]


def render_close_insert(
    panel: dict,
    pw: int = 2360,
    ph: int = 1328,
    t_s: float = 0.0,
    u_panel: float = 0.0,
    talk_amp: float = 0.0,
    view: str = "close",
) -> Image.Image:
    """Renders a preset-specific contrasting insert shot so every sub-shot cut is unique, story-motivated, and never repetitive."""
    sc = panel["scene"]
    preset = sc["preset"]
    accent = hex_rgb(sc.get("accent", "#3B82F6"))
    day = sc.get("day")
    raw_lbl = (sc.get("label") or "").strip()
    short_lbl = raw_lbl.split("·")[-1].strip() if "·" in raw_lbl else raw_lbl

    if preset == "surface_entry":
        # Crisp #FFFFFF close-up: explorer removing wristwatch & steel hatch rim with animated stopwatch second-hand
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        fy = int(ph * 0.84)
        dr.line([160, fy, pw - 160, fy], fill=INK, width=8)
        draw_stick_actor(dr, pw * 0.34, fy + 60, scale=2.22, pose="point", vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1)
        # Giant illustrated wristwatch / surface rig dial on right
        wx, wy, wr = int(pw * 0.70), int(ph * 0.48), 210
        dr.rounded_rectangle([wx - 62, wy - wr - 135, wx + 62, wy + wr + 135], radius=18, fill=(55, 65, 81), outline=INK, width=8)
        dr.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], fill=WHITE, outline=INK, width=10)
        ang = math.radians(-90 + t_s * 140.0)
        dr.line([wx, wy, wx + int(152 * math.cos(ang)), wy + int(152 * math.sin(ang))], fill=accent, width=9)
        dr.line([wx, wy, wx + 88, wy - 44], fill=INK, width=10)
        dr.ellipse([wx - 12, wy - 12, wx + 12, wy + 12], fill=INK)
        tag = short_lbl or "SURFACE ENTRY"
        f_t, tw, _ = _fit_text(dr, tag.upper(), 560, 30)
        dr.text((wx - tw // 2, wy + wr + 155), tag.upper(), fill=INK, font=f_t)
        return im

    if preset == "shaft_descent":
        # Crisp #FFFFFF schematic insert: steel carabiner & cable tension meter + explorer climbing close-up
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        # Vertical cable & sliding carabiner clamp on right
        kx = int(pw * 0.70)
        dr.rectangle([kx - 240, 110, kx + 240, ph - 110], fill=(241, 245, 249), outline=INK, width=8)
        dr.line([kx, 110, kx, ph - 110], fill=AMBER, width=14)
        clamp_y = int(280 + u_panel * 620)
        dr.rounded_rectangle([kx - 75, clamp_y - 58, kx + 75, clamp_y + 58], radius=24, fill=accent, outline=INK, width=8)
        dr.ellipse([kx - 22, clamp_y - 22, kx + 22, clamp_y + 22], fill=WHITE, outline=INK, width=6)
        ticks = sc.get("ticks") or ["100 FT", "250 FT", "440 FT"]
        for ti, tk_s in enumerate(ticks[:3]):
            ty = 290 + ti * 310
            dr.line([kx + 75, ty, kx + 125, ty], fill=INK, width=6)
            f_k, _, _ = _fit_text(dr, str(tk_s), 180, 26)
            dr.text((kx + 135, ty - 16), str(tk_s), fill=INK, font=f_k)
        draw_stick_actor(dr, pw * 0.32, ph * 0.88, scale=2.20, pose="point", vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=1)
        return im

    if preset == "cutaway_cave":
        # Crisp #FFFFFF blueprint cross-section zoom with animated depth laser sweep
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        bx0, by0, bx1, by1 = 160, 130, int(pw * 0.62), ph - 130
        dr.rounded_rectangle([bx0, by0, bx1, by1], radius=24, fill=(30, 41, 59), outline=INK, width=8)
        # Blueprint grid + animated sonar ring around underground chamber
        for gx in range(bx0 + 80, bx1, 90):
            dr.line([gx, by0 + 10, gx, by1 - 10], fill=(51, 65, 85), width=2)
        for gy in range(by0 + 80, by1, 90):
            dr.line([bx0 + 10, gy, bx1 - 10, gy], fill=(51, 65, 85), width=2)
        mx, my = (bx0 + bx1) // 2, by0 + int((by1 - by0) * 0.68)
        dr.line([mx, by0 + 60, mx, my], fill=AMBER, width=8)
        dr.rounded_rectangle([mx - 240, my - 110, mx + 240, my + 110], radius=48, outline=(96, 165, 250), width=7)
        ring_r = int(80 + ((t_s * 120) % 190))
        dr.ellipse([mx - ring_r, my - ring_r // 2, mx + ring_r, my + ring_r // 2], outline=AMBER, width=4)
        tag = short_lbl or "SUBTERRANEAN CHAMBER"
        f_b, _, _ = _fit_text(dr, tag.upper(), bx1 - bx0 - 80, 30)
        dr.text((bx0 + 42, by0 + 34), tag.upper(), fill=WHITE, font=f_b)
        draw_stick_actor(dr, pw * 0.80, ph * 0.86, scale=2.15, pose="look_up", vest=accent, t_s=t_s, talk=talk_amp, hat="helmet", facing=-1)
        return im

    if preset == "tent_camp":
        # Crisp half-cave alcove insert: explorer on #FFFFFF left pointing into dark cavern lantern alcove on right
        im = Image.new("RGB", (pw, ph), WHITE)
        dr = ImageDraw.Draw(im)
        ax0, ay0, ax1, ay1 = int(pw * 0.45), 115, pw - 135, ph - 115
        dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=28, fill=CAVE_BG, outline=INK, width=8)
        ty = int(ph * 0.74)
        dr.rectangle([ax0 + 60, ty, ax1 - 60, ty + 44], fill=WOOD_TOP, outline=INK, width=7)
        dr.rectangle([ax0 + 115, ty + 44, ax0 + 160, ay1 - 8], fill=WOOD_DARK, outline=INK, width=6)
        dr.rectangle([ax1 - 160, ty + 44, ax1 - 115, ay1 - 8], fill=WOOD_DARK, outline=INK, width=6)
        # Lantern + animated steam wisps rising from camp mug inside dark cave alcove
        lx = ax0 + int((ax1 - ax0) * 0.36)
        pulse = int(18 * math.sin(t_s * 5.2))
        dr.ellipse([lx - 135 - pulse, ty - 275 - pulse, lx + 135 + pulse, ty - 15 + pulse], fill=GLOW_OUTER)
        dr.rounded_rectangle([lx - 44, ty - 168, lx + 44, ty], radius=12, fill=AMBER, outline=INK, width=7)
        mx_m = ax0 + int((ax1 - ax0) * 0.72)
        dr.rounded_rectangle([mx_m - 46, ty - 98, mx_m + 46, ty], radius=10, fill=(226, 232, 240), outline=INK, width=7)
        for si in range(3):
            sy_w = ty - 128 - int(((t_s * 85 + si * 42) % 135))
            sx_w = mx_m - 24 + si * 24 + int(math.sin(t_s * 4.5 + si) * 12)
            dr.arc([sx_w - 14, sy_w - 20, sx_w + 14, sy_w + 20], start=30, end=210, fill=WHITE, width=5)
        tag = short_lbl or "UNDERGROUND CAMP"
        f_tc, _, _ = _fit_text(dr, tag.upper(), ax1 - ax0 - 90, 30)
        dr.text((ax0 + 46, ay0 + 36), tag.upper(), fill=WHITE, font=f_tc)
        draw_stick_actor(dr, pw * 0.25, ph * 0.88, scale=2.22, pose="point", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1)
        return im

    if preset == "desk_log":
        # Dark expedition lab insert: talking scientist on left + live ruled logbook & rotary phone on right
        im = Image.new("RGB", (pw, ph), CAVE_BG)
        dr = ImageDraw.Draw(im)
        dr.polygon([(int(pw * 0.56) - 240, 0), (int(pw * 0.56) + 240, 0), (pw - 90, ph), (420, ph)], fill=(66, 74, 92))
        dr.rounded_rectangle([680, int(ph * 0.16), pw - 130, ph - 110], radius=24, fill=WOOD_TOP, outline=INK, width=9)
        # Open ruled notebook in center with live animated writing pen & progress bars
        px0, py0, px1, py1 = 760, 215, 1690, ph - 165
        dr.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=WHITE, outline=INK, width=8)
        mid_px = (px0 + px1) // 2
        dr.line([mid_px, py0 + 16, mid_px, py1 - 16], fill=(148, 163, 184), width=5)
        hdr = f"LOGBOOK · DAY {day}" if day else (sc.get("nameplate") or "EXPERIMENT LOG")
        f_h, _, _ = _fit_text(dr, str(hdr).upper(), 390, 28)
        dr.text((px0 + 38, py0 + 34), str(hdr).upper(), fill=accent, font=f_h)
        for li in range(7):
            ly = py0 + 118 + li * 74
            dr.line([px0 + 38, ly, mid_px - 32, ly], fill=(203, 213, 225), width=4)
            dr.line([mid_px + 32, ly, px1 - 38, ly], fill=(203, 213, 225), width=4)
            if li < 4:
                dr.line([px0 + 42, ly - 10, mid_px - 54, ly - 10], fill=INK, width=5)
            else:
                bar_w = int(60 + (260 * min(1.0, max(0.15, u_panel * 1.4 - (li - 4) * 0.25))))
                dr.line([mid_px + 38, ly - 10, mid_px + 38 + bar_w, ly - 10], fill=accent, width=7)
        w_len = int(70 + 280 * u_panel)
        pen_x = mid_px + 42 + w_len
        pen_y = py0 + 182 + int(math.sin(t_s * 14.0) * 12)
        dr.line([mid_px + 38, py0 + 182, pen_x, py0 + 182], fill=accent, width=7)
        dr.ellipse([pen_x - 26, pen_y - 24, pen_x + 26, pen_y + 24], fill=WHITE, outline=INK, width=6)
        dr.line([pen_x - 48, pen_y - 84, pen_x + 6, pen_y + 6], fill=(30, 41, 59), width=11)
        # Red rotary telephone on right with oscillating dial needle
        rx_p, ry_p = 1955 + int(math.sin(t_s * 18.0) * 6), int(ph * 0.56)
        dr.rounded_rectangle([rx_p - 155, ry_p - 105, rx_p + 155, ry_p + 115], radius=26, fill=(220, 38, 38), outline=INK, width=8)
        dr.ellipse([rx_p - 70, ry_p - 46, rx_p + 70, ry_p + 90], fill=WHITE, outline=INK, width=7)
        ang_d = math.radians(t_s * 180.0)
        dr.line([rx_p, ry_p + 22, rx_p + int(46 * math.cos(ang_d)), ry_p + 22 + int(46 * math.sin(ang_d))], fill=INK, width=6)
        dr.rounded_rectangle([rx_p - 180, ry_p - 158, rx_p + 180, ry_p - 92], radius=22, fill=(185, 28, 28), outline=INK, width=8)
        draw_stick_actor(dr, pw * 0.22, ph * 0.88, scale=2.18, pose="point", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1)
        return im

    if preset == "isolation_sleep":
        # Dark clinical monitor close-up: large glowing green ECG waveform + pulse readout + observer
        im = Image.new("RGB", (pw, ph), CAVE_BG)
        dr = ImageDraw.Draw(im)
        sx0, sy0, sx1, sy1 = 180, 150, int(pw * 0.66), ph - 150
        dr.rounded_rectangle([sx0, sy0, sx1, sy1], radius=28, fill=(17, 24, 39), outline=WHITE, width=7)
        for gx in range(sx0 + 80, sx1, 80):
            dr.line([gx, sy0 + 14, gx, sy1 - 14], fill=(31, 41, 55), width=3)
        pts = []
        base_y = (sy0 + sy1) // 2 + 20
        for px in range(sx0 + 36, sx1 - 36, 8):
            ph_w = ((px - sx0) / 220.0 - t_s * 1.65) % 1.0
            if 0.42 < ph_w < 0.48:
                dy = -175
            elif 0.48 <= ph_w < 0.54:
                dy = 115
            elif 0.62 < ph_w < 0.72:
                dy = -48
            else:
                dy = int(math.sin(ph_w * math.pi * 2) * 6)
            pts.append((px, base_y + dy))
        if len(pts) >= 2:
            dr.line(pts, fill=(52, 211, 153), width=8)
        tag = short_lbl or (f"TELEMETRY · DAY {day}" if day else "BIOMETRIC MONITOR")
        f_m, _, _ = _fit_text(dr, tag.upper(), sx1 - sx0 - 80, 32)
        dr.text((sx0 + 44, sy0 + 38), tag.upper(), fill=(52, 211, 153), font=f_m)
        draw_stick_actor(dr, pw * 0.82, ph * 0.86, scale=2.12, pose="stand", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=-1)
        return im

    if preset == "clock_drift":
        # Dark slate dramatic close-up on the drifting anomaly dial + shocked scientist
        im = Image.new("RGB", (pw, ph), CAVE_BG)
        dr = ImageDraw.Draw(im)
        cx, cy, r_c = int(pw * 0.66), int(ph * 0.52), 275
        dr.ellipse([cx - r_c, cy - r_c, cx + r_c, cy + r_c], fill=WHITE, outline=accent, width=12)
        for ti in range(12):
            ta = math.radians(ti * 30)
            dr.line([cx + int((r_c - 32) * math.cos(ta)), cy + int((r_c - 32) * math.sin(ta)), cx + int((r_c - 8) * math.cos(ta)), cy + int((r_c - 8) * math.sin(ta))], fill=INK, width=6)
        ang = math.radians(-90 + t_s * 125.0)
        dr.line([cx, cy, cx + int(205 * math.cos(ang)), cy + int(205 * math.sin(ang))], fill=accent, width=12)
        dr.line([cx, cy, cx + int(125 * math.cos(ang * 0.35)), cy + int(125 * math.sin(ang * 0.35))], fill=INK, width=12)
        dr.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=INK)
        hdr = sc.get("right_label") or short_lbl or "48-HOUR CYCLE SHIFT"
        f_c, tw, _ = _fit_text(dr, str(hdr).upper(), 760, 34)
        dr.text((cx - tw // 2, cy - r_c - 72), str(hdr).upper(), fill=WHITE, font=f_c)
        draw_stick_actor(dr, pw * 0.28, ph * 0.88, scale=2.25, pose="point", vest=VEST_TAN, t_s=t_s, talk=talk_amp, hat="safari", facing=1, mood="shocked")
        return im

    # rescue_beam -> Sunny blue-sky surface celebration insert!
    im = Image.new("RGB", (pw, ph), SKY_LOW)
    dr = ImageDraw.Draw(im)
    gy = int(ph * 0.78)
    dr.rectangle([0, gy, pw, ph], fill=GRASS, outline=INK, width=8)
    # Radiant golden sun in upper right
    sx_s, sy_s = int(pw * 0.80), int(ph * 0.24)
    pulse = int(14 * math.sin(t_s * 4.2))
    dr.ellipse([sx_s - 125 - pulse, sy_s - 125 - pulse, sx_s + 125 + pulse, sy_s + 125 + pulse], fill=GLOW_OUTER)
    dr.ellipse([sx_s - 82, sy_s - 82, sx_s + 82, sy_s + 82], fill=(250, 204, 21), outline=INK, width=7)
    draw_stick_actor(dr, pw * 0.46, gy + 18, scale=2.18, pose="cheer", vest=accent, t_s=t_s, talk=talk_amp, hat="safari", facing=1, mood="cheer")
    draw_stick_actor(dr, pw * 0.22, gy + 18, scale=1.82, pose="cheer", vest=(148, 163, 184), t_s=t_s + 0.5, talk=0.0, hat="helmet", facing=1, mood="cheer")
    return im


# Normalized focal anchor (fx, fy) in [0..1] for sub-shots per preset
PRESET_FOCAL: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "surface_entry":   ((0.46, 0.48), (0.52, 0.48)),
    "shaft_descent":   ((0.50, 0.48), (0.50, 0.48)),
    "cutaway_cave":    ((0.48, 0.52), (0.48, 0.52)),
    "tent_camp":       ((0.48, 0.50), (0.50, 0.50)),
    "desk_log":        ((0.50, 0.48), (0.50, 0.48)),
    "clock_drift":     ((0.50, 0.50), (0.50, 0.50)),
    "isolation_sleep": ((0.50, 0.52), (0.50, 0.50)),
    "rescue_beam":     ((0.50, 0.48), (0.50, 0.48)),
}


def draw_hud_stamp(frame: Image.Image, text: str, accent: tuple[int, int, int]) -> None:
    """Draws a crisp screen-space dateline stamp at integer coordinates inside safe margins (never clipped or resampled)."""
    if not text:
        return
    w, _ = frame.size
    dr = ImageDraw.Draw(frame)
    sz = 26
    f = get_font(sz)
    bb = dr.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    max_tw = w - 180
    if tw > max_tw:
        sz = max(18, int(sz * max_tw / max(1, tw)))
        f = get_font(sz)
        bb = dr.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]

    x, y = 56, 44
    pad_x, pad_y = 22, 12
    bx1 = min(w - 56, x + tw + pad_x * 2 + 10)
    by1 = y + th + pad_y * 2
    dr.rounded_rectangle([x, y, bx1, by1], radius=10, fill=WHITE, outline=INK, width=4)
    dr.rounded_rectangle([x, y, x + 12, by1], radius=4, fill=accent)
    dr.text((x + pad_x + 6, y + pad_y - 2), text, fill=INK, font=f)


def draw_panel(panel: dict, pw: int = 2360, ph: int = 1328) -> Image.Image:
    """Convenience single-call helper used by export_stills and design sheets."""
    bg = build_panel_backdrop(panel, pw=pw, ph=ph)
    im = render_animated_panel(bg, panel, t_s=0.6, u_panel=0.45, talk_amp=0.25)
    sc = panel["scene"]
    accent = hex_rgb(sc.get("accent", "#3B82F6"))
    label = sc.get("label", "")
    day = sc.get("day")
    banner_txt = label
    if day is not None and f"DAY {day}" not in banner_txt.upper():
        banner_txt = f"{banner_txt}  ·  DAY {day}" if banner_txt else f"DAY {day}"
    if banner_txt:
        draw_hud_stamp(im, banner_txt.upper(), accent)
    return im
