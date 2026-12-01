"""Spec validation and loading for stick-stories."""
from __future__ import annotations

import json
from pathlib import Path

BUILTIN_PRESETS = (
    "surface_entry",
    "shaft_descent",
    "tent_camp",
    "desk_log",
    "cutaway_cave",
    "clock_drift",
    "isolation_sleep",
    "rescue_beam",
)


def schema_path() -> Path:
    return Path(__file__).resolve().parents[2] / "schema" / "stickstory.schema.json"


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

    for req in ("id", "title", "panels"):
        if req not in data:
            raise ValueError(f"{label}: missing required field '{req}'")

    ids = set()
    for p in data["panels"]:
        pid = p.get("id")
        if pid in ids:
            raise ValueError(f"{label}: duplicate panel id '{pid}'")
        ids.add(pid)
        preset = p.get("scene", {}).get("preset")
        if preset not in BUILTIN_PRESETS:
            raise ValueError(f"{label}: unknown scene preset '{preset}'")

    music = data.get("music")
    if music is not None and not music.get("credit"):
        raise ValueError(f"{label}: music hook requires a non-empty 'credit' string")
