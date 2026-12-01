# Cutaway 3D: Agent Playbook

Follow these steps in order to turn **one shelter premise** into **one finished 9:16 3D cutaway short**.

```
1 topic -> 2 eight-beat turn chain -> 3 word-locked parts -> 4 spec JSON -> 5 validate -> 6 beat stills -> 7 render -> 8 check
```

## 1. Pick or Generate a Topic (`topics/topics.py`)
Every video answers one second-person survival puzzle: *"How a ___ becomes a secret hideout."*
Generate fresh, physically consistent outlines from `topics/grammar.json`:

```bash
python topics/topics.py generate --n 10 --seed 42
```

## 2. Write the 8-Beat Turn Chain (~115–135 words, ~32–36 s)
Every script has **exactly 8 sentences** in this order (~3.8 words/s):
1. `HOOK`: Second-person entry + immediate threat (*"If you hide inside a garden shed to escape enemy soldiers, you have a hiding spot."*).
2. `BREAK`: The threat defeats the naive hiding spot (*"But a soldier kicks the door open and spots your boots behind the mower."*).
3. `FIX`: You modify the structure with concrete physical parts (*"So you dig a deep pit under the floorboards and slide a wooden trapdoor over it."*).
4. `PROOF`: The threat tests the shelter and fails while you stay inches away (*"Now his heavy boots stomp right over your head while you lie two feet below them."*).
5. `NAME`: Short declarative title played **over the PROOF shot with no camera cut** (*"This is a false floor shed."*).
6. `NEED`: Secondary survival problem (air, heat, food, light) + physical fix (*"But sealed in so tight, you run out of air fast, so you push a garden hose up through the floor and hide the tip inside a flower pot."*).
7. `ESCALATE`: The threat adapts + physical counter-measure (*"But soldiers bring a hungry dog that sniffs along the planks, so you scatter hot pepper flakes across the floor."*).
8. `CLIFF`: Unresolved final escalation that drives rewatches and comments (*"But angry soldiers back a heavy truck right up onto the shed."*).

## 3. Lock Every New Part to Its Spoken Word
In Blender (`engine/blender/scenes/*.py`), every added part uses `k.hide_until(part, T('<word>'))`:
- Say `"trapdoor"` -> the wooden trapdoor slides across the pit on that exact syllable.
- Say `"hose"` and `"pot"` -> the air hose pops up through the floorboards and the terracotta pot drops over it on those exact words.
- Say Numbers as words in narration (`"two feet"`, `"ten feet"`).

## 4. Validate and Inspect Beat Stills Before Full Render
Always render fast 50%-scale beat stills first to verify zero floating parts and clean framing inside low spaces (`sit` / `kneel` / `lie` poses inside pits and crates):

```bash
cd engine
python -m cutaway3d validate ../stories/false-floor-shed.json
python -m cutaway3d stills   ../stories/false-floor-shed.json --times 1.0,5.0,9.5,14.0,21.0,27.0,32.0
```

## 5. Full Render & Post
```bash
cd engine
python -m cutaway3d render ../stories/false-floor-shed.json --out ../out
```

## 6. Quality Check
1. Open `<id>_contact.jpg` and check every beat: soil cross-section visible at `y = 0`, characters grounded on floor/pit (`no heads clipping roofs`), 2-word Montserrat ExtraBold captions centred cleanly at 50% height with rotating active-word highlight (`yellow`, `cyan`, `green`, `coral`).
2. Listen end to end: brisk ~215–225 WPM delivery, pauses under `0.4 s`, **no background music bed**, and if recorded CC0 `sfx` are enabled, verify cues land only on real physical actions.

## 7. Mass Production
```bash
python tools/new_cutaway.py --n 12 --out stories/batch
cd engine && python -m cutaway3d batch ../stories/batch --out ../out
```
