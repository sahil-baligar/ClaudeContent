# Stick Stories: Design System

Every panel in `stick-stories/` is drawn on a crisp `#FFFFFF` canvas with bold black ink linework (`#141418`), expressive round-head stick characters, architectural/geological cross-sections, and restrained pastel accents. Run `python tools/make_design.py` to export the visual sheets in this folder:

| File | Contents |
|---|---|
| `palettes.svg` | Canvas (`#FFFFFF`), ink (`#141418`), limestone rock (`#6B7280`), tent amber (`#F59E0B`), lamp glow (`#FDE68A`), water/sky (`#3B82F6`), alert coral (`#EF4444`) |
| `presets_sheet.png` | 8-panel contact sheet of all built-in scene presets (`surface_entry`, `shaft_descent`, `tent_camp`, `desk_log`, `cutaway_cave`, `clock_drift`, `isolation_sleep`, `rescue_beam`) |

## Core Visual & Pacing Rules

1. **Always 16:9 horizontal (`1920x1080`, `30 fps`).**
2. **True `#FFFFFF` ground.** Interior, desk, and cutaway panels sit on pure `#FFFFFF` — never cream or beige. When loading external illustrations (`panel.image`), near-white warm paper tints are automatically normalised to `#FFFFFF`.
3. **Oversampled eased camera motion (`2360x1328 -> 1920x1080`).** Every panel renders at `1.23x` resolution and moves continuously along a smooth sine-blended curve (`zoom_in`, `zoom_out`, `pan_left`, `pan_right`, `pan_up`, `pan_down`) so no frame ever stalls.
4. **Zero scene numbers on screen.** Panels use only diegetic diagram labels (e.g. `440 FT DEPTH`, `SURFACE: DAY 179`, `CAVE LOG: DAY 140`) — never slide counters or numbered badges.
5. **Tight voice-led pacing.** Inter-panel pauses stay `<= 0.30 s`; background music is off by default (`"music": null`).
