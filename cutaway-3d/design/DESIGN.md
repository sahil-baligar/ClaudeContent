# Cutaway 3D: Design System

Every shelter, material, character rig, camera move, and karaoke caption card in `cutaway-3d/` is deterministic code. Run `python tools/make_design.py` to regenerate all visual design sheets in this folder:

| File | Contents |
|---|---|
| `palettes.svg` | Procedural material tokens (soil cross-section, grass, pine planks, oak crate, terracotta, copper, shingles) + 4 karaoke highlight colours |
| `turn_chain.png` | Visual diagram of the 8-beat turn chain (`HOOK -> BREAK -> FIX -> PROOF -> NAME -> NEED -> ESCALATE -> CLIFF`) |
| `kits_overview.png` | Overview of the 3 built-in cutaway shelter kits (`shed`, `haystack`, `treehouse`) and caption placement |

## Visual & Editorial Rules

1. **Always 9:16 vertical (`1080x1920`, `30 fps`).**
2. **Front-plane cutaway (`y = 0`).** The ground is sliced open along `y = 0` facing the camera so the bottom ~30% of wide shots reveals a rich brown soil cross-section, booleaned underground pits, and roots/stakes. Structures omit their front wall so every interior action reads clearly with the sound off.
3. **Contrasting procedural materials.** Every upgrade part uses a distinct Principled BSDF shader from what it attaches to: pale pine trapdoor over dark noisy soil, gleaming copper pipe through golden hay, red terracotta pot over green grass, metallic steel cables against bark.
4. **Word-locked arrivals (`hide_until`).** Parts never sit idle in the scene beforehand; each upgrade lands (`pop`, `drop`, or `slide`) on the exact spoken timestamp of the noun that names it.
5. **Hard cuts + subtle camera drift.** One hard cut per sentence, plus a mid-sentence cut on `"so you..."` for two-clause fixes. Note that the `NAME` sentence (*"This is a false floor shed."*) holds on the `PROOF` camera setup without an extra cut. Every shot drifts gently inward (`pos -> pos2`) — never erratic orbits or heavy camera shake.
6. **2-word mid-frame karaoke captions.** Uppercase `Montserrat ExtraBold` with a crisp black outline centred at `50%` frame height. Articles (`A`, `AN`, `THE`, `YOUR`) attach forward to the noun (`A GARDEN`, never `HIDE A`). Each card cycles its spoken-word highlight through `#FFD400` (yellow), `#3FE0FF` (cyan), `#5CFF5C` (green), and `#FF4D6D` (coral).
7. **Clean audio (no background music).** Fast, falling-tone narration (~215–225 WPM, pauses `<= 0.4 s`), no background music bed, and optional recorded CC0 foley tied strictly to real physical actions.
