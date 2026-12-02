# Stick Stories

Deterministic **16:9 (`1920x1080`) illustrated stick-figure story** engine: pure `#FFFFFF` canvas panels with bold black ink linework, expressive round-head stick characters, underground/architectural cross-section diagrams, pastel prop fills, smooth eased camera pans/pushes on every panel, and tight narration pacing with **no background music by default**. Supports both built-in procedural ink panels (`0` external models needed) and custom/AI-illustrated `16:9` panel folders (`panel.image`).

Part of the [ClaudeContent](../README.md) open content factory. Use it locally here, or for free at [rrender.ai](https://rrender.ai).

| Example / Asset | Description |
|---|---|
| [`examples/midnight-cave-1972.mp4`](examples/midnight-cave-1972.mp4) | *Two Hundred Days Without Time: Michel Siffre in Midnight Cave (1972)* — 16:9 animated stick-figure & cutaway diagram story, Kokoro narration, sourced facts |
| [`examples/kola-superdeep-1989.mp4`](examples/kola-superdeep-1989.mp4) | *Why Humans Stopped Digging at Forty Thousand Feet: Kola Superdeep Borehole (1989)* — 16:9 animated stick-figure & borehole diagram story, Kokoro narration, sourced facts |
| `design/presets_sheet.png` | Contact sheet of all 8 built-in stick-figure & cutaway diagram scene presets |
| `topics/premises.csv` | 20 true-event & survival experiment premises for batch story generation |

## Quick Start

Requires Python 3.10+ and `ffmpeg` on `PATH`:

```bash
pip install -r requirements.txt
cd engine
python -m stickstory validate ../stories/midnight-cave-1972.json
python -m stickstory presets
python -m stickstory stills   ../stories/midnight-cave-1972.json --out ../out/stills
python -m stickstory render   ../stories/midnight-cave-1972.json --out ../out
```

### Narration (Optional)
Without neural TTS installed, `stickstory` falls back to OS speech synthesis (`sapi` on Windows) or clean reading-speed timing (`voice.engine = "none"`). For local neural narration with **Kokoro-82M** (Apache-2.0):

```bash
pip install kokoro-onnx
export STICKSTORY_VOICES=/path/to/kokoro-models   # folder containing kokoro-v1.0.onnx + voices-v1.0.bin
```

### Custom / Illustrated Panel Images
Every panel renders procedurally from `panel.scene` by default. To supply hand-drawn or locally generated `16:9` panels, set `"image": "assets/<story>/<panel_id>.png"` on any panel; `stickstory` automatically cleans off-white paper tint toward `#FFFFFF` and applies eased 2360x1328 oversampled camera motion.

## Folder Layout

```
stick-stories/
  README.md                     quick start & overview
  PLAYBOOK.md                   step-by-step agent workflow (premise -> sourced beats -> panels -> render -> check)
  ATTRIBUTION.md                font, voice, and source attributions
  schema/stickstory.schema.json JSON Schema (2020-12) for one 16:9 stick-figure story
  engine/stickstory/            Python renderer (spec, draw, tts, render, cli)
  design/                       DESIGN.md + palettes.svg + 8-preset contact sheet
  stories/                      midnight-cave-1972.json, kola-superdeep-1989.json (sourced true stories)
  topics/premises.csv           20 true-story premises for mass production
  tools/                        new_story.py, make_design.py
  examples/                     rendered 16:9 example MP4s, covers, and contact sheets
```

## Status (v0.2)

v0.2 upgrades character articulation, framing, and edit pacing:
- 30 fps articulated stick-figure animation (explorer vest, speech-synced mouths, periodic blinks, walking/rope/writing/telemetry kinematics)
- automatic speech-dip sub-shot cutting (`ASL ~2.8-3.2 s`) alternating full-environment masters with preset-specific close-up & telemetry inserts
- screen-space integer-pixel dateline stamps inside safe margins (zero camera-crop clipping or sub-pixel text shimmer)

## Licence

Code and docs: [MIT](../LICENSE). Optional voices and fonts: see [ATTRIBUTION.md](ATTRIBUTION.md).
