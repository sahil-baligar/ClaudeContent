"""CLI for stick-stories."""
from __future__ import annotations

import argparse
from pathlib import Path

from .render import export_stills, render_story
from .spec import BUILTIN_PRESETS, load_spec
from .tts import synthesize_panel_wavs


def cmd_validate(args: argparse.Namespace) -> int:
    for sp in args.specs:
        d = load_spec(sp)
        print(f"OK  {d['id']}  ({len(d['panels'])} panels)")
    return 0


def cmd_presets(_args: argparse.Namespace) -> int:
    print("Built-in stick-story scene presets:", ", ".join(BUILTIN_PRESETS))
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    dst = synthesize_panel_wavs(spec, Path(args.out).resolve())
    print(f"Synthesized {len(spec['panels'])} panel WAVs to {dst}")
    return 0


def cmd_stills(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    export_stills(spec, Path(args.out).resolve())
    print(f"Exported {len(spec['panels'])} panel stills to {Path(args.out).resolve()}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    out = render_story(spec, Path(args.out).resolve())
    print(f"Rendered {out}")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    folder = Path(args.folder).resolve()
    out_root = Path(args.out).resolve()
    for sp in sorted(folder.glob("*.json")):
        out = render_story(load_spec(sp), out_root)
        print(f"Rendered {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="stickstory", description="16:9 illustrated stick-figure story engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pv = sub.add_parser("validate")
    pv.add_argument("specs", nargs="+")
    pv.set_defaults(func=cmd_validate)

    pp = sub.add_parser("presets")
    pp.set_defaults(func=cmd_presets)

    pt = sub.add_parser("tts")
    pt.add_argument("spec")
    pt.add_argument("--out", default="../out/tts")
    pt.set_defaults(func=cmd_tts)

    ps = sub.add_parser("stills")
    ps.add_argument("spec")
    ps.add_argument("--out", default="../out/stills")
    ps.set_defaults(func=cmd_stills)

    pr = sub.add_parser("render")
    pr.add_argument("spec")
    pr.add_argument("--out", default="../out")
    pr.set_defaults(func=cmd_render)

    pb = sub.add_parser("batch")
    pb.add_argument("folder")
    pb.add_argument("--out", default="../out")
    pb.set_defaults(func=cmd_batch)

    ns = ap.parse_args(argv)
    return ns.func(ns)
