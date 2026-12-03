# Cutaway 3D

Procedural **Blender 5.x** 9:16 **3D Cutaway Hideout** explainer engine: cross-sectioned soil yards (`y = 0` cut plane), procedural plank/shingle/bark/hay shelters (`shed`, `haystack`, `treehouse`), empty-rigged toy-3D humans and quadrupeds (30+ poses, zero weight-painting breakage), word-locked part arrivals (`hide_until(part, T('word'))`), colour-cycled 2-word karaoke captions, and diegetic foley cues with **no background music by default**. One JSON spec in, a finished `1080x1920` MP4 out.

Part of the [ClaudeContent](../README.md) open content factory. Use it locally here, or for free at [rrender.ai](https://rrender.ai).

| Example / Asset | Description |
|---|---|
| [`examples/false-floor-shed.mp4`](examples/false-floor-shed.mp4) | *How a garden shed becomes a secret hideout* — 8-beat turn chain, underground pit + sliding trapdoor + flower-pot air hose + pepper flakes, Kokoro narration |
| [`examples/haystack-bunker.mp4`](examples/haystack-bunker.mp4) | *How a giant haystack becomes a secret hideout* — 8-beat turn chain, half-dome straw cutaway + oak crate + copper air pipe + 4 steel stakes, Kokoro narration |
| `design/kits_overview.png` | Design sheet of the 3 cutaway shelter kits, turn-chain structure, and 4-colour karaoke caption palette |
| `topics/grammar.json` | Combinatorial turn-chain grammar (`HOOK -> BREAK -> FIX -> PROOF -> NAME -> NEED -> ESCALATE -> CLIFF`) generating 300+ physically consistent shelter episodes |

## Quick Start

Requires Python 3.10+, **Blender 4.2+ / 5.x** (`blender` on `PATH` or `BLENDER_BIN`), and `ffmpeg` on `PATH`:

```bash
pip install -r requirements.txt
cd engine
python -m cutaway3d validate ../stories/false-floor-shed.json ../stories/haystack-bunker.json ../stories/drawbridge-treehouse.json
python -m cutaway3d kits
python -m cutaway3d stills   ../stories/false-floor-shed.json --times 1.0,8.5,16.0,25.0
python -m cutaway3d render   ../stories/false-floor-shed.json --out ../out
```

### Narration (Optional)
Without a neural TTS model installed, `cutaway3d` can use OS speech synthesis (`voice.engine = "sapi"` on Windows) or deterministic word timing (`voice.engine = "none"`, ~3.8 words/s) so you can block and preview 3D scenes immediately. For local neural narration with **Kokoro-82M** (Apache-2.0):

```bash
pip install kokoro-onnx faster-whisper
export CUTAWAY_VOICES=/path/to/kokoro-models   # folder containing kokoro-v1.0.onnx + voices-v1.0.bin
```

Supported `voice.engine` modes: `kokoro`, `piper`, `sapi`, `command` (`{text}` and `{out}` placeholders), `files` (`audio_path` + optional `words_path`), or `none`.

### Sound Effects & Music Policy
- **No background music by default (`"music": null`)**: 3D cutaway explainers read cleanest with crisp narration and action-locked foley only.
- **Action-locked SFX hooks**: Every `hide_until(...)` part arrival logs its exact timestamp (`pop`, `thud`, `tap`, `rope`, `whoosh`) to `sfx.json`. Pass `"sfx": {"dir": "/path/to/cc0-sfx"}` to mix recorded CC0 foley samples on those exact frames, or keep `"sfx": false` for clean voice-only output.

## Folder Layout

```
cutaway-3d/
  README.md                    quick start & overview
  PLAYBOOK.md                  step-by-step agent workflow (topic -> turn chain -> spec -> stills -> render -> check)
  ATTRIBUTION.md               3D assets (CC0), HDRI (CC0), font (SIL OFL 1.1), and voice licences
  schema/cutaway.schema.json   JSON Schema (2020-12) for one 9:16 cutaway short
  engine/cutaway3d/            Python spec validator, TTS + Whisper word aligner, caption/audio post, CLI
  engine/blender/              Headless Blender 5.x Eevee kit (cutaway_kit.py, structures.py, film_render.py, scenes/)
  engine/assets/               CC0 sky HDRI, CC0 low-poly trees/fence GLBs, Montserrat-ExtraBold (SIL OFL 1.1)
  design/                      DESIGN.md + palette swatches, turn-chain chart, shelter cutaway sheet
  stories/                     3 ready-to-render specs (false-floor-shed, haystack-bunker, drawbridge-treehouse)
  topics/                      grammar.json + topics.py + samples.md (300+ combinatorial scripts)
  tools/                       new_cutaway.py (grammar -> spec JSON), make_design.py
  examples/                    rendered 9:16 example MP4, cover, and contact sheet
```

## Status (v0.2)

v0.2 upgrades camera pacing, rig animation, and cutaway clearance across all three built-in shelter kits:
- immediate frame-1 action hooks and 13–14 multi-angle cuts per short (`ASL ~2.5 s`) with continuous linear intra-shot camera glides
- smooth Bezier pose interpolation across Blender 4.x/5.x slotted actions (`cut=True` hold keys at shot boundaries prevent pre-cut sliding)
- floor-seated pelvis solving and `ceiling` clamping inside pits and crates so heads and hands stay cleanly below floorboards and roofs

## Licence

Code and docs: [MIT](../LICENSE). 3D assets, HDRI, fonts, and optional voices: see [ATTRIBUTION.md](ATTRIBUTION.md).
