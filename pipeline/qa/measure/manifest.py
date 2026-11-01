from __future__ import annotations
import json
import math
import os
from dataclasses import dataclass

from pipeline.draw.constants import EMOTIONS
from pipeline.draw.projection import VIEW_AZIMUTH
from pipeline.qa.measure.schema import validate
from pipeline.qa.measure.vocabulary import vocabulary_for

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
    posed: tuple = ()


def nearest_view(view) -> str:
    if isinstance(view, str):
        if view not in AZIMUTH:
            raise ValueError(f"unknown view {view!r}; valid views are {sorted(AZIMUTH)}")
        return view
    folded = abs((view["angle"] + 180.0) % 360.0 - 180.0)
    return min(AZIMUTH, key=lambda name: abs(math.radians(folded) - AZIMUTH[name]))


def _registry_cfg(name: str, registry_dir: str) -> dict:
    with open(os.path.join(registry_dir, "characters", f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def _check_posed(label: str, doc: dict, cfg: dict, registry_dir: str) -> None:
    misplaced = [image["file"] for image in doc["images"] if "panels" in image and image.get("posed")]
    if misplaced:
        raise ValueError(f"{label}: {misplaced} declare posed landmarks on a panelled image; "
                         f"declare them on each panel")
    posed =[(unit, name) for unit in measurement_units(doc) for name in unit.posed]
    if not posed:
        return
    known = vocabulary_for(cfg, registry_dir).landmarks
    unknown = sorted({f"{unit.image}#{unit.panel}: {name}" if unit.panel else f"{unit.image}: {name}"
                      for unit, name in posed if name not in known})
    if unknown:
        raise ValueError(f"{label} declares posed landmarks the vocabulary lacks: {unknown}")


def validate_manifest(doc: dict, name: str, registry_dir: str = "registry") -> None:
    label = f"{name}/{MANIFEST_FILE}"
    validate("reference_manifest", doc, label, registry_dir)
    if doc["character"] != name:
        raise ValueError(f"{label} declares character {doc['character']!r}, not {name!r}")
    cfg = _registry_cfg(name, registry_dir)
    looks = list(cfg["looks"])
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
    _check_posed(label, doc, cfg, registry_dir)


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
                              align=image["align"], box=None, posed=tuple(image.get("posed", ())), **shared))
            continue
        for panel in image["panels"]:
            units.append(Unit(panel=panel["id"], view=panel["view"], emotion=panel.get("emotion"),
                              facing=panel.get("facing"), align=panel["align"], box=tuple(panel["box"]),
                              posed=tuple(panel.get("posed", ())), **shared))
    return units
