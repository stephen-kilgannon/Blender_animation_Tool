from __future__ import annotations
import json
import math
import os
from dataclasses import dataclass

from pipeline.draw.constants import EMOTIONS
from pipeline.draw.projection import VIEW_AZIMUTH
from pipeline.qa.measure.schema import validate

MANIFEST_FILE = "references.json"
# the engine's side and quarter renders point the nose toward -u; pinned against geometry in the tests
RENDER_FACING = "left"
AZIMUTH = {**VIEW_AZIMUTH, "back": math.pi}


@dataclass(frozen=True)
class Unit:
    image: str
    panel: str | None
    view: object
    kind: str
    look: str
    emotion: str | None
    projection: str
    facing: str | None
    align: str
    box: tuple | None


def nearest_view(view) -> str:
    if isinstance(view, str):
        if view not in AZIMUTH:
            raise ValueError(f"unknown view {view!r}; valid views are {sorted(AZIMUTH)}")
        return view
    folded = abs((view["angle"] + 180.0) % 360.0 - 180.0)
    return min(AZIMUTH, key=lambda name: abs(math.radians(folded) - AZIMUTH[name]))


def _registry_looks(name: str, registry_dir: str) -> list:
    with open(os.path.join(registry_dir, "characters", f"{name}.json"), encoding="utf-8") as f:
        return list(json.load(f)["looks"])


def validate_manifest(doc: dict, name: str, registry_dir: str = "registry") -> None:
    label = f"{name}/{MANIFEST_FILE}"
    validate("reference_manifest", doc, label, registry_dir)
    if doc["character"] != name:
        raise ValueError(f"{label} declares character {doc['character']!r}, not {name!r}")
    looks = _registry_looks(name, registry_dir)
    files = [image["file"] for image in doc["images"]]
    if len(set(files)) != len(files):
        raise ValueError(f"{label} lists a file twice: {files}")
    for image in doc["images"]:
        if image["look"] not in looks:
            raise ValueError(f"{label}: {image['file']} look {image['look']!r} is not one of {looks}")
        ids = [panel["id"] for panel in image.get("panels", [])]
        if len(set(ids)) != len(ids):
            raise ValueError(f"{label}: {image['file']} repeats a panel id: {ids}")
        for panel in image.get("panels", []):
            x0, y0, x1, y1 = panel["box"]
            if not (x0 < x1 and y0 < y1):
                raise ValueError(f"{label}: {image['file']} panel {panel['id']} box {panel['box']} is empty")
            if "emotion" in panel and panel["emotion"] not in EMOTIONS:
                raise ValueError(f"{label}: {image['file']} panel {panel['id']} emotion "
                                 f"{panel['emotion']!r} is not one of {list(EMOTIONS)}")


def load_manifest(name: str, characters_dir: str = "characters", registry_dir: str = "registry") -> dict:
    folder = os.path.join(characters_dir, name)
    with open(os.path.join(folder, MANIFEST_FILE), encoding="utf-8") as f:
        doc = json.load(f)
    validate_manifest(doc, name, registry_dir)
    for image in doc["images"]:
        path = os.path.join(folder, image["file"])
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{name}/{MANIFEST_FILE} lists {image['file']}, which is not in {folder}")
    return doc


def measurement_units(manifest: dict) -> list:
    units = []
    for image in manifest["images"]:
        shared = dict(image=image["file"], kind=image["kind"], look=image["look"],
                      projection=image["projection"])
        if "panels" not in image:
            units.append(Unit(panel=None, view=image["view"], emotion=None, facing=image.get("facing"),
                              align=image["align"], box=None, **shared))
            continue
        for panel in image["panels"]:
            units.append(Unit(panel=panel["id"], view=panel["view"], emotion=panel.get("emotion"),
                              facing=panel.get("facing"), align=panel["align"], box=tuple(panel["box"]),
                              **shared))
    return units
