from __future__ import annotations
import hashlib
import json
import os

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.engine import NO_STYLE, bodypart_style
from pipeline.draw.face import feature_file, feature_style
from pipeline.qa.measure.vocabulary import layer_versions, vocabulary_for

VOCABULARY_DIR = "measurement/vocabulary"
FACE_ARCHETYPE = "humanoid"


def _piece_names(cfg: dict) -> set:
    names = set()
    for look in cfg.get("looks", {}).values():
        for entry in look.get("pieces", []):
            names.add(entry if isinstance(entry, str) else entry["type"])
    return names


def reached_files(cfg: dict, name: str, registry_dir: str = "registry") -> list:
    archetype = cfg.get("archetype", "humanoid")
    anatomy = load_anatomy(archetype, registry_dir)
    files = {f"characters/{name}.json", f"anatomy/{archetype}.json"}
    for part in anatomy["bodyparts"]:
        style = bodypart_style(cfg, part)
        if style == NO_STYLE:
            continue
        files.add(f"bodyparts/{part}.json" if style is None else f"bodyparts/{part}/{style}.json")
    # build_face_paths reads the humanoid feature list whatever the archetype, and only runs given a face
    if "face" in cfg:
        files.add(f"anatomy/{FACE_ARCHETYPE}.json")
        for feature in load_anatomy(FACE_ARCHETYPE, registry_dir)["features"]:
            files.add(feature_file(feature, feature_style(cfg["face"], feature)))
    files.update(f"wardrobe/{piece}.json" for piece in _piece_names(cfg))
    files.update(f"{VOCABULARY_DIR}/{layer}.json"
                 for layer in layer_versions(vocabulary_for(cfg, registry_dir).version))
    return sorted(files)


def registry_hash(cfg: dict, name: str, registry_dir: str = "registry") -> str:
    digest = hashlib.sha256()
    for rel in reached_files(cfg, name, registry_dir):
        with open(os.path.join(registry_dir, rel), "rb") as f:
            digest.update(rel.encode("utf-8") + b"\0" + f.read())
    return digest.hexdigest()


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def _unescape(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def numeric_keys(doc: dict) -> list:
    out = []

    def walk(node, pointer):
        if isinstance(node, bool):
            return
        if isinstance(node, (int, float)):
            out.append(pointer)
        elif isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{pointer}/{_escape(key)}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{pointer}/{index}")

    walk(doc, "")
    return out


def _split(key_path: str) -> tuple:
    rel, sep, pointer = key_path.partition(":")
    if not sep or not pointer.startswith("/"):
        raise ValueError(f"key path {key_path!r} is not '<registry-relative file>:<JSON Pointer>'")
    return rel, [_unescape(t) for t in pointer[1:].split("/")]


def _index(node, token: str):
    return int(token) if isinstance(node, list) else token


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def get_key(registry_dir: str, key_path: str) -> float:
    rel, tokens = _split(key_path)
    with open(os.path.join(registry_dir, rel), encoding="utf-8") as f:
        node = json.load(f)
    for token in tokens:
        node = node[_index(node, token)]
    if not _is_number(node):
        raise ValueError(f"{key_path} is not a number")
    return node


def set_key(registry_dir: str, key_path: str, value: float) -> None:
    rel, tokens = _split(key_path)
    path = os.path.join(registry_dir, rel)
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    node = doc
    for token in tokens[:-1]:
        node = node[_index(node, token)]
    last = _index(node, tokens[-1])
    if not _is_number(node[last]):
        raise ValueError(f"{key_path} is not a number")
    node[last] = value
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
        f.write("\n")
