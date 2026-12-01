# Attribution and Licences

Code and documentation in `stick-stories/` are released under the [MIT License](../LICENSE). Optional external voices and story sources keep their own terms:

## Visuals & Typography
- All built-in panels (`engine/stickstory/draw.py`) are 100% procedural Python (`Pillow`) drawings rendered on `#FFFFFF` white grounds with pastel architectural/geological accents.
- Diagram labels use bundled **Montserrat ExtraBold** (`../cutaway-3d/engine/assets/Montserrat-ExtraBold.ttf` or local `engine/fonts/Montserrat-ExtraBold.ttf`), redistributed under the **SIL Open Font License 1.1** (`engine/fonts/licenses/OFL-Montserrat.txt`).

## Voice (Optional)
- **Kokoro-82M** (`voice.engine = "kokoro"`): weights by hexgrad under **Apache-2.0**, run via `kokoro-onnx` (MIT). The shipped example video (`examples/midnight-cave-1972.mp4`) is voiced with Kokoro-82M (`am_fenrir`).
- **Piper** (`voice.engine = "piper"`), **Windows SAPI** (`"sapi"`), or **Custom CLI / Files**: you are responsible for the rights to any voice or recording you supply.

## Sound & Music
- Background music is **off by default** (`"music": null`). If you enable `music` or `sfx`, supply only CC0 or properly licensed audio and set `music.credit`.

## Story Sources (`stories/midnight-cave-1972.json`)
- Michel Siffre, *"Beyond Time"* (*Hors du temps*), and NASA / French Speleological documentation of the 1972 **Midnight Cave** isolation experiment near Del Rio, Val Verde County, Texas (entered 14 February 1972, remained underground 205 days).

Made with [rrender.ai](https://rrender.ai).
