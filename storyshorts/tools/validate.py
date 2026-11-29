"""Validate a story timeline's shape before rendering."""
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

schema = Path(__file__).resolve().parents[1] / "schema" / "story.json"
validator = Draft202012Validator(json.loads(schema.read_text(encoding="utf-8")))
for name in sys.argv[1:]:
    validator.validate(json.loads(Path(name).read_text(encoding="utf-8")))
    print(f"Valid: {name}")
