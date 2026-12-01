"""16:9 oversampled camera animator, audio mixer, and cover/contact exporter for stick-stories."""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from .draw import draw_panel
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


def load_or_draw_plates(spec: dict, pw: int = 2360, ph: int = 1328) -> dict[str, Image.Image]:
    spec_dir = Path(spec.get("_spec_path", ".")).parent
    plates: dict[str, Image.Image] = {}
    for p in spec["panels"]:
        if p.get("image"):
            img_path = (spec_dir / p["image"]).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Panel image not found: {img_path}")
            im = _whiten_cream(Image.open(img_path)).resize((pw, ph), Image.LANCZOS)
        else:
            im = draw_panel(p, pw=pw, ph=ph)
        plates[p["id"]] = im
    return plates


def export_stills(spec: dict, out_dir: Path) -> None:
    w, h = spec.get("resolution", [1920, 1080])
    out_dir.mkdir(parents=True, exist_ok=True)
    plates = load_or_draw_plates(spec, pw=w, ph=h)
    for pid, im in plates.items():
        im.save(out_dir / f"{pid}.png")


def render_story(spec: dict, out_root: Path) -> Path:
    w, h = spec.get("resolution", [1920, 1080])
    fps = int(spec.get("fps", 30))
    pw, ph = int(round(w * 1.23)), int(round(h * 1.23))
    plates = load_or_draw_plates(spec, pw=pw, ph=ph)

    out_root.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_root / f"{spec['id']}.mp4"
    cover_jpg = out_root / f"{spec['id']}_cover.jpg"
    contact_jpg = out_root / f"{spec['id']}_contact.jpg"

    with tempfile.TemporaryDirectory(prefix=f"stickstory_{spec['id']}_") as td:
        work = Path(td)
        vo_wav, shots, total_dur = prepare_narration(spec, work)
        n_frames = max(1, int(round(total_dur * fps)))

        # Normalise voice audio if speech is present
        mix_wav = work / "mix.wav"
        with wave.open(str(vo_wav)) as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768.0
        if float(np.abs(pcm).max()) > 1e-3:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vo_wav), "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), str(mix_wav)], check=True)
        else:
            mix_wav = vo_wav

        vid_raw = work / "video_silent.mp4"
        enc = subprocess.Popen(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "4000k", "-bufsize", "8000k",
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
            plate = plates[sh["id"]]
            u = (t - sh["start"]) / max(0.25, sh["end"] - sh["start"])
            p = 0.25 * u + 0.75 * _ease_io(u)
            cam = sh["camera"]
            if cam == "zoom_in":
                z = 1.02 + 0.16 * p
                cw, ch = pw / z, ph / z
                x0 = (pw - cw) * (0.5 + 0.10 * (p - 0.5))
                y0 = (ph - ch) * 0.5
            elif cam == "zoom_out":
                z = 1.18 - 0.16 * p
                cw, ch = pw / z, ph / z
                x0 = (pw - cw) * (0.5 - 0.10 * (p - 0.5))
                y0 = (ph - ch) * 0.5
            elif cam == "pan_down":
                cw, ch = w * 1.04, h * 1.04
                x0, y0 = (pw - cw) * 0.5, (ph - ch) * p
            elif cam == "pan_up":
                cw, ch = w * 1.04, h * 1.04
                x0, y0 = (pw - cw) * 0.5, (ph - ch) * (1.0 - p)
            elif cam == "pan_left":
                cw, ch = w * 1.05, h * 1.05
                x0, y0 = (pw - cw) * (1.0 - p), (ph - ch) * 0.5
            else:
                cw, ch = w * 1.05, h * 1.05
                x0, y0 = (pw - cw) * p, (ph - ch) * 0.5

            frame = plate.transform((w, h), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), resample=Image.BILINEAR)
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

    # Save cover from cutaway_cave panel if present, else panel 0
    cov_id = next((p["id"] for p in spec["panels"] if p["scene"]["preset"] == "cutaway_cave"), spec["panels"][0]["id"])
    plates[cov_id].resize((w, h), Image.LANCZOS).save(cover_jpg, quality=93)

    # Save 4x3 contact sheet
    cols, rows = 4, 3
    tw, th = 400, 225
    cs = Image.new("RGB", (cols * tw, rows * th), (24, 24, 28))
    dr = ImageDraw.Draw(cs)
    n_c = cols * rows
    with tempfile.TemporaryDirectory(prefix="ss_cs_") as ctd:
        for i in range(n_c):
            ts_s = max(0.1, min(total_dur - 0.2, total_dur * (i + 0.5) / n_c))
            jp = Path(ctd) / f"c_{i:02d}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts_s:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(jp)], check=True)
            if jp.exists():
                cs.paste(Image.open(jp).convert("RGB"), ((i % cols) * tw, (i // cols) * th))
                dr.rectangle([(i % cols) * tw + 6, (i // cols) * th + 6, (i % cols) * tw + 74, (i // cols) * th + 28], fill=(0, 0, 0))
                dr.text(((i % cols) * tw + 12, (i // cols) * th + 10), f"{ts_s:4.1f}s", fill=(255, 255, 255))
    cs.save(contact_jpg, quality=90)
    return out_mp4
