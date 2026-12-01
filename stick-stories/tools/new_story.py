"""Scaffold a starter 12-panel stick-story JSON spec from topics/premises.csv."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRESET_CYCLE = [
    "surface_entry", "shaft_descent", "cutaway_cave", "tent_camp",
    "desk_log", "isolation_sleep", "clock_drift", "rescue_beam",
]
CAM_CYCLE = ["zoom_in", "pan_down", "zoom_out", "pan_right", "zoom_in", "pan_left"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a stick-story spec from topics/premises.csv")
    ap.add_argument("--id", required=True, help="Row id from topics/premises.csv")
    ap.add_argument("--out", default=str(ROOT / "stories"))
    args = ap.parse_args()

    rows = list(csv.DictReader((ROOT / "topics" / "premises.csv").open(encoding="utf-8")))
    match = next((r for r in rows if r["id"] == args.id), None)
    if not match:
        raise KeyError(f"Topic id '{args.id}' not found in premises.csv")

    panels = []
    for i in range(8):
        panels.append({
            "id": f"p{i+1:02d}",
            "narration": f"{match['summary']}." if i == 0 else f"Replace beat {i+1} with a verified, sourced sentence.",
            "camera": CAM_CYCLE[i % len(CAM_CYCLE)],
            "scene": {
                "preset": PRESET_CYCLE[i % len(PRESET_CYCLE)],
                "label": f"{match['location'].upper()} · {match['year']}" if i == 0 else "",
                "accent": "#3B82F6",
                "pose": "stand",
            },
        })

    spec = {
        "id": match["id"],
        "title": match["title"],
        "fps": 30,
        "resolution": [1920, 1080],
        "panels": panels,
        "voice": {"engine": "kokoro", "voice": "am_fenrir", "speed": 1.05},
        "sfx": False,
        "music": None,
        "sources": ["Add verified primary source citation before rendering."],
    }
    dst = Path(args.out).resolve() / f"{match['id']}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Scaffolded {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
