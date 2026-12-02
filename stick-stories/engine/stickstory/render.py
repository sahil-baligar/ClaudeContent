"""16:9 multi-shot camera animator, voice envelope tracker, audio normaliser, and cover/contact exporter for stick-stories."""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from .draw import (
    PRESET_FOCAL,
    build_panel_backdrop,
    draw_hud_stamp,
    draw_panel,
    hex_rgb,
    render_animated_panel,
    render_close_insert,
)
from .tts import SR, prepare_narration


def _ease_io(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def _whiten_cream(im: Image.Image) -> Image.Image:
    arr = np.array(im.convert("RGB"), dtype=np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    cream = (r > 224) & (g > 212) & (b > 180) & ((r - b) > 10) & ((r - b) < 55) & (np.abs(r - g) < 26)
    if float(cream.mean()) > 0.22:
        arr[cream] = [255, 255, 255]
    return Image.fromarray(arr.astype(np.uint8))


def export_stills(spec: dict, out_dir: Path) -> None:
    w, h = spec.get("resolution", [1920, 1080])
    out_dir.mkdir(parents=True, exist_ok=True)
    spec_dir = Path(spec.get("_spec_path", ".")).parent
    for p in spec["panels"]:
        if p.get("image"):
            img_path = (spec_dir / p["image"]).resolve()
            im = _whiten_cream(Image.open(img_path)).resize((w, h), Image.LANCZOS)
        else:
            im = draw_panel(p, pw=2360, ph=1328).resize((w, h), Image.LANCZOS)
        im.save(out_dir / f"{p['id']}.png")


def _speech_envelope_fps(pcm: np.ndarray, fps: int, n_frames: int) -> np.ndarray:
    """Computes normalized per-frame speech energy [0..1] to drive stick-character mouth movement."""
    if len(pcm) == 0 or float(np.abs(pcm).max()) < 1e-4:
        return np.zeros(n_frames, dtype=np.float32)
    spf = max(1, SR // fps)
    out = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        i0 = fi * spf
        i1 = min(len(pcm), i0 + spf)
        if i1 > i0:
            out[fi] = float(np.sqrt(np.mean(pcm[i0:i1] ** 2)))
    p92 = float(np.percentile(out, 92)) if n_frames > 0 else 1.0
    if p92 > 1e-5:
        out = np.clip(out / p92, 0.0, 1.0)
    return out


def _crop_box(
    pw: int,
    ph: int,
    cam: str,
    view: str,
    p: float,
    focal_pair: tuple[tuple[float, float], tuple[float, float]],
) -> tuple[float, float, float, float]:
    """Computes an oversampled crop window (x0, y0, x1, y1) keeping full headroom and brisk continuous motion."""
    base_z = 1.04 if view == "wide" else 1.07
    span_z = 0.16
    fx, fy = (0.50, 0.50) if view == "wide" else focal_pair[0]

    if cam == "zoom_in":
        z = base_z + span_z * p
        dx = 0.08 * (p - 0.5)
        dy = 0.0
    elif cam == "zoom_out":
        z = (base_z + span_z) - span_z * p
        dx = -0.08 * (p - 0.5)
        dy = 0.0
    elif cam == "pan_down":
        z = base_z + 0.06
        dx = 0.03 * (p - 0.5)
        dy = 0.28 * (p - 0.5)
    elif cam == "pan_up":
        z = base_z + 0.06
        dx = -0.03 * (p - 0.5)
        dy = -0.28 * (p - 0.5)
    elif cam == "pan_left":
        z = base_z + 0.07
        dx = -0.34 * (p - 0.5)
        dy = 0.02 * (p - 0.5)
    else:  # pan_right
        z = base_z + 0.07
        dx = 0.34 * (p - 0.5)
        dy = -0.02 * (p - 0.5)

    cw, ch = pw / z, ph / z
    cx = pw * max(0.0, min(1.0, fx + dx * (1.0 / z)))
    cy = ph * max(0.0, min(1.0, fy + dy * (1.0 / z)))
    x0 = max(0.0, min(pw - cw, cx - cw * 0.5))
    y0 = max(0.0, min(ph - ch, cy - ch * 0.5))
    return (x0, y0, x0 + cw, y0 + ch)


def render_story(spec: dict, out_root: Path) -> Path:
    w, h = spec.get("resolution", [1920, 1080])
    fps = int(spec.get("fps", 30))
    pw, ph = int(round(w * 1.25)), int(round(h * 1.25))
    spec_dir = Path(spec.get("_spec_path", ".")).parent

    panel_by_id: dict[str, dict] = {p["id"]: p for p in spec["panels"]}
    backdrops: dict[str, Image.Image] = {}
    custom_plates: dict[str, Image.Image] = {}
    for p in spec["panels"]:
        if p.get("image"):
            img_path = (spec_dir / p["image"]).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Panel image not found: {img_path}")
            custom_plates[p["id"]] = _whiten_cream(Image.open(img_path)).resize((pw, ph), Image.LANCZOS)
        else:
            backdrops[p["id"]] = build_panel_backdrop(p, pw=pw, ph=ph)

    out_root.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_root / f"{spec['id']}.mp4"
    cover_jpg = out_root / f"{spec['id']}_cover.jpg"
    contact_jpg = out_root / f"{spec['id']}_contact.jpg"

    with tempfile.TemporaryDirectory(prefix=f"stickstory_{spec['id']}_") as td:
        work = Path(td)
        vo_wav, shots, total_dur, vo_pcm = prepare_narration(spec, work)
        n_frames = max(1, int(round(total_dur * fps)))
        talk_env = _speech_envelope_fps(vo_pcm, fps, n_frames)

        mix_wav = work / "mix.wav"
        if float(np.abs(vo_pcm).max()) > 1e-3:
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-i", str(vo_wav),
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
                    "-ar", str(SR),
                    str(mix_wav),
                ],
                check=True,
            )
        else:
            mix_wav = vo_wav

        vid_raw = work / "video_silent.mp4"
        enc = subprocess.Popen(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "4500k", "-bufsize", "9000k",
                "-pix_fmt", "yuv420p", str(vid_raw),
            ],
            stdin=subprocess.PIPE,
        )
        assert enc.stdin is not None
        si = 0
        for f_i in range(n_frames):
            t = f_i / fps
            while si + 1 < len(shots) and t >= shots[si + 1]["start"]:
                si += 1
            sh = shots[si]
            pid = sh["id"]
            p_spec = panel_by_id[pid]
            sc = p_spec["scene"]
            preset = sc["preset"]
            accent = hex_rgb(sc.get("accent", "#3B82F6"))

            u_shot = (t - sh["start"]) / max(0.20, sh["end"] - sh["start"])
            # Linear-dominant blend keeps motion alive across every frame including shot boundaries (0 idle frames)
            p_prog = 0.68 * max(0.0, min(1.0, u_shot)) + 0.32 * _ease_io(u_shot)
            u_panel = (t - sh["panel_start"]) / max(0.25, sh["panel_end"] - sh["panel_start"])

            if pid in custom_plates:
                plate = custom_plates[pid]
            elif sh["sub_idx"] % 2 == 1:
                plate = render_close_insert(
                    p_spec,
                    pw=pw,
                    ph=ph,
                    t_s=t - sh["panel_start"],
                    u_panel=max(0.0, min(1.0, u_panel)),
                    talk_amp=float(talk_env[f_i]),
                    view=sh["view"],
                )
            else:
                plate = render_animated_panel(
                    backdrops[pid],
                    p_spec,
                    t_s=t - sh["panel_start"],
                    u_panel=max(0.0, min(1.0, u_panel)),
                    talk_amp=float(talk_env[f_i]),
                )

            focal_pair = PRESET_FOCAL.get(preset, ((0.50, 0.50), (0.50, 0.50)))
            box = _crop_box(pw, ph, sh["camera"], sh["view"], p_prog, focal_pair)
            frame = plate.transform((w, h), Image.EXTENT, box, resample=Image.BILINEAR)

            # Screen-space dateline stamp on establishing sub-shot only (crisp integer pixels, zero crop clipping)
            if sh["sub_idx"] == 0:
                label = sc.get("label", "")
                day = sc.get("day")
                banner_txt = label
                if day is not None and f"DAY {day}" not in banner_txt.upper():
                    banner_txt = f"{banner_txt}  ·  DAY {day}" if banner_txt else f"DAY {day}"
                if banner_txt:
                    draw_hud_stamp(frame, banner_txt.upper(), accent)

            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError("FFmpeg stickstory video encode failed")

        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(vid_raw), "-i", str(mix_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-t", f"{total_dur:.3f}", "-movflags", "+faststart", str(out_mp4),
            ],
            check=True,
        )

    cov_panel = next((p for p in spec["panels"] if p["scene"]["preset"] == "cutaway_cave"), spec["panels"][0])
    if cov_panel.get("image"):
        cov_im = custom_plates[cov_panel["id"]].resize((w, h), Image.LANCZOS)
    else:
        cov_im = draw_panel(cov_panel, pw=pw, ph=ph).resize((w, h), Image.LANCZOS)
    cov_im.save(cover_jpg, quality=93)

    cols, rows = 4, 3
    tw, th = 400, 225
    cs = Image.new("RGB", (cols * tw, rows * th), (24, 24, 28))
    dr = ImageDraw.Draw(cs)
    n_c = cols * rows
    with tempfile.TemporaryDirectory(prefix="ss_cs_") as ctd:
        for i in range(n_c):
            ts_s = max(0.1, min(total_dur - 0.2, total_dur * (i + 0.5) / n_c))
            jp = Path(ctd) / f"c_{i:02d}.jpg"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{ts_s:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(jp)],
                check=True,
            )
            if jp.exists():
                cs.paste(Image.open(jp).convert("RGB"), ((i % cols) * tw, (i // cols) * th))
                dr.rectangle([(i % cols) * tw + 6, (i // cols) * th + th - 28, (i % cols) * tw + 74, (i // cols) * th + th - 6], fill=(0, 0, 0))
                dr.text(((i % cols) * tw + 12, (i // cols) * th + th - 24), f"{ts_s:4.1f}s", fill=(255, 255, 255))
    cs.save(contact_jpg, quality=90)
    return out_mp4
