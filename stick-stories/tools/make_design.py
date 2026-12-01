"""Export palettes.svg and presets_sheet.png into stick-stories/design/."""
from __future__ import annotations

import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
from stickstory.draw import draw_panel  # noqa: E402
from stickstory.spec import BUILTIN_PRESETS  # noqa: E402

DESIGN = ROOT / "design"


def write_palettes() -> None:
    swatches = [
        ("Canvas White", "#FFFFFF"),
        ("Bold Ink", "#141418"),
        ("Limestone Grey", "#6B7280"),
        ("Turf Green", "#4AA352"),
        ("Blueprint Blue", "#3B82F6"),
        ("Expedition Amber", "#F59E0B"),
        ("Lamp Glow", "#FEF08A"),
        ("Alert Coral", "#EF4444"),
    ]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="230" viewBox="0 0 960 230">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
    ]
    for i, (nm, hx) in enumerate(swatches):
        c, r = i % 4, i // 4
        x, y = 24 + c * 232, 20 + r * 102
        lines.append(f'<rect x="{x}" y="{y}" width="210" height="58" rx="8" fill="{hx}" stroke="#141418" stroke-width="2"/>')
        lines.append(f'<text x="{x}" y="{y + 78}" font-family="sans-serif" font-size="13" font-weight="700" fill="#141418">{nm} ({hx})</text>')
    lines.append("</svg>")
    (DESIGN / "palettes.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_presets_sheet() -> None:
    cols, rows = 4, 2
    tw, th = 420, 236
    sheet = Image.new("RGB", (cols * tw + 40, rows * th + 80), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for idx, preset in enumerate(BUILTIN_PRESETS):
        p = {
            "id": f"p{idx}",
            "narration": preset,
            "scene": {"preset": preset, "label": preset.replace("_", " ").upper(), "accent": "#3B82F6", "pose": "stand"},
        }
        im = draw_panel(p, pw=2360, ph=1328).resize((tw - 16, th - 16), Image.LANCZOS)
        x = 20 + (idx % cols) * tw + 8
        y = 48 + (idx // cols) * th + 8
        sheet.paste(im, (x, y))
        dr.rectangle([x, y, x + tw - 16, y + th - 16], outline=(20, 20, 24), width=2)
    sheet.save(DESIGN / "presets_sheet.png")


def main() -> int:
    DESIGN.mkdir(parents=True, exist_ok=True)
    write_palettes()
    write_presets_sheet()
    print(f"Exported design sheets to {DESIGN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
