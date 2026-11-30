# Choice Reels: Design System

Every visual element in `choice-reels/` is generated deterministically in Python (`engine/choicereel/draw.py`, `crt.py`, and `scenes.py`). Run `python tools/make_design.py` to regenerate all visual exports in this folder:

| File | Contents |
|---|---|
| `palettes.svg` | Core canvas, caption stroke, and outcome-tier color tokens |
| `tiers.png` | `SAFE`, `STORY`, `MEDIUM`, and `DANGEROUS` stamp treatments |
| `menu_doors.png` | 2x2 floating arched-door menu / recap board under standard CRT |
| `menu_planets.png` | 2x2 dithered planet-sphere menu / recap board under strong low-pixel CRT |
| `kits_sheet.jpg` | Contact sheet of all 14 built-in procedural 3D-perspective kits |

## Core Taste & Pacing Rules

1. **Always 9:16 vertical (`1080x1920`).**
2. **Clear 3-beat option arcs.** Every option has 3 distinct cuts:
   - Cut 1: Wide establishing view + option title card (`Door 1 / The Heated Tile Pool`).
   - Cut 2: Concrete clue or sensory detail (`working wall clock`, `brass token`, `rover dish`).
   - Cut 3: Unmistakable payoff + slam-in outcome stamp (`SAFE`, `STORY`, `MEDIUM`, or `DANGEROUS`).
3. **Zero scene repeats.** Validator rejects any spec that reuses the same scene/kit variant inside a reel.
4. **No dead holds.** Every cut runs a continuous Ken Burns push/pan, and beats longer than `3.6 s` automatically split into multi-angle camera reframes on word boundaries.
5. **Adaptive Pixelify typography.** Captions render in `PixelifySans-Bold` with a thick black stroke, hard drop shadow, and a scene-luminance-adaptive dark halo so bright poolroom tiles never wash out text.
6. **CRT cohesion.** Subtle scanlines, slow rolling phosphor band, 1 px RGB chroma offset, periodic row jitter, and a 4-frame static tear at hard cuts bind procedural/3D/custom plates into one cohesive analog tape aesthetic.
7. **Audio discipline.** No background music by default. When the optional `music` hook is enabled with CC0/licensed beds, adjacent options **must switch tracks** (enforced by `choicereel validate`).
