"""Narration synthesis (kokoro / piper / sapi / command / files / none) and exact word-timestamp alignment."""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import wave
from pathlib import Path
import numpy as np

SR = 48000
_KOKORO = {}
_PIPER = {}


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


def trim_speech(a: np.ndarray, sr: int = SR) -> np.ndarray:
    win = max(1, int(sr * 0.015))
    env = np.sqrt(np.convolve(a * a, np.ones(win) / win, "same"))
    on = np.flatnonzero(env > max(0.008, env.max() * 0.05))
    if not len(on):
        return a
    i0 = max(0, int(on[0]) - int(0.02 * sr))
    i1 = min(len(a), int(on[-1]) + int(0.06 * sr))
    return a[i0:i1]


def _kokoro_sent(text: str, v: dict, work_dir: Path) -> np.ndarray | None:
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        return None
    d = (
        v.get("model")
        or os.environ.get("CUTAWAY_VOICES")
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
        speed=max(0.98, float(v.get("speed", 1.12))),
        lang="en-gb" if str(sp).startswith("b") else "en-us",
    )
    tmp = work_dir / f"_tmp_kokoro_{os.getpid()}.wav"
    write_wav(tmp, np.asarray(a, np.float32), sr)
    pcm = _decode(tmp, SR)
    try:
        tmp.unlink()
    except OSError:
        pass
    return trim_speech(pcm, SR)


def _piper_sent(text: str, v: dict, work_dir: Path) -> np.ndarray | None:
    try:
        from piper import PiperVoice, SynthesisConfig
    except ImportError:
        return None
    model = v.get("model") or os.environ.get("CUTAWAY_PIPER_MODEL") or ""
    if not model or not os.path.exists(model):
        return None
    if model not in _PIPER:
        _PIPER[model] = PiperVoice.load(model)
    cfg = SynthesisConfig(length_scale=1.0 / max(0.5, float(v.get("speed", 1.10))))
    tmp = work_dir / "_piper_tmp.wav"
    with wave.open(str(tmp), "wb") as w:
        _PIPER[model].synthesize_wav(text, w, syn_config=cfg)
    return trim_speech(_decode(tmp, SR), SR)


def _sapi_sent(text: str, v: dict, work_dir: Path) -> np.ndarray | None:
    if os.name != "nt":
        return None
    tmp = work_dir / "_sapi_tmp.wav"
    rate = int(round((float(v.get("speed", 1.12)) - 1.0) * 10))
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
    return trim_speech(_decode(tmp, SR), SR)


def _command_sent(text: str, v: dict, work_dir: Path) -> np.ndarray | None:
    cmd = v.get("command")
    if not cmd:
        return None
    tmp = work_dir / "_cmd_tmp.wav"
    args = [x.replace("{text}", text).replace("{out}", str(tmp)) for x in shlex.split(cmd, posix=os.name != "nt")]
    subprocess.run(args, check=True)
    return trim_speech(_decode(tmp, SR), SR)


def _distribute_words_in_span(sentence: str, t0: float, t1: float) -> list[dict]:
    tokens = sentence.strip().split()
    weights = [max(1.5, float(len(re.sub(r"\W", "", tok)))) for tok in tokens]
    total_w = sum(weights)
    dur = max(0.25, t1 - t0)
    out = []
    cur = t0
    for tok, w in zip(tokens, weights):
        wd = dur * (w / total_w)
        out.append({"w": tok, "s": round(cur, 3), "e": round(cur + wd, 3)})
        cur += wd
    return out


def _align_whisper_If_available(wav_path: Path, beats: list[dict], sent_spans: list[tuple[float, float]]) -> list[dict] | None:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    for env_k in ("HF_HOME", "HUGGINGFACE_HUB_CACHE"):
        ev = os.environ.get(env_k)
        if ev and os.path.splitdrive(ev)[0] and not os.path.exists(os.path.splitdrive(ev)[0] + os.sep):
            os.environ.pop(env_k, None)
    try:
        model = WhisperModel("base.en", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(str(wav_path), word_timestamps=True)
        heard = []
        for sg in segs:
            for w in sg.words or []:
                heard.append({"w": w.word.strip(), "s": float(w.start), "e": float(w.end)})
        if not heard:
            return None
    except Exception:
        return None

    # Align exact beat script tokens per sentence window so punctuation & sentence boundaries are 100% preserved
    aligned = []
    for beat, (s0, s1) in zip(beats, sent_spans):
        in_span = [h for h in heard if s0 - 0.12 <= 0.5 * (h["s"] + h["e"]) <= s1 + 0.12]
        toks = beat["text"].strip().split()
        if len(in_span) == len(toks):
            for tok, h in zip(toks, in_span):
                aligned.append({"w": tok, "s": round(max(s0, h["s"]), 3), "e": round(min(s1, max(h["s"] + 0.05, h["e"])), 3)})
        else:
            aligned.extend(_distribute_words_in_span(beat["text"], s0, s1))
    return aligned


def build_narration(spec: dict, work_dir: Path) -> tuple[Path, Path]:
    """Synthesises or loads narration WAV + aligned words.json into work_dir."""
    work_dir.mkdir(parents=True, exist_ok=True)
    v = spec.get("voice") or {"engine": "none"}
    eng = v.get("engine", "kokoro")
    beats = spec["beats"]
    spec_dir = Path(spec.get("_spec_path", ".")).parent

    voice_wav = work_dir / "voice.wav"
    words_json = work_dir / "words.json"

    cache_env = os.environ.get("CUTAWAY_AUDIO_CACHE")
    if cache_env:
        cdir = Path(cache_env).resolve()
        c_wav = cdir / f"{spec['id']}.wav"
        c_wds = cdir / f"{spec['id']}_words.json"
        if c_wav.exists() and c_wds.exists():
            write_wav(voice_wav, _decode(c_wav, SR), SR)
            words_json.write_text(c_wds.read_text(encoding="utf-8"), encoding="utf-8")
            return voice_wav, words_json

    if eng == "files" and v.get("audio_path"):
        src_audio = (spec_dir / v["audio_path"]).resolve()
        pcm = _decode(src_audio, SR)
        write_wav(voice_wav, pcm, SR)
        if v.get("words_path"):
            src_words = (spec_dir / v["words_path"]).resolve()
            words_json.write_text(src_words.read_text(encoding="utf-8"), encoding="utf-8")
            return voice_wav, words_json
        dur = len(pcm) / SR
        total_toks = sum(len(b["text"].split()) for b in beats)
        cur = 0.08
        spans = []
        for b in beats:
            sd = (dur - 0.16) * (len(b["text"].split()) / max(1, total_toks))
            spans.append((cur, cur + sd))
            cur += sd
        words = _align_whisper_If_available(voice_wav, beats, spans) or [
            w for b, (s0, s1) in zip(beats, spans) for w in _distribute_words_in_span(b["text"], s0, s1)
        ]
        words_json.write_text(json.dumps(words, indent=2), encoding="utf-8")
        return voice_wav, words_json

    gap_s = 0.16
    gap_pcm = np.zeros(int(gap_s * SR), np.float32)
    chunks: list[np.ndarray] = [np.zeros(int(0.05 * SR), np.float32)]
    spans: list[tuple[float, float]] = []
    words_fallback: list[dict] = []
    cur_t = 0.05

    for idx, b in enumerate(beats):
        txt = b["text"].strip()
        pcm_s = None
        if eng == "kokoro":
            pcm_s = _kokoro_sent(txt, v, work_dir)
        elif eng == "piper":
            pcm_s = _piper_sent(txt, v, work_dir)
        elif eng == "sapi":
            pcm_s = _sapi_sent(txt, v, work_dir)
        elif eng == "command":
            pcm_s = _command_sent(txt, v, work_dir)

        if pcm_s is None and eng not in ("none", "sapi") and os.name == "nt":
            pcm_s = _sapi_sent(txt, v, work_dir)

        if pcm_s is None:
            # Deterministic silent timing (~3.8 words/s) for headless blocking/CI
            dur_s = max(1.1, len(txt.split()) / 3.85)
            pcm_s = np.zeros(int(dur_s * SR), np.float32)

        dur_s = len(pcm_s) / SR
        spans.append((cur_t, cur_t + dur_s))
        words_fallback.extend(_distribute_words_in_span(txt, cur_t, cur_t + dur_s))
        chunks.append(pcm_s)
        cur_t += dur_s
        if idx < len(beats) - 1:
            chunks.append(gap_pcm)
            cur_t += gap_s

    full_pcm = np.concatenate(chunks)
    write_wav(voice_wav, full_pcm, SR)

    has_speech = float(np.abs(full_pcm).max()) > 1e-3
    words = (_align_whisper_If_available(voice_wav, beats, spans) if has_speech else None) or words_fallback
    words_json.write_text(json.dumps(words, indent=2), encoding="utf-8")
    return voice_wav, words_json
