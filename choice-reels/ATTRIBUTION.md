# Attribution and Licences

Code and documentation in `choice-reels/` are released under the [MIT License](../LICENSE). Third-party fonts and optional external tools keep their own licences:

## Fonts
- **Pixelify Sans** (`engine/fonts/PixelifySans-Bold.ttf`): Copyright The Pixelify Sans Project Authors, redistributed under the **SIL Open Font License 1.1** ([`engine/fonts/licenses/OFL-PixelifySans.txt`](engine/fonts/licenses/OFL-PixelifySans.txt)).

## Visuals
- All example scenes and built-in kits (`engine/choicereel/scenes.py`, `tools/blender_kits.py`) are 100% procedural code renders. Zero third-party photographs, video clips, or AI-generated images are bundled.

## Voice (Optional)
- **Kokoro-82M** (`voice.engine = "kokoro"`): weights by hexgrad under **Apache-2.0**, run via `kokoro-onnx` (MIT). Installed separately (`pip install kokoro-onnx`); model files are loaded from `CHOICEREEL_VOICES` or `engine/voices/`.
- **Piper** (`voice.engine = "piper"`): MIT engine; check the dataset licence on each voice's model card.
- **Custom CLI / Recordings** (`voice.engine = "command"` or `"files"`): you are responsible for the rights to any voice or recording you supply.

## Sound & Music
- Built-in CRT static, room hum, cut bursts, and outcome-tier stings (`"sfx": "synth"`) are synthesised mathematically in `engine/choicereel/audio.py`.
- No music files are bundled, and background music is **off by default** (`"music": null`). If you enable the `music` hook, use only CC0 or properly licensed tracks and set `music.credit`.

Made with [rrender.ai](https://rrender.ai).
