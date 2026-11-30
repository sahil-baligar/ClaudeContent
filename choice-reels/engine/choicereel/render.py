"""Frame renderer + FFmpeg encoder + cover & contact sheet generator."""
import math
import os
import subprocess
import textwrap
from PIL import Image, ImageEnhance

from .crt import CRT
from .draw import MenuBoard, TIER_COLORS, stext
from .scenes import load_scene


class ReelRenderer:
    def __init__(self, spec, tl):
        self.s = spec
        self.tl = tl
        self.W, self.H = tl["size"]
        self.S = self.W / 720.0
        self.lp = tl["style"] == "lowpixel"
        self.crt = CRT(self.W, self.H, mode=tl["crt"], lowpixel=self.lp)
        self.shots = tl["shots"]

        # Load cut plates
        self.plates = {}
        for idx, sh in enumerate(self.shots):
            if sh["role"] == "cut":
                self.plates[idx] = load_scene(sh["scene"], spec["_dir"], size=(self.W, self.H), lowpixel=self.lp)

        # Menu uses the first cut of each option
        opt_imgs = []
        for opt_i in range(4):
            first_idx = next(idx for idx, sh in enumerate(self.shots) if sh.get("option") == opt_i)
            opt_imgs.append(self.plates[first_idx])
        self.menu = MenuBoard(spec, opt_imgs, size=(self.W, self.H), lowpixel=self.lp)

        # Build 3-word phrase captions per shot
        self.captions = []
        for idx, sh in enumerate(self.shots):
            if sh["role"] != "cut":
                continue
            skip = 2.0 if sh.get("card") else 0.0
            ws = [w for w in sh["words"] if sh["start"] <= w[1] < sh["end"] and w[1] >= sh["start"] + skip]
            for k in range(0, len(ws), 3):
                g = ws[k:k + 3]
                ce = min(sh["end"], ws[k + 3][1] if k + 3 < len(ws) else g[-1][2] + 0.25)
                txt = " ".join(x[0] for x in g).lower().strip(",.!?")
                self.captions.append((g[0][1], ce, txt, idx))

    def _ken_burns(self, idx, sh, u, dur):
        im = self.plates[idx]
        p = min(1.0, max(0.0, u / max(0.15, dur)))
        direction = 1 if idx % 2 == 0 else -1
        if sh.get("sub"):
            si, _ = sh["sub"]
            z_a, z_b = [(1.04, 1.18), (1.18, 1.34), (1.12, 1.28)][si % 3]
            direction = 1 if (idx + si) % 2 == 0 else -1
        else:
            z_a, z_b = 1.0, (1.09 if self.lp else 1.16)
        z = z_a + (z_b - z_a) * p
        cw, ch = self.W / z, self.H / z
        dx = (self.W - cw) * (0.5 + 0.22 * direction * (p - 0.5))
        dy = (self.H - ch) * (0.5 - 0.14 * direction * (p - 0.5))
        if self.lp:
            step = max(1, self.W // 360)
            dx = round(dx / step) * step
            dy = round(dy / step) * step
            cw = round(cw / step) * step
            ch = round(ch / step) * step
        out = im.resize((self.W, self.H), Image.NEAREST if self.lp else Image.BICUBIC,
                        box=(dx, dy, dx + cw, dy + ch))
        if self.lp and self.tl["crt"] == "strong":
            out = ImageEnhance.Color(out).enhance(1.35)
        return out

    def frame(self, t, frame_idx=None):
        fps = self.tl["fps"]
        if frame_idx is None:
            frame_idx = int(round(t * fps))
        si = 0
        while si + 1 < len(self.shots) and t >= self.shots[si + 1]["start"]:
            si += 1
        sh = self.shots[si]
        u = max(0.0, t - sh["start"])
        dur = max(0.2, sh["end"] - sh["start"])
        ov = sh.get("overlay") or {}
        pop = min(1.0, u / 0.18)
        S = self.S

        if sh["role"] in ("menu", "recap"):
            base = self.menu.frame(t, ov.get("head"), ov.get("sub"), recap=(sh["role"] == "recap"), pop=pop)
        else:
            base = self._ken_burns(si, sh, u, dur)

        lay = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        if sh["role"] == "cut":
            if sh.get("card") and u < 2.2:
                a = min(1.0, u / 0.16) * (1.0 if u < 1.9 else max(0.0, (2.2 - u) / 0.3))
                stext(lay, (self.W / 2, 0.115 * self.H), sh["card"]["small"], 32 * S, alpha=a, stroke=3 * S, base=base)
                wrapped_big = "\n".join(textwrap.wrap(sh["card"]["big"], 17))
                n_ln = wrapped_big.count("\n") + 1
                stext(lay, (self.W / 2, 0.115 * self.H + (50 + 32 * n_ln) * S), wrapped_big, 56 * S, alpha=a, stroke=5 * S, base=base)
            else:
                for cs, ce, txt, csi in self.captions:
                    if csi == si and cs <= t < ce:
                        cu = min(1.0, (t - cs) / 0.10)
                        stext(lay, (self.W / 2, 0.215 * self.H + (1.0 - cu) * 8.0 * S),
                              "\n".join(textwrap.wrap(txt, 22)), 44 * S, alpha=cu, stroke=4 * S, base=base)
                        break
            if sh.get("stamp"):
                st_t = max(0.4 * dur, dur - 1.45)
                if u >= st_t:
                    su = min(1.0, (u - st_t) / 0.15)
                    tier = sh["stamp"]
                    stext(lay, (self.W / 2, 0.335 * self.H), tier, int(54 * S * (1.2 - 0.2 * su)),
                          fill=TIER_COLORS.get(tier, (255, 255, 255)), alpha=su, stroke=5 * S, base=base)

        comp = Image.alpha_composite(base.convert("RGBA"), lay).convert("RGB")
        glitch = (1.0 - u / 0.16) if (sh["role"] in ("cut", "recap") and u < 0.16) else 0.0
        return self.crt(comp, t, frame_idx, glitch)


def encode_video(spec, tl, wav_path, out_mp4, crf=20):
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    r = ReelRenderer(spec, tl)
    fps = tl["fps"]
    W, H = tl["size"]
    n_frames = int(round(tl["total"] * fps))
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-i", wav_path,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n_frames):
        proc.stdin.write(r.frame(f / fps, f).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg encode failed for {out_mp4}")

    stem = os.path.splitext(out_mp4)[0]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.8", "-i", out_mp4,
                    "-frames:v", "1", "-q:v", "2", stem + "_cover.jpg"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out_mp4,
                    "-vf", f"fps={24.0 / max(1.0, tl['total']):.5f},scale=320:-1,tile=6x4",
                    "-frames:v", "1", "-q:v", "3", stem + "_contact.jpg"], check=True)
    return out_mp4
