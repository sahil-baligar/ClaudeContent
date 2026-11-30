"""Export the choice-reels design system directly from engine code into design/."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "engine"))

from PIL import Image
from choicereel.crt import CRT
from choicereel.draw import MenuBoard, TIER_COLORS, stext
from choicereel.scenes import ALL_KITS, load_scene

OUT = os.path.join(ROOT, "design")


def export_palettes():
    rows = []
    y = 32
    items = [("BG", (10, 10, 14)), ("TEXT", (255, 255, 255)), ("OUTLINE", (10, 10, 14))] + list(TIER_COLORS.items())
    x = 24
    for label, rgb in items:
        hx = "#%02x%02x%02x" % rgb
        rows.append(f'<rect x="{x}" y="{y}" width="110" height="56" rx="6" fill="{hx}" stroke="#0003"/>')
        rows.append(f'<text x="{x + 55}" y="{y + 76}" font-family="monospace" font-size="13" text-anchor="middle" fill="#111">{label}</text>')
        rows.append(f'<text x="{x + 55}" y="{y + 94}" font-family="monospace" font-size="12" text-anchor="middle" fill="#666">{hx}</text>')
        x += 126
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{x + 20}" height="145" viewBox="0 0 {x + 20} 145">' \
          f'<rect width="100%" height="100%" fill="#ffffff"/>{"".join(rows)}</svg>'
    open(os.path.join(OUT, "palettes.svg"), "w", encoding="utf-8").write(svg)


def export_tiers():
    im = Image.new("RGBA", (960, 260), (14, 16, 22, 255))
    xs = [130, 360, 590, 820]
    for x, (tier, col) in zip(xs, TIER_COLORS.items()):
        stext(im, (x, 130), tier, 44, fill=col, stroke=5)
    im.convert("RGB").save(os.path.join(OUT, "tiers.png"))


def export_menus_and_crt():
    door_imgs = [load_scene(f"kit:{k}:wide:{i+1}", ROOT, size=(720, 1280)) for i, k in enumerate(("poolroom", "motel", "arcade", "stairwell"))]
    door_spec = {"kind": "doors", "options": [{"tier": "SAFE", "label": "Warm & Safe"}, {"tier": "DANGEROUS", "label": "Room 09"},
                                              {"tier": "STORY", "label": "Ticket Out"}, {"tier": "DANGEROUS", "label": "No Exit"}]}
    mb_d = MenuBoard(door_spec, door_imgs, size=(720, 1280), lowpixel=False)
    Image.fromarray(CRT(720, 1280, "standard")(mb_d.frame(1.2, "Choose a door", "Stay until 6 AM", recap=True), 1.2, 28)).save(
        os.path.join(OUT, "menu_doors.png"))

    pl_imgs = [load_scene(f"kit:{k}:wide:{i+10}", ROOT, size=(720, 1280), lowpixel=True)
               for i, k in enumerate(("amber_grass", "ice_rings", "biolum_forest", "monolith_fog"))]
    pl_spec = {"kind": "planets", "options": [{"tier": "SAFE", "label": "Meadow"}, {"tier": "DANGEROUS", "label": "Freeze"},
                                              {"tier": "STORY", "label": "Beacon"}, {"tier": "DANGEROUS", "label": "Gravity"}]}
    mb_p = MenuBoard(pl_spec, pl_imgs, size=(720, 1280), lowpixel=True)
    Image.fromarray(CRT(720, 1280, "strong", lowpixel=True)(mb_p.frame(1.2, "Choose a planet", "Stay one year", recap=True), 1.2, 28)).save(
        os.path.join(OUT, "menu_planets.png"))

    # Kit contact sheet (all 14 procedural kits)
    tw, th = 216, 384
    cols = 7
    rows_n = (len(ALL_KITS) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows_n * (th + 8) + 8), (255, 255, 255))
    for idx, kit in enumerate(ALL_KITS):
        lp = kit in ("amber_grass", "ice_rings", "cobalt_sea", "glass_dunes", "monolith_fog", "biolum_forest")
        im = load_scene(f"kit:{kit}:wide:{idx+1}", ROOT, size=(tw, th), lowpixel=lp)
        lay = im.convert("RGBA")
        stext(lay, (tw // 2, th - 34), kit.replace("_", " "), 22, stroke=3, base=im)
        r, c = divmod(idx, cols)
        sheet.paste(lay.convert("RGB"), (8 + c * (tw + 8), 8 + r * (th + 8)))
    sheet.save(os.path.join(OUT, "kits_sheet.jpg"), quality=90)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    export_palettes()
    export_tiers()
    export_menus_and_crt()
    print("Exported design system to", OUT)
