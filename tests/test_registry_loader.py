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


def test_materials_json_loads_and_has_gp_skin():
    path = os.path.join(REGISTRY_DIR, "materials.json")
    with open(path) as f:
        mats = json.load(f)
    names = [m["name"] for m in mats]
    assert "GP.Skin" in names
    assert "GP.Suit" in names
    assert "GP.Hair" in names
    skin = next(m for m in mats if m["name"] == "GP.Skin")
    assert skin["show_fill"] is True
    skin_shadow = next(m for m in mats if m["name"] == "GP.Skin.Shadow")
    assert skin_shadow["show_stroke"] is False


def test_hair_styles_json_has_bob_with_mode_procedural():
    path = os.path.join(REGISTRY_DIR, "hair_styles.json")
    with open(path) as f:
        styles = json.load(f)
    assert "bob" in styles
    assert styles["bob"]["mode"] == "procedural"
    assert "cap_top_z" in styles["bob"]
    assert "none" in styles


def test_pose_library_json_has_neutral_a():
    path = os.path.join(REGISTRY_DIR, "pose_library.json")
    with open(path) as f:
        poses = json.load(f)
    assert "neutral_a" in poses
    assert poses["neutral_a"]["weight_shift"] == 0.0
    assert "arm_spread_l" in poses["neutral_a"]


def test_fx_types_json_has_all_used_types():
    path = os.path.join(REGISTRY_DIR, "fx_types.json")
    with open(path) as f:
        fx = json.load(f)
    for name in ("lapel_glow", "screen_glow", "scanning_line", "aura", "cage",
                 "shield", "denied_stamp", "terminal_data"):
        assert name in fx, f"missing fx type: {name}"


def test_accessory_types_json_has_procedural_and_library_entries():
    path = os.path.join(REGISTRY_DIR, "accessory_types.json")
    with open(path) as f:
        acc = json.load(f)
    assert "lapel_pin" in acc
    assert acc["lapel_pin"]["mode"] == "procedural"
    assert "tablet" in acc
    assert acc["tablet"]["mode"] == "library"
    assert "library_object" in acc["tablet"]
    assert "default_scale" in acc["tablet"]
