# Stick Stories: Agent Playbook

Follow these steps in order to turn **one true experiment or survival story** into **one finished 16:9 stick-figure explainer**.

```
1 premise -> 2 verify facts -> 3 panel breakdown (ASL ~3-4s) -> 4 spec JSON -> 5 validate -> 6 stills -> 7 render -> 8 check
```

## 1. Pick a Premise (`topics/premises.csv`)
Choose a concrete real-world experiment, expedition, or engineering puzzle with clear physical stakes and measurable numbers (dates, depths, days elapsed).

## 2. Verify Every Fact & Cite `sources`
Check every date, location, name, and measurement against primary or encyclopaedic sources and record them in the spec's `sources` array. Never invent statistics.

## 3. Break Narration into Crisp Visual Panels (1 Panel per Clause / Sentence)
- Target **12–24 panels** (~45–90 seconds total, `3.0–4.5 s` per panel).
- Keep inter-panel narration pauses `<= 0.30 s`.
- Alternate camera directions across adjacent panels (`zoom_in`, `pan_down`, `zoom_out`, `pan_right`, `pan_up`, `pan_left`) so the frame is always in smooth, purposeful motion.
- Use `cutaway_cave` / cross-section presets whenever explaining depth, distance, or hidden structure.

## 4. Validate, Inspect Stills, and Render
```bash
cd engine
python -m stickstory validate ../stories/midnight-cave-1972.json
python -m stickstory stills   ../stories/midnight-cave-1972.json --out ../out/stills
python -m stickstory render   ../stories/midnight-cave-1972.json --out ../out
```

## 5. Quality Check
1. Open `<id>_contact.jpg`: verify pure `#FFFFFF` white grounds on interior/diagram panels (never muddy cream/beige), crisp black ink strokes, zero scene numbers on screen, and clear visual progression across every panel.
2. Listen end to end: natural falling-tone narration, gaps `<= 0.35 s`, no background music by default.
