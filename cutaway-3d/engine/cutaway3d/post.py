"""Post-processing for cutaway-3d: 2-word colour-cycled karaoke ASS captions, optional recorded SFX & music hooks, cover & contact sheet."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ASS BGR highlight cycle: yellow, cyan, green, coral
ASS_COLORS = ["&H0000D4FF&", "&H00FFE03F&", "&H005CFF5C&", "&H006D4DFF&"]

SFX_CANDIDATES = {
    "pop":    (["pop.wav", "pop.mp3", "sharp-pop.wav", "plop.wav"], -9.0),
    "thud":   (["thud.wav", "thud.mp3", "plop.wav", "impact.wav"], -6.0),
    "cut":    (["cut.wav", "whoosh.wav", "swish.wav"], -16.0),
    "hit":    (["hit.wav", "swoosh.wav", "impact.wav"], -8.0),
    "growl":  (["growl.wav", "bark.wav"], -10.0),
    "rope":   (["rope.wav", "creak.wav"], -6.0),
    "water":  (["water.wav", "splash.wav"], -10.0),
    "shine":  (["shine.wav", "chime.wav"], -12.0),
    "tap":    (["tap.wav", "click.wav", "pop.wav"], -14.0),
    "whoosh": (["whoosh.wav", "swish.wav"], -8.0),
}


def _group_words(words: list[dict], max_words: int = 2) -> list[list[int]]:
    groups: list[list[int]] = []
    cur: list[int] = []
    for i, w in enumerate(words):
        cur.append(i)
        txt = w["w"]
        brk = txt.endswith((".", ",", "!", "?", ";", ":"))
        art = re.sub(r"\W", "", txt.lower()) in ("a", "an", "the", "your", "his", "my")
        if len(cur) == max_words and art and not brk and max_words >= 2:
            groups.append(cur[:-1])
            cur = cur[-1:]
        elif brk or len(cur) >= max_words:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def write_ass(words: list[dict], ass_path: Path, w: int = 1080, h: int = 1920, font_size: int = 84, y_ratio: float = 0.50, max_words: int = 2) -> None:
    head = (
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\n\n"
        f"[V4+ Styles]\n"
        f"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        f"Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: cap,Montserrat ExtraBold,{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,7,3,5,40,40,0,1\n\n"
        f"[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    def ts(sec: float) -> str:
        sec = max(0.0, sec)
        hh = int(sec // 3600)
        mm = int((sec % 3600) // 60)
        ss = sec % 60
        return f"{hh}:{mm:02d}:{ss:05.2f}"

    events = []
    groups = _group_words(words, max_words=max_words)
    pos_y = int(round(h * y_ratio))
    for gi, g in enumerate(groups):
        col = ASS_COLORS[gi % len(ASS_COLORS)]
        g_end = words[groups[gi + 1][0]]["s"] if gi + 1 < len(groups) else words[g[-1]]["e"] + 0.6
        if g_end - words[g[-1]]["e"] > 0.5:
            g_end = words[g[-1]]["e"] + 0.35
        for j, wi in enumerate(g):
            t0 = words[wi]["s"]
            t1 = words[g[j + 1]]["s"] if j + 1 < len(g) else g_end
            parts = []
            for wj in g:
                clean = re.sub(r"[.,!?;:]+$", "", words[wj]["w"]).upper()
                parts.append(("{\\c" + col + "}" + clean + "{\\c&H00FFFFFF&}") if wj == wi else clean)
            pop = "{\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}" if j == 0 else ""
            events.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},cap,,0,0,0,,{{\\pos({w // 2},{pos_y})}}{pop}{' '.join(parts)}")
    ass_path.write_text(head + "\n".join(events) + "\n", encoding="utf-8")


def _resolve_sfx_file(sfx_dir: Path, cue_name: str) -> tuple[Path | None, float]:
    if cue_name not in SFX_CANDIDATES:
        return None, 0.0
    names, base_db = SFX_CANDIDATES[cue_name]
    for nm in names:
        cand = sfx_dir / nm
        if cand.exists():
            return cand, base_db
    return None, base_db


def assemble_video(spec: dict, frames_dir: Path, voice_wav: Path, words_json: Path, out_mp4: Path, assets_dir: Path) -> Path:
    words = json.loads(words_json.read_text(encoding="utf-8"))
    w, h = spec.get("resolution", [1080, 1920])
    fps = int(spec.get("fps", 30))
    cap_cfg = spec.get("captions") or {}
    sfx_meta_path = frames_dir / "sfx.json"
    meta = json.loads(sfx_meta_path.read_text(encoding="utf-8")) if sfx_meta_path.exists() else {
        "length": (words[-1]["e"] + 1.4) if words else 30.0,
        "sfx": [],
    }
    length = float(meta["length"])

    with tempfile.TemporaryDirectory(prefix="cutaway3d_post_") as tmp_s:
        tmp = Path(tmp_s)
        inputs = ["-framerate", str(fps), "-i", str(frames_dir / "f_%04d.jpg"), "-i", str(voice_wav)]
        fc = ["[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[v0]"]
        mix_refs = ["[v0]"]
        idx = 2

        spec_dir = Path(spec.get("_spec_path", ".")).parent
        music = spec.get("music")
        if isinstance(music, dict) and music.get("path"):
            m_path = (spec_dir / music["path"]).resolve()
            if m_path.exists():
                db_u = float(music.get("db_under_voice", -12.0))
                inputs += ["-stream_loop", "-1", "-i", str(m_path)]
                fc.append(
                    f"[{idx}:a]loudnorm=I={-16.0 + db_u:.1f}:TP=-3,aresample=48000,"
                    f"afade=t=out:st={max(0.0, length - 1.2):.2f}:d=1.2[m]"
                )
                mix_refs.append("[m]")
                idx += 1

        sfx_cfg = spec.get("sfx", False)
        if isinstance(sfx_cfg, dict) and sfx_cfg.get("dir"):
            s_dir = (spec_dir / sfx_cfg["dir"]).resolve()
            extra_db = float(sfx_cfg.get("gain_db", 0.0))
            last_by_kind: dict[str, float] = {}
            s_i = 0
            for t_s, name, g_db in sorted(meta.get("sfx", [])):
                if name in last_by_kind and float(t_s) - last_by_kind[name] < 0.12:
                    continue
                f_path, base_db = _resolve_sfx_file(s_dir, name)
                if f_path is None:
                    continue
                last_by_kind[name] = float(t_s)
                inputs += ["-i", str(f_path)]
                delay_ms = max(0, int(round(float(t_s) * 1000)))
                fc.append(f"[{idx}:a]aresample=48000,volume={base_db + float(g_db) + extra_db:.1f}dB,adelay={delay_ms}|{delay_ms},apad[s{s_i}]")
                mix_refs.append(f"[s{s_i}]")
                idx += 1
                s_i += 1

        fc.append(f"{''.join(mix_refs)}amix=inputs={len(mix_refs)}:normalize=0:duration=first,apad,atrim=0:{length:.3f},alimiter=limit=0.89[aout]")

        if cap_cfg.get("enabled", True) and words:
            ass_path = tmp / "captions.ass"
            write_ass(
                words,
                ass_path,
                w=w,
                h=h,
                font_size=int(cap_cfg.get("font_size", 84)),
                y_ratio=float(cap_cfg.get("y_ratio", 0.50)),
                max_words=int(cap_cfg.get("max_words", 2)),
            )
            ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:")
            fdir_esc = str(assets_dir).replace("\\", "/").replace(":", "\\:")
            fc.append(f"[0:v]subtitles='{ass_esc}':fontsdir='{fdir_esc}',format=yuv420p[vout]")
        else:
            fc.append("[0:v]format=yuv420p[vout]")

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = (
            ["ffmpeg", "-v", "error", "-y"]
            + inputs
            + [
                "-filter_complex", ";".join(fc),
                "-map", "[vout]", "-map", "[aout]",
                "-t", f"{length:.3f}",
                "-c:v", "libx264", "-crf", "20", "-maxrate", "4500k", "-bufsize", "9000k",
                "-preset", "medium", "-r", str(fps),
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(out_mp4),
            ]
        )
        subprocess.run(cmd, check=True)

    # Export designed cover + 12-frame contact sheet alongside the MP4
    cover_jpg = out_mp4.with_name(f"{out_mp4.stem}_cover.jpg")
    export_cover(spec, frames_dir, out_mp4, cover_jpg, assets_dir, duration=length, fps=fps, words=words)
    export_contact_sheet(out_mp4, out_mp4.with_name(f"{out_mp4.stem}_contact.jpg"), duration=length)
    return out_mp4


def export_cover(
    spec: dict,
    frames_dir: Path | None,
    mp4_path: Path,
    out_jpg: Path,
    assets_dir: Path,
    duration: float,
    fps: int = 30,
    words: list[dict] | None = None,
) -> None:
    """Renders a designed 9:16 cover from the y=0 cutaway reveal frame with bold title typography."""
    target_t = max(2.0, min(duration - 1.0, duration * 0.44))
    im: Image.Image | None = None
    if frames_dir is not None and frames_dir.exists():
        f_idx = max(1, int(round(target_t * fps)))
        raw_f = frames_dir / f"f_{f_idx:04d}.jpg"
        if raw_f.exists():
            im = Image.open(raw_f).convert("RGB")

    if im is None:
        # Pick a subtitle-free timestamp (the dramatic final cutaway cliffhanger tail has zero burned-in ASS text)
        best_t = max(0.2, duration - 0.08)
        with tempfile.TemporaryDirectory(prefix="cutaway3d_cov_") as td:
            fp = Path(td) / "cov.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{best_t:.2f}", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "2", str(fp)], check=True)
            im = Image.open(fp).convert("RGB")

    w, h = im.size
    # Subtle top readability scrim (clean cinema vignette, never a colored gradient)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odr = ImageDraw.Draw(overlay)
    band_h = int(h * 0.28)
    for py in range(band_h):
        alpha = int(155 * (1.0 - py / band_h) ** 1.6)
        odr.line([(0, py), (w, py)], fill=(12, 12, 16, alpha))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")

    dr = ImageDraw.Draw(im)
    font_path = assets_dir / "Montserrat-ExtraBold.ttf"
    raw_title = (spec.get("title") or spec.get("id", "CUTAWAY HIDEOUT").replace("-", " ")).strip().upper()
    # Keep cover punchy (2-4 words per line inside safe horizontal margins)
    toks = raw_title.split()
    lines: list[str] = []
    cur: list[str] = []
    for tk in toks:
        cur.append(tk)
        if len(" ".join(cur)) >= 14 or len(cur) >= 3:
            lines.append(" ".join(cur))
            cur = []
    if cur:
        lines.append(" ".join(cur))
    lines = lines[:3]

    max_tw = int(w * 0.84)
    chosen_font: ImageFont.FreeTypeFont | ImageFont.ImageFont = ImageFont.load_default()
    for sz in range(96, 46, -4):
        f_try = ImageFont.truetype(str(font_path), sz) if font_path.exists() else ImageFont.load_default()
        widest = max((dr.textbbox((0, 0), ln, font=f_try, stroke_width=8)[2] for ln in lines), default=0)
        if widest <= max_tw:
            chosen_font = f_try
            break

    y_cur = int(h * 0.065)
    for li, ln in enumerate(lines):
        bb = dr.textbbox((0, 0), ln, font=chosen_font, stroke_width=8)
        tw = bb[2] - bb[0]
        th = bb[3] - bb[1]
        fill_col = (255, 212, 0) if li == len(lines) - 1 else (255, 255, 255)
        dr.text(((w - tw) // 2, y_cur), ln, font=chosen_font, fill=fill_col, stroke_width=8, stroke_fill=(12, 12, 16))
        y_cur += th + 18

    im.save(out_jpg, quality=92)


def export_contact_sheet(mp4_path: Path, out_jpg: Path, duration: float, cols: int = 4, rows: int = 3) -> None:
    n = cols * rows
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 20))
    dr = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory(prefix="cutaway3d_cs_") as td:
        for i in range(n):
            t = max(0.1, min(duration - 0.2, duration * (i + 0.5) / n))
            fp = Path(td) / f"c_{i:02d}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4_path), "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(fp)], check=True)
            if fp.exists():
                im = Image.open(fp).convert("RGB")
                x, y = (i % cols) * tw, (i // cols) * th
                sheet.paste(im, (x, y))
                dr.rectangle([x + 6, y + 6, x + 78, y + 30], fill=(0, 0, 0))
                dr.text((x + 12, y + 11), f"{t:4.1f}s", fill=(255, 255, 255))
    sheet.save(out_jpg, quality=90)
