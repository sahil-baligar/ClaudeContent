"""CLI entry point:
  python -m choicereel validate stories/choose-door-bell.json
  python -m choicereel kits
  python -m choicereel stills   stories/choose-door-bell.json --times 0.8,8.0,22.0
  python -m choicereel render   stories/choose-door-bell.json --out out/
  python -m choicereel batch    stories/ --out out/
"""
import argparse
import glob
import json
import os
import numpy as np
from PIL import Image

from . import audio as AU
from . import render as RN
from . import scenes as SC
from . import spec as SP

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cmd_validate(a):
    for p in a.specs:
        s = SP.load(p)
        tiers = [o["tier"] for o in s["options"]]
        print(f"ok  {p}: kind={s['kind']} style={s.get('style', 'standard')} tiers={tiers} ({len(s['beats'])} beats)")


def cmd_kits(_a):
    print("Door / interior kits:", ", ".join(SC.DOOR_KITS))
    print("Planet / world kits: ", ", ".join(SC.PLANET_KITS))


def cmd_stills(a):
    s = SP.load(a.spec)
    out = os.path.join(a.out, s["id"])
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    vo = AU.prepare_vo(s, work)
    tl = SP.build_timeline(s, vo)
    if a.draft:
        tl["size"] = [tl["size"][0] // 2, tl["size"][1] // 2]
    r = RN.ReelRenderer(s, tl)
    times = [float(x) for x in a.times.split(",")] if a.times else list(np.linspace(0.6, tl["total"] - 0.6, 8))
    for t in times:
        fn = os.path.join(out, f"still_{t:06.2f}.png")
        Image.fromarray(r.frame(t)).save(fn)
        print(fn)
    print(f"duration {tl['total']:.1f} s ({len(tl['shots'])} shots)")


def render_one(spec_path, out_root, crf=20, draft=False):
    s = SP.load(spec_path)
    out = os.path.join(out_root, s["id"])
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    vo = AU.prepare_vo(s, work)
    tl = SP.build_timeline(s, vo)
    if draft:
        tl["size"] = [tl["size"][0] // 2, tl["size"][1] // 2]
    json.dump(tl, open(os.path.join(work, "timeline.json"), "w", encoding="utf-8"), indent=2)
    wav = AU.mix_audio(s, tl, os.path.join(work, "mix.wav"))
    dst = os.path.join(out, f"{s['id']}.mp4")
    RN.encode_video(s, tl, wav, dst, crf=crf)
    print(f"-> {dst} ({tl['total']:.1f} s, {len(tl['shots'])} shots)")
    return dst


def cmd_render(a):
    for p in a.specs:
        render_one(p, a.out, crf=a.crf, draft=a.draft)


def cmd_batch(a):
    specs = sorted(glob.glob(os.path.join(a.folder, "*.json")))
    done = []
    for p in specs:
        s = SP.load(p)
        dst = os.path.join(a.out, s["id"], f"{s['id']}.mp4")
        if os.path.exists(dst) and not a.force:
            print("have", dst)
            continue
        done.append(render_one(p, a.out, crf=a.crf, draft=a.draft))
    print(f"{len(done)} reels rendered")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="choicereel", description="9:16 liminal door & planet choice reels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    default_out = os.path.join(ENGINE, "..", "out")

    p = sub.add_parser("validate")
    p.add_argument("specs", nargs="+")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("kits")
    p.set_defaults(fn=cmd_kits)

    p = sub.add_parser("stills")
    p.add_argument("spec")
    p.add_argument("--times", default="")
    p.add_argument("--out", default=default_out)
    p.add_argument("--draft", action="store_true")
    p.set_defaults(fn=cmd_stills)

    p = sub.add_parser("render")
    p.add_argument("specs", nargs="+")
    p.add_argument("--out", default=default_out)
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--draft", action="store_true")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("batch")
    p.add_argument("folder")
    p.add_argument("--out", default=default_out)
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--draft", action="store_true")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_batch)

    args = ap.parse_args(argv)
    args.fn(args)
