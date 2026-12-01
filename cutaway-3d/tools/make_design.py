"""Export design system visuals (palettes.svg, turn_chain.png, kits_overview.png) into design/."""
from __future__ import annotations

import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
FONT_PATH = ROOT / "engine" / "assets" / "Montserrat-ExtraBold.ttf"


def _font(sz: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if FONT_PATH.exists():
        return ImageFont.truetype(str(FONT_PATH), sz)
    return ImageFont.load_default()


def write_palettes_svg() -> None:
    swatches = [
        ("Soil Cross-Section", "#5B3B24"),
        ("Turf Grass", "#4E8B3A"),
        ("Pine Planks", "#C79A63"),
        ("Shingle Roof", "#9E352B"),
        ("Copper Pipe", "#C87544"),
        ("Terracotta Pot", "#B85238"),
        ("Caption Yellow", "#FFD400"),
        ("Caption Cyan", "#3FE0FF"),
        ("Caption Green", "#5CFF5C"),
        ("Caption Coral", "#FF4D6D"),
    ]
    w, h = 1000, 250
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
    ]
    for i, (name, hx) in enumerate(swatches):
        col = i % 5
        row = i // 5
        x = 24 + col * 192
        y = 22 + row * 108
        lines.append(f'<rect x="{x}" y="{y}" width="172" height="62" rx="8" fill="{hx}" stroke="#1E1E22" stroke-width="1.5"/>')
        lines.append(f'<text x="{x}" y="{y + 82}" font-family="sans-serif" font-size="13" font-weight="700" fill="#18181B">{name} ({hx})</text>')
    lines.append("</svg>")
    (DESIGN / "palettes.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_turn_chain_png() -> None:
    im = Image.new("RGB", (1280, 420), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    f_title = _font(28)
    f_role = _font(19)
    f_sub = _font(13)
    dr.text((40, 28), "CUTAWAY 3D  ·  8-BEAT TURN CHAIN (~34s, 120-135 WORDS)", fill=(20, 20, 24), font=f_title)

    beats = [
        ("1. HOOK", "Enter shelter + threat", "#18181B"),
        ("2. BREAK", "Threat defeats hiding spot", "#B91C1C"),
        ("3. FIX", "Build cutaway upgrade", "#0F766E"),
        ("4. PROOF", "Threat tests & misses", "#1D4ED8"),
        ("5. NAME", "Title over PROOF shot", "#4338CA"),
        ("6. NEED", "Air / heat / food fix", "#0F766E"),
        ("7. ESCALATE", "Counter-measure lands", "#B45309"),
        ("8. CLIFF", "Unresolved final threat", "#991B1B"),
    ]
    for i, (role, desc, hx) in enumerate(beats):
        c = i % 4
        r = i // 4
        x = 40 + c * 304
        y = 96 + r * 150
        rgb = tuple(int(hx[j : j + 2], 16) for j in (1, 3, 5))
        dr.rounded_rectangle([x, y, x + 280, y + 118], radius=14, fill=(248, 249, 251), outline=rgb, width=3)
        dr.rectangle([x, y, x + 280, y + 40], fill=rgb)
        dr.text((x + 14, y + 9), role, fill=(255, 255, 255), font=f_role)
        dr.text((x + 14, y + 62), desc, fill=(32, 32, 38), font=f_sub)
    im.save(DESIGN / "turn_chain.png")


def write_kits_overview_png(stills: list[Path] | None = None) -> None:
    im = Image.new("RGB", (1280, 560), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    f_title = _font(28)
    f_card = _font(21)
    f_sub = _font(14)
    dr.text((40, 28), "BUILT-IN PROCEDURAL SHELTER KITS  ·  Y=0 CUTAWAY PLANE", fill=(20, 20, 24), font=f_title)
    kits = [
        ("SHED KIT", "False-floor garden shed", "Booleaned soil pit, sliding pine trapdoor, air hose & flower pot"),
        ("HAYSTACK KIT", "Haystack oak bunker", "Half-dome straw cutaway, oak crate, copper air pipe & 4 steel stakes"),
        ("TREEHOUSE KIT", "Drawbridge treehouse", "Elevated cabin, retractable rope ladder, steel hatch, pulley & cables"),
    ]
    for i, (kname, sub, parts) in enumerate(kits):
        x = 40 + i * 405
        y = 92
        dr.rounded_rectangle([x, y, x + 385, y + 430], radius=16, fill=(255, 255, 255), outline=(30, 30, 36), width=2)
        if stills and i < len(stills) and stills[i].exists():
            sp = Image.open(stills[i]).convert("RGB")
            # Center crop 16:10 window from the 9:16 render
            sw, sh = sp.size
            ch = int(sw * 0.62)
            cy0 = max(0, int(sh * 0.36) - ch // 2)
            crop = sp.crop((0, cy0, sw, min(sh, cy0 + ch))).resize((345, 214), Image.LANCZOS)
            im.paste(crop, (x + 20, y + 20))
            dr.rectangle([x + 20, y + 20, x + 365, y + 234], outline=(24, 24, 28), width=2)
        dr.text((x + 22, y + 252), kname, fill=(20, 20, 24), font=f_card)
        dr.text((x + 22, y + 286), sub, fill=(65, 65, 75), font=f_sub)
        wy = y + 318
        for ln in textwrap.wrap(parts, width=36):
            dr.text((x + 22, wy), ln, fill=(90, 90, 102), font=f_sub)
            wy += 22
    im.save(DESIGN / "kits_overview.png")


def main() -> int:
    DESIGN.mkdir(parents=True, exist_ok=True)
    write_palettes_svg()
    write_turn_chain_png()
    stills = [DESIGN / f"_kit_{k}.jpg" for k in ("shed", "haystack", "treehouse")]
    write_kits_overview_png(stills if all(p.exists() for p in stills) else None)
    print(f"Exported design sheets to {DESIGN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
