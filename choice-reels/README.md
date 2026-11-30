# Choice Reels

Deterministic 9:16 **Choose a Door** and **Choose a Planet** video engine: animated 2x2 menu & recap boards, 14 built-in procedural liminal & retro-planet kits, ordered 4x4 Bayer low-pixel dithering, CRT scanlines/static post-processing, adaptive Pixelify captions, and outcome stamps (`SAFE`, `STORY`, `MEDIUM`, `DANGEROUS`). One JSON file in, a finished `1080x1920` MP4 out.

Part of the [ClaudeContent](../README.md) open content factory. Use it locally here, or for free at [rrender.ai](https://rrender.ai).

| Example | Description |
|---|---|
| [`examples/choose-door-bell.mp4`](examples/choose-door-bell.mp4) | *Choose a door: Stay until the morning bell* — 4 procedural liminal doors, CRT post, Kokoro narration, synth tape static |
| [`examples/choose-planet-year.mp4`](examples/choose-planet-year.mp4) | *Choose a planet: Live here for one year* — `lowpixel` Bayer-dithered retro planets + strong CRT |
| `design/kits_sheet.jpg` | Contact sheet of all 14 built-in procedural kits (`8` liminal interiors + `6` planets) |

## Quick Start

Requires Python 3.10+ and `ffmpeg` on `PATH`:

```bash
pip install -r requirements.txt
cd engine
python -m choicereel validate ../stories/choose-door-bell.json ../stories/choose-planet-year.json
python -m choicereel kits
python -m choicereel stills   ../stories/choose-door-bell.json --draft
python -m choicereel render   ../stories/choose-door-bell.json --out ../out
```

### Narration (Optional)
Without a TTS model installed, `choicereel` automatically times beats at natural reading speed (~2.65 words/s) with synthesised CRT static and tier stings. For local neural narration with **Kokoro-82M** (Apache-2.0):

```bash
pip install kokoro-onnx
export CHOICEREEL_VOICES=/path/to/kokoro-models   # folder containing kokoro-v1.0.onnx + voices-v1.0.bin
```

Supported `voice.engine` modes: `kokoro`, `piper`, `command` (`{text}` and `{out}` placeholders for any custom TTS/voice CLI), `files` (per-beat WAV/MP3), or `none`.

### Optional Blender Cycles Plates & Music Hook
- **Blender kits:** `blender -b -P tools/blender_kits.py -- jobs.json stills_dir` renders ray-traced Cycles plates you can reference by relative path in any beat's `scene`.
- **Music hook (off by default):** set `music` with CC0/licensed tracks per option (`options[i].music`) or per tier (`music.by_tier`). Adjacent options must switch tracks (enforced by `choicereel validate`).

## Folder Layout

```
choice-reels/
  README.md                quick start & overview
  PLAYBOOK.md              step-by-step agent workflow (premise -> options -> spec -> render -> check)
  ATTRIBUTION.md           font, voice, and code licences
  schema/reel.schema.json  JSON Schema (2020-12) for one reel
  engine/choicereel/       pure-Python renderer (spec, scenes, crt, draw, audio, render, cli)
  engine/fonts/            PixelifySans-Bold (SIL OFL 1.1) + licence text
  design/                  DESIGN.md + palettes, tier badges, menu boards, 14-kit sheet
  stories/                 ready-to-render door & low-pixel planet specs
  topics/premises.csv      20 premises for mass production
  tools/                   new_reel.py (fuzzer/scaffolder), make_design.py, blender_kits.py
  examples/                rendered 9:16 example MP4s, covers, and contact sheets
```

## Licence

Code and docs: [MIT](../LICENSE). Fonts and optional voices: see [ATTRIBUTION.md](ATTRIBUTION.md).
