"""Command-line interface for cutaway-3d."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .post import assemble_video
from .spec import BUILTIN_CASTS, BUILTIN_KITS, load_spec
from .tts import build_narration


def _find_blender() -> str:
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    which = shutil.which("blender")
    if which:
        return which
    if os.name == "nt":
        pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
        if pf.exists():
            cands = sorted(pf.glob("Blender */blender.exe"), reverse=True)
            if cands:
                return str(cands[0])
    raise FileNotFoundError("Blender executable not found; install Blender 4.2+/5.x or set BLENDER_BIN.")


def _engine_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _resolve_scene_script(spec: dict) -> Path:
    er = _engine_root()
    if spec.get("scene"):
        spec_dir = Path(spec.get("_spec_path", ".")).parent
        p = (spec_dir / spec["scene"]).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Custom scene script not found: {p}")
        return p
    return er / "blender" / "scenes" / f"{spec['kit']}.py"


def cmd_validate(args: argparse.Namespace) -> int:
    for sp in args.specs:
        d = load_spec(sp)
        print(f"OK  {d['id']}  ({d['kit']} / {d['cast']}, {len(d['beats'])} beats)")
    return 0


def cmd_kits(_args: argparse.Namespace) -> int:
    print("Built-in cutaway shelter kits:", ", ".join(BUILTIN_KITS))
    print("Built-in rigged casts:        ", ", ".join(BUILTIN_CASTS))
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cutaway3d_tts_") as td:
        vw, wj = build_narration(spec, Path(td))
        shutil.copy2(vw, out_dir / f"{spec['id']}.wav")
        shutil.copy2(wj, out_dir / f"{spec['id']}_words.json")
    print(f"Synthesized {spec['id']} narration + word timestamps to {out_dir}")
    return 0


def cmd_stills(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    blender = _find_blender()
    er = _engine_root()
    out_dir = Path(args.out or (er.parent / "out" / f"{spec['id']}_stills")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cutaway3d_vo_") as td:
        _, words_json = build_narration(spec, Path(td))
        scene_py = _resolve_scene_script(spec)
        entry_py = er / "blender" / "film_render.py"
        env = dict(os.environ, CUTAWAY_ASSETS=str(er / "assets"))
        subprocess.run(
            [blender, "-b", "--factory-startup", "-P", str(entry_py), "--", str(scene_py), str(words_json), str(out_dir), f"times:{args.times}"],
            env=env,
            check=True,
        )
    print(f"Wrote beat stills to {out_dir}")
    return 0


def render_one(spec_file: str | Path, out_root: Path) -> Path:
    spec = load_spec(spec_file)
    blender = _find_blender()
    er = _engine_root()
    assets_dir = er / "assets"
    scene_py = _resolve_scene_script(spec)
    entry_py = er / "blender" / "film_render.py"

    with tempfile.TemporaryDirectory(prefix=f"cutaway3d_{spec['id']}_") as td:
        work = Path(td)
        voice_wav, words_json = build_narration(spec, work / "vo")
        frames_dir = work / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        env = dict(
            os.environ,
            CUTAWAY_ASSETS=str(assets_dir),
            CUTAWAY_RES=f"{spec.get('resolution', [1080, 1920])[0]}x{spec.get('resolution', [1080, 1920])[1]}",
            CUTAWAY_SAMPLES=str(spec.get("samples", 16)),
        )
        mode = f"preview:{args.preview}" if False else "all"
        subprocess.run(
            [blender, "-b", "--factory-startup", "-P", str(entry_py), "--", str(scene_py), str(words_json), str(frames_dir), mode],
            env=env,
            check=True,
        )
        out_mp4 = out_root / f"{spec['id']}.mp4"
        assemble_video(spec, frames_dir, voice_wav, words_json, out_mp4, assets_dir)
        print(f"Rendered {out_mp4}")
        return out_mp4


def cmd_render(args: argparse.Namespace) -> int:
    out_root = Path(args.out).resolve()
    render_one(args.spec, out_root)
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    in_dir = Path(args.folder).resolve()
    out_root = Path(args.out).resolve()
    specs = sorted(in_dir.glob("*.json"))
    if not specs:
        raise FileNotFoundError(f"No *.json specs found in {in_dir}")
    for sp in specs:
        render_one(sp, out_root)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cutaway3d", description="Procedural Blender 3D cutaway hideout short engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate one or more cutaway spec JSON files")
    p_val.add_argument("specs", nargs="+")
    p_val.set_defaults(func=cmd_validate)

    p_kits = sub.add_parser("kits", help="List built-in shelter kits and casts")
    p_kits.set_defaults(func=cmd_kits)

    p_tts = sub.add_parser("tts", help="Pre-synthesize voice WAV and aligned word timestamps for distributed rendering")
    p_tts.add_argument("spec")
    p_tts.add_argument("--out", required=True)
    p_tts.set_defaults(func=cmd_tts)

    p_st = sub.add_parser("stills", help="Render 50%%-scale beat stills at comma-separated seconds")
    p_st.add_argument("spec")
    p_st.add_argument("--times", default="1.0,6.0,12.0,22.0,30.0")
    p_st.add_argument("--out", default=None)
    p_st.set_defaults(func=cmd_stills)

    p_rn = sub.add_parser("render", help="Render a full 9:16 MP4, cover, and contact sheet from one spec")
    p_rn.add_argument("spec")
    p_rn.add_argument("--out", default="../out")
    p_rn.set_defaults(func=cmd_render)

    p_bt = sub.add_parser("batch", help="Render every *.json spec in a folder")
    p_bt.add_argument("folder")
    p_bt.add_argument("--out", default="../out")
    p_bt.set_defaults(func=cmd_batch)

    ns = ap.parse_args(argv)
    return ns.func(ns)
