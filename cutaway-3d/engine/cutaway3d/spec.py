"""Spec loading and validation for cutaway-3d."""
from __future__ import annotations

import json
import re
from pathlib import Path

EXPECTED_ROLES = ["HOOK", "BREAK", "FIX", "PROOF", "NAME", "NEED", "ESCALATE", "CLIFF"]
BUILTIN_KITS = ("shed", "haystack", "treehouse")
BUILTIN_CASTS = ("soldier", "bear", "zombie")


def schema_path() -> Path:
    return Path(__file__).resolve().parents[2] / "schema" / "cutaway.schema.json"


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower())


def load_spec(path: str | Path) -> dict:
    p = Path(path).resolve()
    data = json.loads(p.read_text(encoding="utf-8"))
    validate_spec(data, source=p)
    data["_spec_path"] = str(p)
    return data


def validate_spec(data: dict, source: Path | None = None) -> None:
    label = str(source) if source else data.get("id", "<spec>")
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads(schema_path().read_text(encoding="utf-8"))
        errs = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
        if errs:
            msg = "; ".join(f"{'.'.join(str(x) for x in e.path) or '<root>'}: {e.message}" for e in errs[:5])
            raise ValueError(f"{label}: schema error: {msg}")
    except ImportError:
        pass

    for req in ("id", "title", "kit", "cast", "beats"):
        if req not in data:
            raise ValueError(f"{label}: missing required field '{req}'")
    if data["kit"] not in BUILTIN_KITS:
        raise ValueError(f"{label}: kit must be one of {BUILTIN_KITS}")
    if data["cast"] not in BUILTIN_CASTS:
        raise ValueError(f"{label}: cast must be one of {BUILTIN_CASTS}")

    beats = data["beats"]
    if len(beats) != 8:
        raise ValueError(f"{label}: beats must contain the 8 turn-chain sentences ({EXPECTED_ROLES})")
    roles = [b.get("role") for b in beats]
    if roles != EXPECTED_ROLES:
        raise ValueError(f"{label}: beat roles must match {EXPECTED_ROLES}, got {roles}")

    for b in beats:
        txt = b.get("text", "").strip()
        if not txt or txt[-1] not in ".!?":
            raise ValueError(f"{label}: beat {b.get('role')} must end with '.', '!' or '?': {txt!r}")

    words_norm = {_norm(w) for b in beats for w in b["text"].split()}
    for item in data.get("parts", []):
        cw = _norm(item["word"])
        matched = any(w == cw or (len(cw) >= 4 and w.startswith(cw)) for w in words_norm)
        if not matched:
            raise ValueError(f"{label}: part cue word '{item['word']}' does not appear in narration")

    music = data.get("music")
    if music is not None and not music.get("credit"):
        raise ValueError(f"{label}: music hook requires a non-empty 'credit' string")
