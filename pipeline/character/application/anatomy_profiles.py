import json
import os

_REGISTRY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "registry")
_BASE_ANATOMY_PATH = os.path.join(_REGISTRY_DIR, "base_anatomy.json")


def _load_base():
    with open(_BASE_ANATOMY_PATH) as f:
        return json.load(f)


_DATA = _load_base()
BASE_HUMANOID = _DATA["base"].copy()
GENDER_PRESETS = {k: dict(v) for k, v in _DATA["gender_presets"].items()}
FACE_PRESETS   = {k: dict(v) for k, v in _DATA["face_presets"].items()}
BUILD_PRESETS  = {k: dict(v) for k, v in _DATA["build_presets"].items()}


def resolve_anatomy(gen: dict) -> dict:
    params = BASE_HUMANOID.copy()
    if "head_count" in gen:
        params["head_count"] = gen["head_count"]
    params.update(BUILD_PRESETS.get(gen.get("build", "athletic"), {}))
    params.update(GENDER_PRESETS.get(gen.get("gender", "neutral"), {}))
    params.update(FACE_PRESETS.get(gen.get("face_shape", ""), {}))
    params.update(gen.get("anatomy", {}))
    return params
