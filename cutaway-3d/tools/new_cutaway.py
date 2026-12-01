"""Scaffold ready-to-render cutaway-3d JSON specs from topics/grammar.json."""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "topics"))
from topics import Grammar  # noqa: E402

ROLES = ["HOOK", "BREAK", "FIX", "PROOF", "NAME", "NEED", "ESCALATE", "CLIFF"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate cutaway-3d spec JSON files from grammar.json")
    ap.add_argument("--n", type=int, default=6, help="Number of specs to scaffold")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(ROOT / "stories" / "batch"))
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    g = Grammar(ROOT / "topics" / "grammar.json")
    combos = list(g.combos())
    rng = random.Random(args.seed)
    rng.shuffle(combos)

    seen = set()
    written = 0
    for c in combos:
        o = g.render(rng, *c)
        if o["kit"] not in ("shed", "haystack", "treehouse") or o["cast"] not in ("soldier", "bear", "zombie"):
            continue
        key = (c[0]["id"], c[1]["id"])
        if key in seen:
            continue
        seen.add(key)
        spec = {
            "id": o["id"],
            "title": o["title"][0].upper() + o["title"][1:],
            "kit": o["kit"],
            "cast": o["cast"],
            "fps": 30,
            "resolution": [1080, 1920],
            "samples": 16,
            "beats": [{"role": r, "text": line} for r, line in zip(ROLES, o["beats"])],
            "parts": [{"word": w, "part": p, "mode": "pop"} for w, p in o["parts"]],
            "voice": {"engine": "kokoro", "voice": "am_fenrir", "speed": 1.12},
            "captions": {"enabled": True, "font_size": 84, "y_ratio": 0.50, "max_words": 2},
            "sfx": False,
            "music": None,
        }
        dst = out_dir / f"{o['id']}.json"
        dst.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {dst}")
        written += 1
        if written >= args.n:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
