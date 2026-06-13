import json, os, pytest

REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")


def test_base_anatomy_has_base_block():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    assert "base" in data
    assert data["base"]["head_count"] == 5.0
    assert data["base"]["torso_hw_s"] == 0.50


def test_base_anatomy_has_gender_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    assert "female" in data["gender_presets"]
    assert "male" in data["gender_presets"]
    assert data["gender_presets"]["female"]["hip_hw"] == 0.68


def test_base_anatomy_has_build_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    for build in ("lean", "athletic", "broad_athletic", "heavy", "average", "stocky"):
        assert build in data["build_presets"], f"missing build: {build}"


def test_base_anatomy_has_face_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    for face in ("oval_sharp", "square_jaw", "round_soft", "narrow_aged", "angular_lean"):
        assert face in data["face_presets"], f"missing face preset: {face}"
