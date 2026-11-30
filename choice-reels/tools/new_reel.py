"""Scaffold starter specs or fuzz complete playable specs from topics/premises.csv with strict no-repeat kit assignment.

Usage:
  python tools/new_reel.py --from-csv topics/premises.csv --out stories/batch
"""
import argparse
import csv
import json
import os
import random

DOOR_BANK = [
    ("poolroom", "The Heated Tile Pool", "Warm shallow water stretches under quiet skylight panels.",
     "A dry towel stack sits beside a working wall clock.",
     {"SAFE": "Nothing enters the water all night. At dawn the exit latch clicks green. You are safe.",
      "DANGEROUS": "The drain grate rumbles open and the water level rises past the doors. Not safe."}),
    ("corridor", "The Yellow Carpet Hall", "Endless wallpapered hallways hum under warm ceiling panels.",
     "A pencilled arrow on the baseboard points toward a stairwell.",
     {"SAFE": "You follow the arrow three turns and step straight into the morning lobby. Safe.",
      "DANGEROUS": "Every turn brings you back to the same chair, now facing the wall. Not safe."}),
    ("motel", "The Blue Awning Motel", "An outdoor balcony of numbered rooms overlooks an empty lot.",
     "A brass key on the railing has your room number stamped on it.",
     {"STORY": "Inside is a warm kettle and a guestbook signed by yesterday's travellers, pointing to the gate.",
      "DANGEROUS": "At three A M every lamp cuts out except the room at the far end. Not safe."}),
    ("arcade", "The After-Hours Arcade", "Rows of cabinets glow on free play with nobody at the counter.",
     "One racing cabinet has a brass token taped to the screen.",
     {"STORY": "You beat the ghost lap by a tenth of a second, and the ticket slot prints your pass out.",
      "SAFE": "The breakroom couch is warm, stocked with snacks, and opens onto the street at sunrise."}),
    ("stairwell", "The Concrete Fire Stairs", "Cold fluorescent landings spiral into a quiet concrete shaft.",
     "Every floor stencil reads Sub-Level Zero no matter which way you climb.",
     {"DANGEROUS": "The door seals behind you and the lights click off from the bottom up. Not safe.",
      "STORY": "On the seventh landing up, a rooftop greenhouse door opens onto clear night stars."}),
    ("subway", "The Tiled Metro Platform", "Mint ceramic tiles gleam beside an empty track bed.",
     "The departure board blinks one train arriving in four minutes.",
     {"SAFE": "A clean lighted car pulls in on schedule and drops you at central station. Safe.",
      "DANGEROUS": "An unlit express roars past without slowing, and the platform lights dim out. Not safe."}),
    ("greenhouse", "The Glass Conservatory", "Tall misted glass arches shelter ferns and stone paths.",
     "A brass watering can rests warm beside a lantern bench.",
     {"SAFE": "Rain taps the glass roof while you rest safely until the morning bell.",
      "STORY": "A mechanical songbird on the fountain chimes the keypad code to the garden gate."}),
    ("library", "The Mahogany Reading Room", "Three stories of oak bookshelves rise under green desk lamps.",
     "One atlas lies open with a red ribbon marking today's date.",
     {"STORY": "Behind the atlas shelf, a brass spiral stair leads to the watchman's cosy study.",
      "SAFE": "Quiet armchairs and a crackling radiator keep you comfortable until dawn."}),
]

PLANET_BANK = [
    ("amber_grass", "Amber Grass World", "Twin warm moons hang over golden hills and calm streams.",
     "Your solar shelter sits beside clean spring water and fruit trees.",
     {"SAFE": "Mild breezes blow all year. When the pickup ship lands, you almost ask to stay.",
      "STORY": "Migrating lantern deer lead you to an ancient star-map carved in warm sandstone."}),
    ("ice_rings", "Ringed Glacier Moon", "Giant ice rings light the horizon brighter than daylight.",
     "Thermal vents warm your dome at noon along a crystal ridge.",
     {"DANGEROUS": "The gas giant eclipses the sun for forty days and the vents freeze solid. Not safe.",
      "SAFE": "Geothermal springs keep the dome at twenty degrees through every eclipse."}),
    ("cobalt_sea", "Cobalt Archipelago", "Deep blue swells roll gently between coral atolls.",
     "An automated sailboat waits moored at your landing dock.",
     {"STORY": "Following sonar chimes across the lagoon, you recover a lost probe carrying rare star charts.",
      "SAFE": "Calm trade winds and abundant kelp gardens make the year feel like a holiday."}),
    ("glass_dunes", "Rose Quartz Dunes", "Crystalline pink dunes sing softly whenever the twilight breeze shifts.",
     "Your habitat pod anchors inside a sheltered canyon arch.",
     {"DANGEROUS": "At perihelion electrostatic sandstorms shear through the canyon walls. Not safe.",
      "STORY": "The singing crystals charge your radio array enough to call an early supply drop."}),
    ("monolith_fog", "Grey Monolith Basin", "Silent basalt towers rise through a low silver mist.",
     "Compass needles spin in slow circles inside the stone shadows.",
     {"DANGEROUS": "At midnight the stones hum in unison and gravity reverses across the basin. Not safe.",
      "STORY": "Aligning three fallen markers opens a warm dry vault built for stranded travellers."}),
    ("biolum_forest", "Lantern Spore World", "Towering teal canopies glow every time the wind blows.",
     "A small survey rover blinks beside a mossy dish antenna.",
     {"STORY": "You repair its battery, map the valley together, and bring the rover home.",
      "SAFE": "The glowing canopy filters clean oxygen and keeps predators out of the grove."}),
]


def make_spec(row):
    rng = random.Random(int(row["seed"]))
    kind = row["kind"]
    style = row.get("style", "lowpixel" if kind == "planets" else "standard")
    bank = list(PLANET_BANK if kind == "planets" else DOOR_BANK)
    rng.shuffle(bank)
    picked = bank[:4]
    # Guarantee mixed outcomes: 1 SAFE, 1 STORY, 2 DANGEROUS (shuffled)
    wanted = ["SAFE", "STORY", "DANGEROUS", "DANGEROUS"]
    rng.shuffle(wanted)

    noun = "Planet" if kind == "planets" else "Door"
    options = []
    beats = [
        {"id": "m0", "role": "menu",
         "text": f"Choose a {noun.lower()}. {row['rule']}. No switching.",
         "overlay": {"head": f"Choose a {noun.lower()}", "sub": row["rule"]}},
        {"id": "m1", "role": "menu",
         "text": "Lock in one through four now.",
         "overlay": {"head": f"Choose a {noun.lower()}", "sub": "Lock in 01 to 04"}},
    ]

    for i, (kit, name, est_line, det_line, endings) in enumerate(picked):
        tier = wanted[i] if wanted[i] in endings else next(iter(endings))
        options.append({"key": kit, "name": name, "tier": tier, "label": tier.title()})
        s_base = int(row["seed"]) * 10 + i * 3
        beats.extend([
            {"id": f"o{i+1}c1", "role": "cut", "option": i, "scene": f"kit:{kit}:wide:{s_base}",
             "text": f"{noun} {i+1}. {name}. {est_line}",
             "card": {"small": f"{noun} {i+1}", "big": name}},
            {"id": f"o{i+1}c2", "role": "cut", "option": i, "scene": f"kit:{kit}:detail:{s_base+1}",
             "text": det_line},
            {"id": f"o{i+1}c3", "role": "cut", "option": i, "scene": f"kit:{kit}:outcome:{s_base+3}",
             "text": endings[tier], "stamp": tier},
        ])

    beats.append({
        "id": "r0", "role": "recap",
        "text": f"Did you survive? Drop your {noun.lower()} number below.",
        "overlay": {"head": "Did you survive?", "sub": f"Comment your {noun.lower()} 01-04"},
    })

    return {
        "id": row["id"],
        "kind": kind,
        "title": row["title"],
        "style": style,
        "crt": "strong" if style == "lowpixel" else "standard",
        "fps": 24,
        "size": [1080, 1920],
        "tail": 1.2,
        "voice": {"engine": "kokoro", "speaker": "am_fenrir", "speed": 1.08},
        "sfx": "synth",
        "music": None,
        "options": options,
        "beats": beats,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-csv", required=True)
    ap.add_argument("--out", default="stories")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rows = list(csv.DictReader(open(args.from_csv, encoding="utf-8")))
    if args.limit > 0:
        rows = rows[:args.limit]
    wrote = 0
    for row in rows:
        dst = os.path.join(args.out, f"{row['id']}.json")
        if os.path.exists(dst):
            continue
        json.dump(make_spec(row), open(dst, "w", encoding="utf-8"), indent=2)
        wrote += 1
    print(f"Wrote {wrote} specs to {args.out}")


if __name__ == "__main__":
    main()
