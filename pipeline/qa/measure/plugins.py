from __future__ import annotations
import importlib
import json
import os
from dataclasses import dataclass

NEEDS = frozenset({"landmarks", "face", "regions", "palette", "expressions"})


@dataclass(frozen=True)
class MetricSpec:
    name: str
    version: str
    needs: frozenset
    units: str

    def __post_init__(self):
        unknown = sorted(set(self.needs) - NEEDS)
        if unknown:
            raise ValueError(f"metric {self.name!r} needs {unknown}; valid needs are {sorted(NEEDS)}")


@dataclass
class MeasureContext:
    name: str
    cfg: dict
    vocab: object
    manifest: dict
    annotations: dict
    aligned: dict
    reconstruction: dict
    render_landmarks: dict
    render_labels: dict
    ref_labels: dict
    palette: dict


def _listed(registry_dir: str, filename: str) -> list:
    with open(os.path.join(registry_dir, "measurement", filename), encoding="utf-8") as f:
        entries = json.load(f)
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        raise ValueError(f"measurement/{filename} must be a list of module names")
    return entries


def load_metrics(registry_dir: str = "registry") -> list:
    return [importlib.import_module(m) for m in _listed(registry_dir, "metrics.json")]


def load_aids(registry_dir: str = "registry") -> dict:
    aids = {}
    for entry in _listed(registry_dir, "aids.json"):
        module = importlib.import_module(entry)
        aids[module.NAME] = module
    return aids
