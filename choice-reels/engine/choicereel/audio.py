"""Narration hooks (kokoro / piper / command / files / none), synthesised analog tape static & tier stings,
optional per-option music switcher (off by default), and -14 LUFS loudness-normalised stereo mix."""
import hashlib
import json
import math
import os
import shlex
import subprocess
import wave
import numpy as np

SR = 48000
_KOKORO = {}
_PIPER = {}
_WARNED = []


def _read_wav(path):
    with wave.open(path) as w:
        n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768.0
    return a.reshape(-1, ch).mean(1), sr


def _decode(path, sr=SR, mono=True):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1" if mono else "2", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    return a if mono else a.reshape(-1, 2)


def write_wav(path, a, sr=SR):
    a = np.clip(a, -1.0, 1.0)
    if a.ndim == 1:
        a = a[:, None]
    with wave.open(path, "wb") as w:
        w.setnchannels(a.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767.0).astype(np.int16).tobytes())


def speech_span(a, sr):
    win = max(1, int(sr * 0.02))
    env = np.sqrt(np.convolve(a * a, np.ones(win) / win, "same"))
    on = np.flatnonzero(env > max(0.01, env.max() * 0.06))
    if not len(on):
        return [0.0, len(a) / sr]
    return [float(on[0] / sr), float(on[-1] / sr)]


def _kokoro_tts(text, out, v):
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        return False
    d = v.get("model") or os.environ.get("CHOICEREEL_VOICES") or os.path.join(os.path.dirname(__file__), "..", "voices")
    onnx, bins = os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")
    if not (os.path.exists(onnx) and os.path.exists(bins)):
        return False
    if d not in _KOKORO:
        _KOKORO[d] = Kokoro(onnx, bins)
    sp = v.get("speaker") or "am_fenrir"
    a, sr = _KOKORO[d].create(text, voice=sp, speed=float(v.get("speed", 1.05)),
                              lang="en-gb" if str(sp).startswith("b") else "en-us")
    tmp = out + ".raw.wav"
    write_wav(tmp, np.asarray(a, np.float32), sr)
    write_wav(out, _decode(tmp))
    os.remove(tmp)
    return True


def _piper_tts(text, out, v):
    try:
        from piper import PiperVoice, SynthesisConfig
    except ImportError:
        return False
    model = v.get("model") or os.environ.get("CHOICEREEL_PIPER_MODEL") or ""
    if model and not os.path.exists(model):
        for d in (os.environ.get("CHOICEREEL_VOICES", ""), os.path.join(os.path.dirname(__file__), "..", "voices")):
            if d and os.path.exists(os.path.join(d, os.path.basename(model))):
                model = os.path.join(d, os.path.basename(model))
                break
    if not model or not os.path.exists(model):
        return False
    if model not in _PIPER:
        _PIPER[model] = PiperVoice.load(model)
    cfg = SynthesisConfig(speaker_id=v.get("speaker"), length_scale=1.0 / max(0.5, float(v.get("speed", 1.0))))
    tmp = out + ".22k.wav"
    with wave.open(tmp, "wb") as w:
        _PIPER[model].synthesize_wav(text, w, syn_config=cfg)
    write_wav(out, _decode(tmp))
    os.remove(tmp)
    return True


def _command_tts(text, out, v):
    cmd = v.get("command")
    if not cmd:
        return False
    tmp = out + ".cmd.wav"
    args = [x.replace("{text}", text).replace("{out}", tmp) for x in shlex.split(cmd, posix=os.name != "nt")]
    subprocess.run(args, check=True)
    write_wav(out, _decode(tmp))
    os.remove(tmp)
    return True


def prepare_vo(spec, work):
    v = spec.get("voice") or {"engine": "none"}
    eng = v.get("engine", "none")
    vodir = os.path.join(work, "vo")
    os.makedirs(vodir, exist_ok=True)
    out = []
    for i, b in enumerate(spec["beats"]):
        text = b["text"].strip()
        if not text:
            out.append(dict(path=None, dur=0.0, speech=[0.0, 0.0]))
            continue
        if eng == "none":
            d = max(1.3, len(text.split()) / 2.65 + 0.25)
            out.append(dict(path=None, dur=d, speech=[0.06, d - 0.06]))
            continue
        if eng == "files":
            src = b.get("audio")
            if not src:
                raise ValueError(f"beat {b['id']}: voice.engine=files requires beat.audio")
            src = src if os.path.isabs(src) else os.path.join(spec["_dir"], src)
            path = os.path.join(vodir, f"b{i + 1:02d}.wav")
            write_wav(path, _decode(src))
        else:
            h = hashlib.sha1(json.dumps([eng, text, v.get("speaker"), v.get("speed", 1.05), v.get("command")]).encode()).hexdigest()[:10]
            path = os.path.join(vodir, f"b{i + 1:02d}_{h}.wav")
            if not os.path.exists(path):
                fn = {"kokoro": _kokoro_tts, "piper": _piper_tts, "command": _command_tts}.get(eng)
                if fn is None or not fn(text, path, v):
                    if not _WARNED:
                        print(f"[choicereel] voice engine '{eng}' unavailable; timing reel silently (see README)")
                        _WARNED.append(1)
                    d = max(1.3, len(text.split()) / 2.65 + 0.25)
                    out.append(dict(path=None, dur=d, speech=[0.06, d - 0.06]))
                    continue
        a, sr = _read_wav(path)
        out.append(dict(path=path, dur=len(a) / sr, speech=speech_span(a, sr)))
    return out


def _synth_sting(kind):
    if kind == "menu":
        t = np.arange(int(0.28 * SR)) / SR
        y = (0.5 * np.sin(2 * np.pi * 523.25 * t) + 0.35 * np.sin(2 * np.pi * 659.25 * t)) * np.exp(-t * 11.0)
        return (y * 0.28).astype(np.float32)
    if kind == "card":
        t = np.arange(int(0.08 * SR)) / SR
        f = 680.0 * np.exp(-t * 22.0) + 320.0
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 42.0) * 0.32).astype(np.float32)
    if kind == "SAFE":
        t = np.arange(int(0.38 * SR)) / SR
        y = (0.55 * np.sin(2 * np.pi * 587.33 * t) + 0.45 * np.sin(2 * np.pi * 880.0 * t)) * np.exp(-t * 8.5)
        return (y * 0.30).astype(np.float32)
    if kind in ("STORY", "MEDIUM"):
        t = np.arange(int(0.36 * SR)) / SR
        y = (0.55 * np.sin(2 * np.pi * 440.0 * t) + 0.40 * np.sin(2 * np.pi * 659.25 * t)) * np.exp(-t * 9.0)
        return (y * 0.28).astype(np.float32)
    # DANGEROUS: low dissonant sub-pulse
    t = np.arange(int(0.42 * SR)) / SR
    y = (0.65 * np.sin(2 * np.pi * 92.5 * t) + 0.45 * np.sin(2 * np.pi * 130.8 * t)) * np.exp(-t * 7.5)
    return (y * 0.42).astype(np.float32)


def mix_audio(spec, tl, out_wav):
    total = tl["total"]
    n = int(round(total * SR)) + SR // 4
    vo = np.zeros(n, np.float32)
    has_vo = False
    for b in tl["beats"]:
        if b.get("vo_path") and os.path.exists(b["vo_path"]):
            a, sr = _read_wav(b["vo_path"])
            a = a / (np.abs(a).max() + 1e-6) * 0.72
            t0, t1 = b.get("vo_trim", [0.0, len(a) / sr])
            a = a[int(t0 * sr):int(t1 * sr)].copy()
            fd = min(len(a) // 3, int(0.01 * sr))
            if fd > 1:
                a[:fd] *= np.linspace(0.0, 1.0, fd)
                a[-fd:] *= np.linspace(1.0, 0.0, fd)
            i0 = max(0, int(round((b["vo_start"] + t0) * SR)))
            vo[i0:i0 + len(a)] += a[:max(0, min(len(a), n - i0))]
            has_vo = True

    sfx_mode = spec.get("sfx", "synth")
    fx = np.zeros(n, np.float32)
    if sfx_mode:
        rng = np.random.RandomState(11)
        # Subtle analog tape hiss + 60/120 Hz fluorescent room tone (louder during DANGEROUS options)
        hiss = rng.randn(n).astype(np.float32)
        hiss = hiss - np.convolve(hiss, np.ones(64) / 64.0, "same")
        hiss /= (np.std(hiss) + 1e-6)
        tt = np.arange(n) / SR
        hum = 0.6 * np.sin(2 * np.pi * 60.0 * tt) + 0.3 * np.sin(2 * np.pi * 120.0 * tt)
        lvl = np.ones(n, np.float32)
        for opt_i, o in enumerate(spec["options"]):
            if o["tier"] == "DANGEROUS":
                opt_shots = [sh for sh in tl["shots"] if sh.get("option") == opt_i]
                if opt_shots:
                    a0 = max(0, int((opt_shots[0]["start"] - 0.3) * SR))
                    a1 = min(n, int((opt_shots[-1]["end"] + 0.3) * SR))
                    if a1 > a0:
                        lvl[a0:a1] += 0.9
        fx += hiss * (10.0 ** (-41.0 / 20.0)) * lvl + hum * 0.0022 * lvl

        # Cut bursts & tier stings
        custom = {}
        if isinstance(sfx_mode, dict) and sfx_mode.get("dir"):
            sdir = sfx_mode["dir"] if os.path.isabs(sfx_mode["dir"]) else os.path.join(spec["_dir"], sfx_mode["dir"])
            if os.path.isdir(sdir):
                for fn in sorted(os.listdir(sdir)):
                    stem = os.path.splitext(fn)[0].lower()
                    custom[stem] = _decode(os.path.join(sdir, fn))

        def get_sting(k):
            for ck, arr in custom.items():
                if ck.startswith(k.lower()):
                    return arr * 0.4
            return _synth_sting(k)

        for idx, sh in enumerate(tl["shots"]):
            s0, e0 = sh["start"], sh["end"]
            if sh["role"] in ("cut", "recap"):
                ln = int(0.11 * SR)
                env = np.exp(-np.linspace(0.0, 5.5, ln))
                burst = (rng.randn(ln).astype(np.float32) - 0.0) * env * 0.045
                i0 = max(0, int(s0 * SR))
                fx[i0:i0 + ln] += burst[:max(0, min(ln, n - i0))]
            if sh["role"] == "menu" and idx == 0:
                st = get_sting("menu")
                fx[:min(n, len(st))] += st[:min(n, len(st))]
            if sh.get("card"):
                st = get_sting("card")
                i0 = max(0, int((s0 + 0.06) * SR))
                fx[i0:i0 + len(st)] += st[:max(0, min(len(st), n - i0))]
            if sh.get("stamp"):
                dur_s = e0 - s0
                st_t = s0 + max(0.4 * dur_s, dur_s - 1.45)
                st = get_sting(sh["stamp"])
                i0 = max(0, int(st_t * SR))
                fx[i0:i0 + len(st)] += st[:max(0, min(len(st), n - i0))]

    stereo = np.stack([vo + fx, vo + fx], axis=1)

    # Optional per-option music switcher (off by default)
    mcfg = spec.get("music")
    if mcfg:
        bed = np.zeros((n, 2), np.float32)
        segs = []
        t_prev = 0.0
        menu_tr = mcfg.get("menu")
        for opt_i, o in enumerate(spec["options"]):
            opt_shots = [sh for sh in tl["shots"] if sh.get("option") == opt_i]
            if not opt_shots:
                continue
            c0, c1 = opt_shots[0]["start"], opt_shots[-1]["end"]
            if c0 > t_prev + 0.02 and menu_tr:
                segs.append((t_prev, c0, menu_tr, 0.0))
            tr = o.get("music") or (mcfg.get("by_tier") or {}).get(o["tier"])
            if tr:
                segs.append((c0, c1, tr, float(o.get("music_ss", 0.0))))
            t_prev = c1
        if t_prev < total - 0.02 and menu_tr:
            segs.append((t_prev, total, menu_tr, 0.0))
        gain = 10.0 ** (float(mcfg.get("gain_db", -10.0)) / 20.0)
        xf = 0.8
        for t0, t1, tr_rel, ss in segs:
            p = tr_rel if os.path.isabs(tr_rel) else os.path.join(spec["_dir"], tr_rel)
            if not os.path.exists(p):
                continue
            a0, a1 = max(0.0, t0 - xf * 0.5), min(total, t1 + xf * 0.5)
            need = int((a1 - a0) * SR)
            raw = _decode(p, sr=SR, mono=False)
            off_s = int(ss * SR) % max(1, len(raw))
            raw = np.roll(raw, -off_s, axis=0)
            if len(raw) < need:
                raw = np.tile(raw, (need // max(1, len(raw)) + 2, 1))
            seg = raw[:need].copy() * gain
            fi = min(len(seg) // 2, int(xf * SR))
            if fi > 1:
                seg[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
                seg[-fi:] *= np.linspace(1.0, 0.0, fi)[:, None]
            i0 = int(a0 * SR)
            m_len = min(len(seg), n - i0)
            bed[i0:i0 + m_len] += seg[:m_len]
        if has_vo:
            env = np.sqrt(np.convolve(vo * vo, np.ones(SR // 10) / (SR // 10), "same"))
            duck = (1.0 - 0.55 * np.clip(env / 0.06, 0.0, 1.0))[:, None]
            bed *= duck
        stereo += bed

    stereo = np.tanh(stereo[:int(round(total * SR))] * 0.95)
    raw_wav = out_wav + ".pre.wav"
    write_wav(raw_wav, stereo, SR)
    if has_vo or mcfg:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_wav,
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), out_wav], check=True)
        os.remove(raw_wav)
    else:
        os.replace(raw_wav, out_wav)
    return out_wav
