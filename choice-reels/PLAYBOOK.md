# Choice Reels: Agent Playbook

Follow these steps in order to turn **one premise** into **one finished 9:16 choice reel**.

```
1 premise -> 2 four options -> 3 three-cut arcs -> 4 scene kits -> 5 spec JSON -> 6 validate -> 7 stills -> 8 render -> 9 check
```

## 1. Premise (`topics/premises.csv`)
Pick a clear choice hook with one non-negotiable rule:
- **Choose a door:** *"You must stay inside until the 6 AM bell. No switching."*
- **Choose a planet:** *"Your pod lands for one full year. No rescue ship comes early."*

## 2. Four Options with Mixed Outcomes
Every reel has **4 options** (`01`–`04`). Mix the outcome tiers so viewers can't guess:
- `SAFE`: genuinely safe, cosy, or rewarding with no hidden catch.
- `STORY`: a short twist or discovery that resolves memorably (e.g. fixing a forgotten survey rover or winning a ticket home).
- `MEDIUM`: survivable only if you follow the clue in Cut 2.
- `DANGEROUS`: an unmistakable threat or trap (`Not safe`).

## 3. Three Cuts per Option (No Unclear Endings)
Write 1–2 punchy sentences per cut:
1. **Entrance (`oNc1`)**: Name the space and establish the atmosphere + `card: {"small": "Door N", "big": "..."}`.
2. **Clue (`oNc2`)**: One specific object in the room/world that hints at what happens next.
3. **Reveal (`oNc3`)**: State the exact outcome clearly + `"stamp": "SAFE" | "STORY" | "MEDIUM" | "DANGEROUS"`.

Wrap the 12 option cuts with 2 short `menu` beats at the start (hook + countdown) and 1 `recap` beat at the end asking viewers to comment their number.

## 4. Assign Unique Scenes (Never Repeat)
Use built-in procedural kits (`kit:<name>:<variant>:<seed>`) or your own 9:16 plates (e.g. rendered with `tools/blender_kits.py`):
- **Door / interior kits:** `corridor`, `poolroom`, `motel`, `arcade`, `stairwell`, `subway`, `greenhouse`, `library`
- **Planet / world kits:** `amber_grass`, `ice_rings`, `cobalt_sea`, `glass_dunes`, `monolith_fog`, `biolum_forest`
- Variants: `wide`, `detail`, `outcome`. Every `cut` beat in a reel must use a unique scene.

## 5. Validate, Preview Stills, and Render
```bash
cd engine
python -m choicereel validate ../stories/choose-door-bell.json
python -m choicereel stills   ../stories/choose-door-bell.json --draft
python -m choicereel render   ../stories/choose-door-bell.json --out ../out
```

## 6. Quality Check
1. Open `<id>_contact.jpg` and verify all 4 menu tiles, 12 distinct cut scenes, readable captions, and all 4 outcome stamps.
2. Listen end to end: voice gaps stay under `0.4 s`, analog tape static sits softly underneath, and if you configured optional CC0 `music`, confirm every option switches track cleanly.

## 7. Mass Production
```bash
python tools/new_reel.py --from-csv topics/premises.csv --out stories/batch
cd engine && python -m choicereel batch ../stories/batch --out ../out
```
