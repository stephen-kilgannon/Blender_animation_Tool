from __future__ import annotations
import json
import os
import re
from dataclasses import dataclass

from pipeline.qa.measure.schema import validate

FACELESS_SUFFIX = "_faceless"
LAYER_SEP = "@"
CHAIN_SEP = "/"


# A traced shell names no body part or garment file. Its colour role is the region.
_SHELL_REGION = {
    "hair": "hair", "hair.shadow": "hair", "hair.hi": "hair",
    "skin": "skin", "skin.shadow": "skin", "skin.hi": "skin",
    "iris": "eye", "lip": "mouth", "sclera": "eye", "line": "skin", "line.warm": "skin",
    "shirt": "shirt", "shirt.shadow": "shirt",
    "suit": "jacket", "suit.shadow": "jacket",
    "trousers": "trousers", "trousers.shadow": "trousers",
}


def source_matches(pattern: str, source: str) -> bool:
    target = source if "#" in pattern else source.split("#", 1)[0]
    regex = ".*".join(re.escape(piece) for piece in pattern.split("*"))
    return re.fullmatch(regex, target) is not None


def _version(text: str) -> tuple:
    return tuple(int(n) for n in text.split("."))


@dataclass(frozen=True)
class Vocabulary:
    name: str
    version: str
    convention: str
    unit: tuple
    landmarks: dict
    regions: dict
    alignment_sets: dict
    migrations: list

    def visible(self, view: str) -> list:
        return [n for n, lm in self.landmarks.items() if view in lm["views"]]

    def region_for(self, source: str, role: str) -> str | None:
        if source.startswith("shells/"):
            region = _SHELL_REGION.get(role)
            return region if region in self.regions else None
        for region, entry in self.regions.items():
            if "roles" in entry and role not in entry["roles"]:
                continue
            if any(source_matches(g, source) for g in entry["sources"]):
                return region
        return None

    def label_of(self, region: str) -> int:
        names = list(self.regions)
        if region not in names:
            raise KeyError(f"no region {region!r}; valid regions are {names}")
        return names.index(region) + 1


def _read(name: str, registry_dir: str) -> dict:
    path = os.path.join(registry_dir, "measurement", "vocabulary", f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no vocabulary {name!r} at {path}")
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    validate("vocabulary", doc, path, registry_dir)
    if doc["name"] != name:
        raise ValueError(f"{path} names itself {doc['name']!r}")
    return doc


def _chain(name: str, registry_dir: str) -> list:
    docs, seen = [], []
    while name is not None:
        if name in seen:
            raise ValueError(f"vocabulary extends cycle: {' -> '.join(seen + [name])}")
        seen.append(name)
        doc = _read(name, registry_dir)
        docs.append(doc)
        name = doc.get("extends")
    return docs[::-1]


def _merge(landmarks: dict, doc: dict) -> dict:
    retired = {old for m in doc.get("migrations", []) for old in [*m["remove"], *m["rename"]]}
    merged = dict(landmarks)
    for name, entry in doc["landmarks"].items():
        if entry is not None:
            merged[name] = entry
            continue
        if name not in landmarks:
            raise ValueError(f"vocabulary {doc['name']!r} removes {name!r}, which it does not inherit")
        if name not in retired:
            raise ValueError(
                f"vocabulary {doc['name']!r} removes {name!r} without a migration entry "
                f"that removes or renames it"
            )
        del merged[name]
    return merged


def load_vocabulary(name: str, registry_dir: str = "registry") -> Vocabulary:
    landmarks, regions, alignment_sets, unit, layers, migrations = {}, {}, {}, (), [], []
    for doc in _chain(name, registry_dir):
        landmarks = _merge(landmarks, doc)
        regions.update(doc.get("regions", {}))
        alignment_sets.update(doc.get("alignment_sets", {}))
        unit = doc.get("unit", unit)
        layers.append(f"{doc['name']}{LAYER_SEP}{doc['version']}")
        migrations.extend({**m, "layer": doc["name"]} for m in doc.get("migrations", []))
    return Vocabulary(name=name, version=CHAIN_SEP.join(layers), convention=doc["convention"],
                      unit=tuple(unit), landmarks=landmarks, regions=regions,
                      alignment_sets=alignment_sets, migrations=migrations)


def vocabulary_for(cfg: dict, registry_dir: str = "registry") -> Vocabulary:
    archetype = cfg.get("archetype", "humanoid")
    if archetype == "humanoid" and "face" not in cfg:
        return load_vocabulary(archetype + FACELESS_SUFFIX, registry_dir)
    return load_vocabulary(archetype, registry_dir)


def layer_versions(version: str) -> dict:
    out = {}
    for layer in version.split(CHAIN_SEP):
        name, sep, number = layer.partition(LAYER_SEP)
        if not sep:
            raise ValueError(f"vocabulary version {version!r} is not '<layer>@<x.y.z>' joined by '{CHAIN_SEP}'")
        out[name] = _version(number)
    return out


# each layer is versioned on its own, so a parent's rename reaches an annotation made
# against a child whose own version never moved
def migrate_points(points: dict, from_version: str, vocab: Vocabulary) -> dict:
    start, end = layer_versions(from_version), layer_versions(vocab.version)
    if list(start) != list(end):
        raise ValueError(
            f"points made against {from_version} do not share the layers of {vocab.version}"
        )
    newer = [layer for layer in end if start[layer] > end[layer]]
    if newer:
        raise ValueError(
            f"points made against {from_version} are newer than the vocabulary "
            f"({vocab.version}) in layers {newer}"
        )
    out = dict(points)
    for layer in end:
        steps = [m for m in vocab.migrations if m["layer"] == layer]
        for m in sorted(steps, key=lambda m: _version(m["version"])):
            if start[layer] < _version(m["version"]) <= end[layer]:
                out = {m["rename"].get(k, k): v for k, v in out.items() if k not in m["remove"]}
    unknown = sorted(k for k in out if k not in vocab.landmarks)
    if unknown:
        raise ValueError(
            f"points {unknown} are not landmarks of {vocab.name} {vocab.version}"
        )
    return out
