from __future__ import annotations
import json
import os

from pipeline.draw.schema import validate_against

SCHEMA_NAMES = ("vocabulary", "reference_manifest", "annotation", "measure_result", "fit_keys")


def load_schema(name: str, registry_dir: str = "registry") -> dict:
    if name not in SCHEMA_NAMES:
        raise ValueError(f"unknown schema {name!r}; valid schemas are {list(SCHEMA_NAMES)}")
    path = os.path.join(registry_dir, "schemas", f"{name}.schema.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(name: str, doc: dict, label: str, registry_dir: str = "registry") -> None:
    validate_against(load_schema(name, registry_dir), name, doc, label)
