"""Procedural 3D-perspective liminal & planet kits (pure numpy + OpenCV + Pillow, zero external assets),
plus loader for custom local stills or Blender Cycles renders."""
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .crt import pixelate

DOOR_KITS = ("corridor", "poolroom", "motel", "arcade", "stairwell", "subway", "greenhouse", "library")
PLANET_KITS = ("amber_grass", "ice_rings", "cobalt_sea", "glass_dunes", "monolith_fog", "biolum_forest")
ALL_KITS = DOOR_KITS + PLANET_KITS


def _grad(w, h, top_rgb, bot_rgb):
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    a = np.array(top_rgb, np.float32)[None, None, :] * (1.0 - t) + np.array(bot_rgb, np.float32)[None, None, :] * t
    return np.broadcast_to(a, (h, w, 3)).copy()


def _checker_plane(w, h, y_horizon, y_bottom, c1, c2, scale_x=6.0, z_scale=3.2, fog_rgb=(10, 12, 16)):
    """Perspective-projected floor or ceiling plane."""
    hh = max(1, y_bottom - y_horizon)
    yy = np.arange(hh, dtype=np.float32)[:, None] + 1.0
    depth = (hh / yy) * z_scale
    xx = (np.arange(w, dtype=np.float32)[None, :] - w * 0.5) / (w * 0.5)
    wx = xx * depth * scale_x
    wz = depth
    chk = ((np.floor(wx) + np.floor(wz)) % 2 == 0).astype(np.float32)[..., None]
    col = np.array(c1, np.float32) * chk + np.array(c2, np.float32) * (1.0 - chk)
    fog = np.clip(1.0 - np.exp(-depth[..., None] * 0.11), 0.0, 0.92)
    out = col * (1.0 - fog) + np.array(fog_rgb, np.float32) * fog
    return np.clip(out, 0, 255).astype(np.uint8)


def _render_liminal(kit, variant="wide", seed=1, size=(720, 1280)):
    w, h = size
    rng = np.random.RandomState(seed * 31 + sum(map(ord, kit)))
    palettes = {
        "corridor":   dict(wall=(194, 182, 122), wall_dk=(118, 108, 64), ceil=(216, 212, 184), fl1=(156, 142, 88), fl2=(136, 122, 72), fog=(26, 24, 14), lamp=(255, 252, 224), door=(96, 62, 38)),
        "poolroom":   dict(wall=(188, 226, 232), wall_dk=(98, 152, 168), ceil=(224, 242, 246), fl1=(64, 186, 204), fl2=(44, 154, 178), fog=(18, 46, 58), lamp=(228, 252, 255), door=(52, 112, 128)),
        "motel":      dict(wall=(48, 72, 98),    wall_dk=(24, 38, 56),   ceil=(20, 28, 44),    fl1=(58, 62, 72),   fl2=(46, 50, 60),   fog=(10, 14, 24), lamp=(255, 198, 112), door=(38, 138, 142)),
        "arcade":     dict(wall=(44, 28, 74),    wall_dk=(22, 14, 42),   ceil=(18, 12, 34),    fl1=(62, 28, 96),   fl2=(28, 68, 112),  fog=(12, 8, 26),  lamp=(255, 92, 186),  door=(78, 214, 236)),
        "stairwell":  dict(wall=(164, 170, 176), wall_dk=(92, 98, 106),  ceil=(196, 202, 208), fl1=(118, 124, 132),fl2=(98, 104, 112), fog=(22, 26, 32), lamp=(236, 244, 255), door=(142, 54, 48)),
        "subway":     dict(wall=(206, 214, 204), wall_dk=(112, 124, 114),ceil=(142, 150, 144), fl1=(82, 86, 88),   fl2=(68, 72, 74),   fog=(14, 18, 16), lamp=(214, 255, 228), door=(44, 96, 68)),
        "greenhouse": dict(wall=(146, 188, 154), wall_dk=(68, 106, 76),  ceil=(198, 228, 212), fl1=(92, 118, 82),  fl2=(74, 98, 66),   fog=(22, 38, 26), lamp=(244, 252, 218), door=(84, 128, 78)),
        "library":    dict(wall=(128, 88, 58),   wall_dk=(68, 44, 28),   ceil=(168, 142, 112), fl1=(112, 74, 48),  fl2=(88, 56, 36),   fog=(18, 12, 8),  lamp=(255, 222, 164), door=(146, 98, 54)),
    }
    p = palettes.get(kit, palettes["corridor"])
    danger_tint = variant == "outcome" and (seed % 3 == 0)
    vp_x = int(w * (0.5 + (rng.uniform(-0.10, 0.10) if variant != "wide" else rng.uniform(-0.04, 0.04))))
    vp_y = int(h * (0.44 if variant == "wide" else (0.48 if variant == "detail" else 0.41)))

    canvas = _grad(w, h, p["ceil"], p["fog"])
    # Perspective ceiling and floor
    ceil_plane = _checker_plane(w, vp_y, 0, vp_y, p["ceil"], p["wall"], scale_x=4.5, z_scale=2.6, fog_rgb=p["fog"])[::-1]
    floor_plane = _checker_plane(w, h - vp_y, vp_y, h, p["fl1"], p["fl2"],
                                 scale_x=5.5 if kit != "poolroom" else 8.0, z_scale=3.0, fog_rgb=p["fog"])
    canvas[:vp_y] = ceil_plane
    canvas[vp_y:] = floor_plane

    im = Image.fromarray(canvas.astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")

    # Receding corridor walls & pillars
    depths = [0.0, 0.22, 0.42, 0.58, 0.71, 0.81, 0.89]
    boxes = []
    for k in depths:
        bx0 = int(vp_x * k)
        bx1 = int(w - (w - vp_x) * k)
        by0 = int(vp_y * k)
        by1 = int(h - (h - vp_y) * k)
        boxes.append((bx0, by0, bx1, by1, k))

    for i in range(len(boxes) - 1):
        x0, y0, x1, y1, k0 = boxes[i]
        nx0, ny0, nx1, ny1, k1 = boxes[i + 1]
        shade = 1.0 - 0.62 * k0
        wc = tuple(int(v * shade) for v in (p["wall"] if i % 2 == 0 else p["wall_dk"]))
        # Left & right receding walls
        d.polygon([(x0, y0), (nx0, ny0), (nx0, ny1), (x0, y1)], fill=wc + (255,), outline=p["fog"] + (180,))
        d.polygon([(x1, y0), (nx1, ny0), (nx1, ny1), (x1, y1)], fill=wc + (255,), outline=p["fog"] + (180,))
        # Ceiling fluorescent strip light
        lx0 = int((x0 + x1) * 0.5 - max(6, (x1 - x0) * 0.11))
        lx1 = int((x0 + x1) * 0.5 + max(6, (x1 - x0) * 0.11))
        ly = int((y0 + ny0) * 0.5)
        lamp_on = not (danger_tint and i >= 3)
        if lamp_on:
            lc = (255, 84, 72) if (danger_tint and i == 2) else p["lamp"]
            d.rectangle([lx0, ly, lx1, ly + max(4, int(14 * (1 - k0)))], fill=lc + (245,))
        # Side doors or arches
        if i in (1, 2, 3):
            dy_top = int(y1 - (y1 - y0) * 0.68)
            dy_bot = int(y1 - (y1 - y0) * 0.04)
            dx_a = int(x0 + (nx0 - x0) * 0.32)
            dx_b = int(x0 + (nx0 - x0) * 0.78)
            d.polygon([(dx_a, dy_top), (dx_b, dy_top + int(12 * (1 - k0))), (dx_b, dy_bot - int(14 * (1 - k0))), (dx_a, dy_bot)],
                      fill=p["door"] + (245,))

    # End wall & focal object based on variant
    ex0, ey0, ex1, ey1, _ = boxes[-1]
    d.rectangle([ex0, ey0, ex1, ey1], fill=p["fog"] + (255,))
    ew, eh = ex1 - ex0, ey1 - ey0
    door_w, door_h = int(ew * 0.42), int(eh * 0.72)
    dx0 = (ex0 + ex1 - door_w) // 2
    dy0 = ey1 - door_h
    end_col = (255, 76, 64) if danger_tint else (p["lamp"] if variant == "outcome" else p["door"])
    d.rounded_rectangle([dx0, dy0, dx0 + door_w, ey1], radius=max(6, door_w // 2), fill=end_col + (240,))

    # Kit-specific architectural details (no generic clip-art boxes)
    if kit == "poolroom":
        # Sunken tiled water basin rim + chrome pool ladder rails
        by = int(h * 0.62)
        d.line([(0, by), (w, by)], fill=(210, 245, 250, 220), width=4)
        if variant in ("detail", "wide"):
            rx = int(w * (0.24 if seed % 2 == 0 else 0.76))
            for off in (-18, 18):
                d.line([(rx + off, by - 95), (rx + off, by + 65)], fill=(215, 232, 238, 235), width=5)
                d.arc([rx + off - 14, by - 115, rx + off + 14, by - 75], 180, 360, fill=(235, 248, 252, 235), width=5)
            for ry in (by - 45, by - 12, by + 22):
                d.line([(rx - 18, ry), (rx + 18, ry)], fill=(195, 218, 226, 235), width=4)
    elif kit == "motel":
        # Exterior motel walkway guardrail + backlit room-number plaque
        ry_top, ry_bot = int(h * 0.64), int(h * 0.78)
        d.line([(0, ry_top), (ex0, int(ey1 - eh * 0.28))], fill=(120, 142, 168, 230), width=5)
        for bx in range(28, max(36, ex0), 34):
            t_k = bx / max(1.0, ex0)
            yt = int(ry_top * (1 - t_k) + (ey1 - eh * 0.28) * t_k)
            yb = int(ry_bot * (1 - t_k) + ey1 * t_k)
            d.line([(bx, yt), (bx, yb)], fill=(86, 104, 128, 215), width=3)
    elif kit == "arcade":
        # Angled upright CRT arcade cabinet row with glowing marquees & bezels
        for side_s in (-1, 1):
            for ci in (1, 2):
                bx0, by0, bx1, by1, k0 = boxes[ci]
                cx = bx0 + int(w * 0.08) if side_s < 0 else bx1 - int(w * 0.16)
                cw = max(24, int(w * 0.09 * (1 - 0.45 * k0)))
                ch = max(56, int(h * 0.24 * (1 - 0.45 * k0)))
                cy = int(by1 - ch - 12)
                d.rectangle([cx, cy, cx + cw, cy + ch], fill=(18, 12, 34, 250), outline=(92, 54, 142, 220), width=2)
                d.rectangle([cx + 4, cy + 6, cx + cw - 4, cy + int(ch * 0.16)], fill=(255, 86, 192, 235))
                sc_col = (74, 228, 246, 225) if (ci + seed) % 2 == 0 else (188, 96, 255, 225)
                d.rectangle([cx + 5, cy + int(ch * 0.22), cx + cw - 5, cy + int(ch * 0.54)], fill=sc_col)
    elif kit == "stairwell":
        # Concrete descending steps + painted tubular steel handrail
        n_steps = 7
        for si in range(n_steps):
            sy = int(ey1 + (h - ey1) * (si / n_steps))
            sy2 = int(ey1 + (h - ey1) * ((si + 0.55) / n_steps))
            sx0 = int(ex0 * (1 - si / n_steps))
            sx1 = int(ex1 + (w - ex1) * (si / n_steps))
            d.rectangle([sx0, sy, sx1, sy2], fill=(74, 80, 88, 220))
            d.line([(sx0, sy), (sx1, sy)], fill=(188, 194, 202, 210), width=2)
        d.line([(int(w * 0.08), int(h * 0.56)), (ex0 + 6, int(ey1 - eh * 0.34))], fill=(196, 72, 62, 235), width=5)

    if kit == "poolroom":
        # Water specular ripples on lower 38%
        arr = np.array(im, dtype=np.float32)
        y_w = int(h * 0.62)
        yy, xx = np.mgrid[y_w:h, 0:w].astype(np.float32)
        rip = np.sin(xx * 0.06 + yy * 0.14 + seed) * np.cos(yy * 0.09 - seed)
        arr[y_w:, :, 1] = np.clip(arr[y_w:, :, 1] + rip * 18.0, 0, 255)
        arr[y_w:, :, 2] = np.clip(arr[y_w:, :, 2] + rip * 26.0, 0, 255)
        im = Image.fromarray(arr.astype(np.uint8))

    # Soft bloom around bright fixtures
    arr = np.array(im, dtype=np.float32)
    bright = np.maximum(0.0, arr - 195.0)
    bloom = cv2.GaussianBlur(bright, (0, 0), sigmaX=max(8, w // 45))
    arr = np.clip(arr + bloom * 0.85, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def _render_planet(kit, variant="wide", seed=1, size=(720, 1280)):
    w, h = size
    rng = np.random.RandomState(seed * 47 + sum(map(ord, kit)))
    themes = {
        "amber_grass":   dict(sky0=(28, 18, 44),  sky1=(196, 118, 54), gnd0=(214, 152, 46), gnd1=(118, 72, 24), moon=(255, 224, 162), ring=(242, 186, 108)),
        "ice_rings":     dict(sky0=(8, 16, 36),   sky1=(58, 118, 168), gnd0=(186, 226, 246),gnd1=(84, 134, 174),moon=(232, 248, 255), ring=(154, 216, 255)),
        "cobalt_sea":    dict(sky0=(10, 22, 58),  sky1=(42, 96, 188),  gnd0=(28, 84, 176),  gnd1=(12, 38, 96),  moon=(255, 198, 124), ring=(116, 178, 255)),
        "glass_dunes":   dict(sky0=(36, 14, 38),  sky1=(178, 72, 98),  gnd0=(228, 168, 184),gnd1=(128, 68, 92), moon=(255, 236, 214), ring=(255, 152, 178)),
        "monolith_fog":  dict(sky0=(14, 18, 20),  sky1=(68, 88, 84),   gnd0=(86, 102, 98),  gnd1=(34, 42, 40),  moon=(214, 68, 58),   ring=(156, 182, 174)),
        "biolum_forest": dict(sky0=(8, 24, 28),   sky1=(26, 98, 92),   gnd0=(38, 168, 136), gnd1=(16, 68, 58),  moon=(168, 255, 224), ring=(92, 236, 196)),
    }
    th = themes.get(kit, themes["amber_grass"])
    hor = int(h * (0.52 if variant == "wide" else (0.46 if variant == "detail" else 0.56)))
    sky = _grad(w, hor, th["sky0"], th["sky1"])
    gnd = _grad(w, h - hor, th["gnd0"], th["gnd1"])

    # Starfield in upper sky
    for _ in range(180):
        sx, sy = rng.randint(0, w), rng.randint(0, max(10, int(hor * 0.78)))
        sky[sy:sy + 2, sx:sx + 2] = rng.randint(170, 255)

    # Terrain ridges via layered sine waves
    canvas = np.vstack([sky, gnd])
    xx = np.arange(w, dtype=np.float32)
    for layer in range(4):
        amp = h * (0.045 - layer * 0.008)
        freq = (2.2 + layer * 1.7) / w * 2.0 * math.pi
        ridge = hor - amp * 0.4 + amp * np.sin(xx * freq + seed * (layer + 1)) + amp * 0.45 * np.cos(xx * freq * 2.1 - layer)
        col = tuple(int(th["gnd0"][c] * (0.85 - 0.16 * layer) + th["gnd1"][c] * (0.15 + 0.16 * layer)) for c in range(3))
        for x_i in range(w):
            ry = max(0, min(h - 1, int(ridge[x_i])))
            canvas[ry:min(h, ry + int(h * 0.18)), x_i] = col

    im = Image.fromarray(canvas.astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")

    # Giant planet / moon + rings in sky
    mx = int(w * (0.64 if seed % 2 == 0 else 0.36))
    my = int(hor * 0.46)
    mr = int(w * (0.21 if variant != "outcome" else 0.28))
    d.ellipse([mx - int(mr * 1.9), my - int(mr * 0.36), mx + int(mr * 1.9), my + int(mr * 0.36)],
              outline=th["ring"] + (190,), width=max(4, w // 90))
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=th["moon"] + (240,))
    d.ellipse([mx - mr + int(mr * 0.28), my - mr, mx + mr + int(mr * 0.35), my + mr], fill=th["sky0"] + (175,))

    # Alien monoliths / structures / spire silhouettes
    n_spires = 3 if variant == "wide" else (1 if variant == "detail" else 5)
    for j in range(n_spires):
        px = int(w * (0.22 + 0.56 * ((j + 0.5) / max(1, n_spires))) + rng.randint(-35, 35))
        py_base = int(hor + (h - hor) * (0.24 + 0.12 * (j % 2)))
        pw = int(w * (0.11 if variant == "detail" else 0.055))
        ph = int(h * (0.24 if variant == "detail" else 0.15))
        d.polygon([(px - pw, py_base), (px - int(pw * 0.35), py_base - ph),
                   (px + int(pw * 0.35), py_base - ph), (px + pw, py_base)],
                  fill=th["gnd1"] + (245,), outline=th["ring"] + (150,))
    return im


def load_scene(scene_spec, base_dir, size=(1080, 1920), lowpixel=False):
    """Resolve a beat's scene spec ('kit:poolroom:wide:3', dict, or relative image path) into an RGB PIL Image."""
    gen_size = (540, 960) if not lowpixel else (360, 640)
    if isinstance(scene_spec, dict):
        kit = scene_spec["kit"]
        variant = scene_spec.get("variant", "wide")
        seed = int(scene_spec.get("seed", 1))
        im = (_render_planet if kit in PLANET_KITS else _render_liminal)(kit, variant, seed, size=gen_size)
    elif isinstance(scene_spec, str) and scene_spec.startswith("kit:"):
        parts = scene_spec.split(":")
        kit = parts[1] if len(parts) > 1 else "corridor"
        variant = parts[2] if len(parts) > 2 else "wide"
        seed = int(parts[3]) if len(parts) > 3 else 1
        im = (_render_planet if kit in PLANET_KITS else _render_liminal)(kit, variant, seed, size=gen_size)
    else:
        rel = str(scene_spec)
        cand = rel if os.path.isabs(rel) else os.path.join(base_dir, rel)
        if not os.path.exists(cand) and not os.path.splitext(cand)[1]:
            for ext in (".png", ".jpg", ".jpeg"):
                if os.path.exists(cand + ext):
                    cand = cand + ext
                    break
        if not os.path.exists(cand):
            raise FileNotFoundError(f"Scene image not found: {scene_spec}")
        im = Image.open(cand).convert("RGB")

    if lowpixel:
        if im.size == (360, 640):
            return im.resize(size, Image.NEAREST)
        lp = pixelate(im, levels=14, size=(360, 640))
        return lp.resize(size, Image.NEAREST)
    if im.size != size:
        s = max(size[0] / im.width, size[1] / im.height)
        r = im.resize((max(size[0], round(im.width * s)), max(size[1], round(im.height * s))), Image.LANCZOS)
        x0, y0 = (r.width - size[0]) // 2, (r.height - size[1]) // 2
        return r.crop((x0, y0, x0 + size[0], y0 + size[1]))
    return im
