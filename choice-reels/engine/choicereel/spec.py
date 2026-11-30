"""Spec validation (JSON Schema + structural rules) and timeline builder with auto sub-cuts."""
import json
import os
try:
    from jsonschema import Draft202012Validator
except ImportError:
    Draft202012Validator = None

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "..", "..", "schema", "reel.schema.json")
LEAD, TAIL = 0.08, 0.28   # lead + tail <= 0.36 s keeps voice gaps tight (< 0.5 s)


def load(path):
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    s["_dir"] = os.path.dirname(os.path.abspath(path))
    validate(s)
    return s


def validate(s):
    if Draft202012Validator is not None and os.path.exists(SCHEMA_PATH):
        schema = json.load(open(SCHEMA_PATH, encoding="utf-8"))
        Draft202012Validator(schema).validate(s)
    errs = []
    w, h = s.get("size", [1080, 1920])
    if abs((w / h) - (9.0 / 16.0)) > 0.02:
        errs.append(f"size {w}x{h} must be 9:16 vertical")
    seen_scenes = []
    for b in s["beats"]:
        if b["role"] == "cut":
            if "option" not in b:
                errs.append(f"beat {b['id']}: cut beat requires 'option' (0..3)")
            sc = b.get("scene")
            if not sc:
                errs.append(f"beat {b['id']}: cut beat requires 'scene'")
            else:
                key = json.dumps(sc, sort_keys=True)
                if key in seen_scenes:
                    errs.append(f"beat {b['id']}: duplicate scene {sc} (no repeated scenes inside a reel)")
                seen_scenes.append(key)
    for opt_i in range(4):
        opt_cuts = [b for b in s["beats"] if b["role"] == "cut" and b.get("option") == opt_i]
        if len(opt_cuts) < 2:
            errs.append(f"option {opt_i + 1}: needs at least 2 cuts (got {len(opt_cuts)})")
        elif not opt_cuts[-1].get("stamp"):
            errs.append(f"option {opt_i + 1}: final cut '{opt_cuts[-1]['id']}' needs an outcome 'stamp'")
    if s.get("music"):
        m = s["music"]
        tracks = [o.get("music") or (m.get("by_tier") or {}).get(o["tier"]) for o in s["options"]]
        for i in range(1, len(tracks)):
            if tracks[i] and tracks[i] == tracks[i - 1]:
                errs.append(f"options {i} and {i + 1} share music track '{tracks[i]}' (music must switch per option)")
    if errs:
        raise ValueError("Choice reel spec problems:\n  - " + "\n  - ".join(errs))


def word_times(text, t0, t1):
    words = [w for w in text.split() if w.strip()]
    if not words:
        return []
    wts = [len(w.strip(".,;:!?")) + 1.4 + (2.5 if w[-1] in ",;:" else 0) + (4.0 if w[-1] in ".!?" else 0) for w in words]
    tot = sum(wts)
    out, cur = [], t0
    for w, wt in zip(words, wts):
        d = (t1 - t0) * wt / tot
        out.append([w, round(cur, 3), round(cur + d * 0.88, 3)])
        cur += d
    return out


def build_timeline(s, vo):
    """vo: list per beat of {'path': wav|None, 'dur': float, 'speech': [s0, s1]} -> timeline dict."""
    beats_raw = []
    t = 0.0
    for i, b in enumerate(s["beats"]):
        v = vo[i]
        sp0, sp1 = v.get("speech", [0.0, v["dur"]])
        speech = max(0.2, sp1 - sp0) if v["dur"] > 0 else 0.0
        dur = LEAD + speech + TAIL
        ws = word_times(b["text"], t + LEAD, t + LEAD + speech)
        beats_raw.append(dict(
            b,
            idx=i,
            start=round(t, 3),
            end=round(t + dur, 3),
            vo_start=round(t + LEAD - sp0, 3),
            vo_trim=[round(sp0, 3), round(min(v["dur"], sp1 + 0.05), 3)],
            vo_path=v.get("path"),
            words=ws,
        ))
        t += dur

    total = round(t + float(s.get("tail", 1.2)), 3)
    if beats_raw:
        beats_raw[-1]["end"] = total

    # Auto sub-cuts so no cut shot runs > 3.6 s (keeps ASL crisp and movement constant)
    shots = []
    for br in beats_raw:
        dur_b = br["end"] - br["start"]
        if br["role"] == "cut" and dur_b > 3.6:
            n_sub = 3 if dur_b > 7.0 else 2
            pts = [br["start"]]
            for si in range(1, n_sub):
                target = br["start"] + dur_b * si / n_sub
                cand = min((w[2] for w in br["words"] if pts[-1] + 1.3 <= w[2] <= br["end"] - 1.3),
                           key=lambda x: abs(x - target), default=target)
                pts.append(round(cand, 3))
            pts.append(br["end"])
            for si in range(n_sub):
                sb = dict(br, start=pts[si], end=pts[si + 1], sub=(si, n_sub))
                if si > 0:
                    sb.pop("card", None)
                if si < n_sub - 1:
                    sb.pop("stamp", None)
                shots.append(sb)
        else:
            shots.append(dict(br, sub=None))

    return dict(
        id=s["id"],
        kind=s["kind"],
        style=s.get("style", "standard"),
        crt=s.get("crt", "standard"),
        fps=int(s.get("fps", 24)),
        size=list(s.get("size", [1080, 1920])),
        total=total,
        beats=beats_raw,
        shots=shots,
    )
