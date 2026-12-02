"""Narration synthesis and sub-shot pause detection for stick-stories."""
from __future__ import annotations

import os
import shlex
import subprocess
import wave
from pathlib import Path
import numpy as np

SR = 48000
_KOKORO = {}


def _decode(path: str | Path, sr: int = SR) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def write_wav(path: str | Path, audio: np.ndarray, sr: int = SR) -> None:
    a = np.clip(audio, -1.0, 1.0)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767.0).astype(np.int16).tobytes())


def _trim(a: np.ndarray, sr: int = SR) -> np.ndarray:
    win = max(1, int(sr * 0.015))
    env = np.sqrt(np.convolve(a * a, np.ones(win) / win, "same"))
    on = np.flatnonzero(env > max(0.008, env.max() * 0.05))
    if not len(on):
        return a
    return a[max(0, int(on[0]) - int(0.02 * sr)) : min(len(a), int(on[-1]) + int(0.05 * sr))]


def _kokoro_panel(text: str, v: dict, work: Path) -> np.ndarray | None:
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        return None
    d = (
        v.get("model")
        or os.environ.get("STICKSTORY_VOICES")
        or os.environ.get("CHOICEREEL_VOICES")
        or os.environ.get("MAPSTORY_VOICES")
        or str(Path(__file__).resolve().parent.parent / "voices")
    )
    onnx, bins = os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")
    if not (os.path.exists(onnx) and os.path.exists(bins)):
        return None
    if d not in _KOKORO:
        _KOKORO[d] = Kokoro(onnx, bins)
    sp = v.get("voice") or "am_fenrir"
    a, sr = _KOKORO[d].create(
        text,
        voice=sp,
        speed=max(0.96, float(v.get("speed", 1.06))),
        lang="en-gb" if str(sp).startswith("b") else "en-us",
    )
    tmp = work / f"_tmp_ss_{os.getpid()}.wav"
    write_wav(tmp, np.asarray(a, np.float32), sr)
    pcm = _decode(tmp, SR)
    try:
        tmp.unlink()
    except OSError:
        pass
    return _trim(pcm, SR)


def _sapi_panel(text: str, v: dict, work: Path) -> np.ndarray | None:
    if os.name != "nt":
        return None
    tmp = work / "_sapi_p.wav"
    rate = int(round((float(v.get("speed", 1.06)) - 1.0) * 10))
    txt_esc = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {max(-2, min(6, rate))}; "
        f"$s.SetOutputToWaveFile('{str(tmp)}'); "
        f"$s.Speak('{txt_esc}'); $s.Dispose()"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    if r.returncode != 0 or not tmp.exists():
        return None
    return _trim(_decode(tmp, SR), SR)


def _cmd_panel(text: str, v: dict, work: Path) -> np.ndarray | None:
    cmd = v.get("command")
    if not cmd:
        return None
    tmp = work / "_cmd_p.wav"
    args = [x.replace("{text}", text).replace("{out}", str(tmp)) for x in shlex.split(cmd, posix=os.name != "nt")]
    subprocess.run(args, check=True)
    return _trim(_decode(tmp, SR), SR)


def _find_clause_splits(pcm: np.ndarray, n_sub: int, sr: int = SR) -> list[float]:
    """Finds natural low-energy syllable/clause dips inside a panel's speech waveform."""
    dur = len(pcm) / sr
    if n_sub <= 1 or dur <= 0.5:
        return []
    win = max(1, int(sr * 0.045))
    if float(np.abs(pcm).max()) < 1e-4:
        return [round(dur * k / n_sub, 3) for k in range(1, n_sub)]
    env = np.sqrt(np.convolve(pcm * pcm, np.ones(win) / win, "same"))
    splits: list[float] = []
    for k in range(1, n_sub):
        target = dur * (k / n_sub)
        lo = int(max(0.55, target - 0.55) * sr)
        hi = int(min(dur - 0.55, target + 0.55) * sr)
        if hi <= lo + 10:
            splits.append(round(target, 3))
        else:
            best_idx = lo + int(np.argmin(env[lo:hi]))
            splits.append(round(best_idx / sr, 3))
    return splits


def synthesize_panel_wavs(spec: dict, out_dir: Path) -> Path:
    """Pre-synthesizes per-panel WAV files (<panel_id>.wav) into out_dir for portable/distributed renders."""
    out_dir.mkdir(parents=True, exist_ok=True)
    v = spec.get("voice") or {"engine": "kokoro"}
    eng = v.get("engine", "kokoro")
    spec_dir = Path(spec.get("_spec_path", ".")).parent

    for p in spec["panels"]:
        dst = out_dir / f"{p['id']}.wav"
        txt = p["narration"].strip()
        pcm = None
        if eng == "files" and v.get("audio_dir"):
            ad = (spec_dir / v["audio_dir"]).resolve()
            for ext in (".wav", ".mp3"):
                cand = ad / f"{p['id']}{ext}"
                if cand.exists():
                    pcm = _trim(_decode(cand, SR), SR)
                    break
        elif eng == "kokoro":
            pcm = _kokoro_panel(txt, v, out_dir)
        elif eng == "sapi":
            pcm = _sapi_panel(txt, v, out_dir)
        elif eng == "command":
            pcm = _cmd_panel(txt, v, out_dir)

        if pcm is None and eng not in ("none", "sapi") and os.name == "nt":
            pcm = _sapi_panel(txt, v, out_dir)
        if pcm is None:
            dur_s = max(2.2, len(txt.split()) / 3.1)
            pcm = np.zeros(int(dur_s * SR), np.float32)
        write_wav(dst, pcm, SR)
    return out_dir


def prepare_narration(spec: dict, work: Path) -> tuple[Path, list[dict], float, np.ndarray]:
    work.mkdir(parents=True, exist_ok=True)
    v = spec.get("voice") or {"engine": "kokoro"}
    eng = v.get("engine", "kokoro")
    spec_dir = Path(spec.get("_spec_path", ".")).parent
    cache_dir_env = os.environ.get("STICKSTORY_AUDIO_CACHE")
    cache_dir = Path(cache_dir_env).resolve() if cache_dir_env else None
    max_shot_s = float(spec.get("max_shot_s", 2.65))

    gap_s = 0.18
    tail_s = 0.28
    lead_s = 0.08
    gap_pcm = np.zeros(int(gap_s * SR), np.float32)
    chunks: list[np.ndarray] = [np.zeros(int(lead_s * SR), np.float32)]
    timings: list[dict] = []
    cur_t = lead_s

    alt_cams = {
        "zoom_in": ["pan_right", "zoom_out"],
        "zoom_out": ["zoom_in", "pan_left"],
        "pan_down": ["zoom_in", "pan_right"],
        "pan_up": ["zoom_in", "pan_left"],
        "pan_right": ["zoom_in", "pan_left"],
        "pan_left": ["zoom_in", "pan_right"],
    }

    for idx, p in enumerate(spec["panels"]):
        txt = p["narration"].strip()
        pcm = None
        if cache_dir and (cache_dir / f"{p['id']}.wav").exists():
            pcm = _trim(_decode(cache_dir / f"{p['id']}.wav", SR), SR)
        elif eng == "files" and v.get("audio_dir"):
            ad = (spec_dir / v["audio_dir"]).resolve()
            for ext in (".wav", ".mp3"):
                cand = ad / f"{p['id']}{ext}"
                if cand.exists():
                    pcm = _trim(_decode(cand, SR), SR)
                    break
        elif eng == "kokoro":
            pcm = _kokoro_panel(txt, v, work)
        elif eng == "sapi":
            pcm = _sapi_panel(txt, v, work)
        elif eng == "command":
            pcm = _cmd_panel(txt, v, work)

        if pcm is None and eng not in ("none", "sapi") and os.name == "nt":
            pcm = _sapi_panel(txt, v, work)
        if pcm is None:
            dur_s = max(2.2, len(txt.split()) / 3.1)
            pcm = np.zeros(int(dur_s * SR), np.float32)

        dur_s = len(pcm) / SR
        p_start = 0.0 if idx == 0 else cur_t
        p_end = cur_t + dur_s + (gap_s if idx < len(spec["panels"]) - 1 else tail_s)
        span_s = p_end - p_start

        # Subdivide panels > max_shot_s into at most 2 shots (Establishing Master -> Scene-Specific Insert, never A->B->A ping-pong)
        n_sub = 2 if span_s > max(2.90, max_shot_s) else 1
        rel_splits = _find_clause_splits(pcm, n_sub, SR)
        cut_pts = [p_start] + [round(cur_t + rs, 3) for rs in rel_splits] + [round(p_end, 3)]
        # Guard against tiny sliver sub-shots
        cleaned = [cut_pts[0]]
        for cp in cut_pts[1:-1]:
            if cp - cleaned[-1] >= 1.35 and cut_pts[-1] - cp >= 1.35:
                cleaned.append(cp)
        cleaned.append(cut_pts[-1])

        base_cam = p.get("camera", "zoom_in")
        views = ["wide", "close", "detail"]
        for sub_i in range(len(cleaned) - 1):
            sub_cam = base_cam if sub_i == 0 else alt_cams.get(base_cam, ["zoom_in", "pan_right"])[(sub_i - 1) % 2]
            timings.append({
                "id": p["id"],
                "panel_idx": idx,
                "sub_idx": sub_i,
                "sub_count": len(cleaned) - 1,
                "view": views[sub_i % len(views)],
                "start": cleaned[sub_i],
                "end": cleaned[sub_i + 1],
                "panel_start": round(p_start, 3),
                "panel_end": round(p_end, 3),
                "camera": sub_cam,
            })

        chunks.append(pcm)
        cur_t += dur_s
        if idx < len(spec["panels"]) - 1:
            chunks.append(gap_pcm)
            cur_t += gap_s

    chunks.append(np.zeros(int(tail_s * SR), np.float32))
    full = np.concatenate(chunks)
    total_dur = round(len(full) / SR, 3)
    timings[-1]["end"] = total_dur
    timings[-1]["panel_end"] = total_dur
    vo_wav = work / "voice.wav"
    write_wav(vo_wav, full, SR)
    return vo_wav, timings, total_dur, full
