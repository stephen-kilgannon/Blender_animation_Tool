from __future__ import annotations
import hashlib
import json
import os

import numpy as np
from PIL import Image

from pipeline.qa.measure.manifest import nearest_view
from pipeline.qa.measure.schema import validate
from pipeline.qa.measure.vocabulary import load_vocabulary, migrate_points


HEAD_GROUPS = ("face", "head")
MAX_LABEL = 255


class StaleAnnotation(ValueError):
    pass


def image_path(path: str, ann: dict, characters_dir: str = "characters") -> str:
    character = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    return os.path.join(characters_dir, character, ann["image"])


def file_sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_annotation(path: str, characters_dir: str = "characters", registry_dir: str = "registry") -> dict:
    with open(path, encoding="utf-8") as f:
        ann = json.load(f)
    validate("annotation", ann, path, registry_dir)
    both = sorted(set(ann["points"]) & set(ann["not_visible"]))
    if both:
        raise ValueError(f"{path} lists {both} in both points and not_visible")
    image = image_path(path, ann, characters_dir)
    if not os.path.isfile(image):
        raise FileNotFoundError(f"{path} annotates {ann['image']}, which is not at {image}")
    if file_sha256(image) != ann["sha256"]:
        raise StaleAnnotation(f"{path} was made against a different {ann['image']}; the image changed")
    vocab = load_vocabulary(ann["vocabulary"]["name"], registry_dir)
    return _migrated(ann, vocab)


def _migrated(ann: dict, vocab) -> dict:
    version = ann["vocabulary"]["version"]
    points = migrate_points(ann["points"], version, vocab)
    hidden = list(migrate_points({n: None for n in ann["not_visible"]}, version, vocab))
    return {**ann, "points": points, "not_visible": hidden,
            "vocabulary": {"name": vocab.name, "version": vocab.version}}


def checked_points(ann: dict) -> dict:
    return {name: (float(p["xy"][0]), float(p["xy"][1]))
            for name, p in ann["points"].items() if p["checked_by"]}


def missing_landmarks(ann: dict, unit, vocab) -> list:
    have = set(checked_points(ann)) | set(ann["not_visible"])
    needed = vocab.visible(nearest_view(unit.view))
    if unit.align == "head":
        needed = [n for n in needed if vocab.landmarks[n]["group"] in HEAD_GROUPS]
    return [n for n in needed if n not in have]


def load_region_labels(ann: dict, path: str, registry_dir: str = "registry") -> np.ndarray:
    if ann["regions"] is None:
        raise ValueError(f"{path} has no regions")
    vocab = load_vocabulary(ann["vocabulary"]["name"], registry_dir)
    file = os.path.join(os.path.dirname(os.path.abspath(path)), ann["regions"]["file"])
    with Image.open(file) as raw:
        raw.load()
        if raw.mode not in ("L", "P"):
            raise ValueError(f"{file} is mode {raw.mode}; a region label image is single-channel")
        values = np.array(raw)
    w, h = ann["size"]
    if values.shape != (h, w):
        raise ValueError(f"{file} is {values.shape[1]}x{values.shape[0]}, the image is {w}x{h}")
    table = np.zeros(256, dtype=np.uint8)
    for value, region in ann["regions"]["labels"].items():
        if int(value) > MAX_LABEL:
            raise ValueError(f"{path} labels region {region!r} with {value}; label values stop at {MAX_LABEL}")
        table[int(value)] = vocab.label_of(region)
    unknown = sorted(int(v) for v in np.unique(values) if v and str(int(v)) not in ann["regions"]["labels"])
    if unknown:
        raise ValueError(f"{file} paints values {unknown} that regions.labels does not name")
    return table[values]


def save_annotation(path: str, ann: dict) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ann, f, indent=2, sort_keys=True)
        f.write("\n")
