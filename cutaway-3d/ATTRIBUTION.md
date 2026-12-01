# Attribution and Licences

Code and documentation in `cutaway-3d/` are released under the [MIT License](../LICENSE). Bundled 3D environment assets, lighting, fonts, and optional external tools keep their own open licences:

## 3D Environment & Lighting Assets (All CC0 1.0 Public Domain)
- **Sky HDRI (`engine/assets/sky.hdr`)**: *Kloofendal 48d Partly Cloudy* by Greg Zaal via [Poly Haven](https://polyhaven.com), dedicated to the public domain under **CC0 1.0**.
- **Low-Poly Trees, Canopy, Bush & Wooden Fence (`engine/assets/{bush,canopy,fence,maple,pine}.glb`)**: Low-poly foliage and yard props by **Polyfork**, dedicated to the public domain under **CC0 1.0**.
- **Cutaway Shelters, Soil Cross-Section & Segmented Cast (`engine/blender/cutaway_kit.py`, `structures.py`)**: 100% procedural Blender Python (`bmesh` + shader node graphs).

## Fonts
- **Montserrat ExtraBold** (`engine/assets/Montserrat-ExtraBold.ttf`): Copyright Julieta Ulanovsky, Sol Matas, Juan Pablo del Peral, Jacques Le Bailly, redistributed under the **SIL Open Font License 1.1** ([`engine/assets/licenses/OFL-Montserrat.txt`](engine/assets/licenses/OFL-Montserrat.txt)).

## Voice (Optional)
- **Kokoro-82M** (`voice.engine = "kokoro"`): weights by hexgrad under **Apache-2.0**, run via `kokoro-onnx` (MIT). Installed separately (`pip install kokoro-onnx`); model files are loaded from `CUTAWAY_VOICES` or `CHOICEREEL_VOICES`. The shipped example video (`examples/false-floor-shed.mp4`) is voiced with Kokoro-82M (`am_fenrir`).
- **Piper** (`voice.engine = "piper"`): MIT engine; check the dataset licence on each voice's model card.
- **Windows SAPI / Custom CLI / Pre-recorded Files** (`"sapi"`, `"command"`, or `"files"`): you are responsible for the rights to any voice or recording you supply.

## Sound & Music
- Background music is **off by default** (`"music": null`). If you enable the `music` hook, use only CC0 or properly licensed tracks and set `music.credit`.
- The shipped example video (`examples/false-floor-shed.mp4`) uses clean voice narration with `"sfx": false` (or optional CC0 foley via `"sfx": {"dir": ...}`). No proprietary sound packs are bundled.

## External Runtime Tools (Installed Separately)
- **Blender** (GPL-2.0-or-later, invoked as an external CLI process via `blender -b`), **FFmpeg** (LGPL/GPL), **faster-whisper** (MIT), and **jsonschema** (MIT).

Made with [rrender.ai](https://rrender.ai).
