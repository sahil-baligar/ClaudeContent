"""Narration synthesis for stick-stories (kokoro / piper / sapi / command / files / none)."""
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
    return a[max(0, int(on[0]) - int(0.02 * sr)) : min(len(a), int(on[-1]) + int(0.06 * sr))]


def _kokoro_panel(text: str, v: dict) -> np.ndarray | None:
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
        speed=float(v.get("speed", 1.04)),
        lang="en-gb" if str(sp).startswith("b") else "en-us",
    )
    tmp = os.path.join(d, f"_tmp_ss_{os.getpid()}.wav")
    write_wav(tmp, np.asarray(a, np.float32), sr)
    pcm = _decode(tmp, SR)
    try:
        os.remove(tmp)
    except OSError:
        pass
    return _trim(pcm, SR)


def _sapi_panel(text: str, v: dict, work: Path) -> np.ndarray | None:
    if os.name != "nt":
        return None
    tmp = work / "_sapi_p.wav"
    rate = int(round((float(v.get("speed", 1.04)) - 1.0) * 10))
    txt_esc = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {max(-4, min(6, rate))}; "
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


def prepare_narration(spec: dict, work: Path) -> tuple[Path, list[dict], float]:
    work.mkdir(parents=True, exist_ok=True)
    v = spec.get("voice") or {"engine": "kokoro"}
    eng = v.get("engine", "kokoro")
    spec_dir = Path(spec.get("_spec_path", ".")).parent

    gap_s = 0.24
    gap_pcm = np.zeros(int(gap_s * SR), np.float32)
    chunks: list[np.ndarray] = [np.zeros(int(0.12 * SR), np.float32)]
    timings: list[dict] = []
    cur_t = 0.12

    for idx, p in enumerate(spec["panels"]):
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
            pcm = _kokoro_panel(txt, v)
        elif eng == "sapi":
            pcm = _sapi_panel(txt, v, work)
        elif eng == "command":
            pcm = _cmd_panel(txt, v, work)

        if pcm is None and eng not in ("none", "sapi") and os.name == "nt":
            pcm = _sapi_panel(txt, v, work)
        if pcm is None:
            dur_s = max(2.2, len(txt.split()) / 2.85)
            pcm = np.zeros(int(dur_s * SR), np.float32)

        dur_s = len(pcm) / SR
        end_t = cur_t + dur_s + (gap_s if idx < len(spec["panels"]) - 1 else 0.45)
        timings.append({
            "id": p["id"],
            "start": round(0.0 if idx == 0 else cur_t, 3),
            "end": round(end_t, 3),
            "camera": p.get("camera", "zoom_in"),
        })
        chunks.append(pcm)
        cur_t += dur_s
        if idx < len(spec["panels"]) - 1:
            chunks.append(gap_pcm)
            cur_t += gap_s

    chunks.append(np.zeros(int(0.45 * SR), np.float32))
    full = np.concatenate(chunks)
    total_dur = round(len(full) / SR, 3)
    timings[-1]["end"] = total_dur
    vo_wav = work / "voice.wav"
    write_wav(vo_wav, full, SR)
    return vo_wav, timings, total_dur
