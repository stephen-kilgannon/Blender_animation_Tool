from __future__ import annotations
import glob
import json
import os

SCHEMA_NAMES = ("character", "anatomy", "wardrobe", "bodypart", "feature", "screen")

_DIRS = (("anatomy", "anatomy"), ("wardrobe", "wardrobe"), ("bodyparts", "bodypart"),
         ("features", "feature"), ("screens", "screen"))


def load_schema(name: str, registry_dir: str = "registry") -> dict:
    if name not in SCHEMA_NAMES:
        raise ValueError(f"unknown schema {name!r}; valid schemas are {list(SCHEMA_NAMES)}")
    path = os.path.join(registry_dir, "schemas", f"{name}.schema.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(name: str, doc: dict, label: str,
             registry_dir: str = "registry") -> None:
    validate_against(load_schema(name, registry_dir), name, doc, label)


def validate_against(schema: dict, name: str, doc: dict, label: str) -> None:
    import jsonschema

    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [
            f"  {'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
            f" (rule {'/'.join(str(p) for p in e.absolute_schema_path)})"
            for e in errors
        ]
        raise ValueError(f"{label} failed {name} schema validation:\n" + "\n".join(lines))


def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_registry(registry_dir: str = "registry") -> None:
    for directory, schema in _DIRS:
        for path in sorted(glob.glob(os.path.join(registry_dir, directory, "*.json"))):
            validate(schema, _load(path), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "bodyparts", "*", "*.json"))):
        validate("bodypart", _load(path), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "features", "*", "*.json"))):
        validate("feature", _load(path), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "characters", "*.json"))):
        validate("character", _load(path), path, registry_dir)
