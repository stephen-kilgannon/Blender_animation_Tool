import json, os, pytest

REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")
SCENES_DIR   = os.path.join(REGISTRY_DIR, "scenes")
RENDER_DIR   = os.path.join(REGISTRY_DIR, "render")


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


from pipeline.character.infrastructure.registry_loader import Registry

REG = Registry(REGISTRY_DIR)


def test_registry_loads_all_files():
    reg = Registry(REGISTRY_DIR)
    assert isinstance(reg.base_anatomy, dict)
    assert isinstance(reg.materials, list)
    assert isinstance(reg.hair_styles, dict)
    assert isinstance(reg.pose_library, dict)
    assert isinstance(reg.accessory_types, dict)
    assert isinstance(reg.fx_types, dict)


def test_resolve_anatomy_applies_build_preset():
    cfg = {"anatomy": {"build": "lean", "gender": "male", "head_count": 6.5}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["head_count"] == 6.5
    base_torso = REG.base_anatomy["base"]["torso_hw_s"]
    assert anatomy["torso_hw_s"] < base_torso  # lean shrinks torso_hw_s


def test_resolve_anatomy_gender_female_widens_hips():
    cfg = {"anatomy": {"build": "athletic", "gender": "female"}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["hip_hw"] == 0.68
    assert anatomy["waist_pinch"] == 0.80


def test_resolve_anatomy_per_char_override_wins():
    cfg = {"anatomy": {"build": "athletic", "gender": "female", "torso_hw_s": 0.42}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["torso_hw_s"] == 0.42


def test_resolve_anatomy_face_preset_sets_brow_weight():
    cfg = {"anatomy": {"build": "athletic", "gender": "female"},
           "face": {"preset": "oval_sharp", "scale": 1.15}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["brow_weight"] == 35  # oval_sharp preset
    assert anatomy["jaw_taper"] == 0.68


def test_resolve_anatomy_face_inline_override_wins():
    cfg = {"anatomy": {"build": "athletic"},
           "face": {"preset": "oval_sharp", "brow_weight": 40}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["brow_weight"] == 40  # override beats preset


def test_resolve_anatomy_old_gen_schema_still_works():
    cfg = {"gen": {"head_count": 6.8, "build": "athletic", "gender": "female",
                   "face_shape": "oval_sharp"}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["head_count"] == 6.8
    assert anatomy["hip_hw"] == 0.68  # female preset applied


def test_resolve_pose_preset():
    cfg = {"pose": {"preset": "neutral_a"}}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.0
    assert "arm_spread_l" in pose


def test_resolve_pose_override_wins():
    cfg = {"pose": {"preset": "neutral_a", "weight_shift": 0.3, "head_tilt": 0.1}}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.3
    assert pose["head_tilt"] == 0.1


def test_resolve_pose_missing_pose_block_gives_neutral_a():
    cfg = {}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.0


def test_resolve_anatomy_gender_male_does_not_override_torso_hw_s():
    reg = Registry(REGISTRY_DIR)
    cfg = {"anatomy": {"build": "lean", "gender": "male"}}
    anatomy = reg.resolve_anatomy(cfg)
    lean_torso = reg.base_anatomy["build_presets"]["lean"]["torso_hw_s"]
    assert anatomy["torso_hw_s"] == lean_torso, (
        "male gender preset must not override build preset torso_hw_s"
    )


def test_registry_shots_json_loads():
    path = os.path.join(SCENES_DIR, "shots.json")
    with open(path) as f:
        data = json.load(f)
    assert isinstance(data, dict)
    assert len(data) > 0


def test_registry_layouts_json_loads():
    path = os.path.join(SCENES_DIR, "layouts.json")
    with open(path) as f:
        data = json.load(f)
    assert isinstance(data, dict)


def test_registry_render_profiles_json_loads():
    path = os.path.join(RENDER_DIR, "render_profiles.json")
    with open(path) as f:
        data = json.load(f)
    assert isinstance(data, dict)


def test_registry_animations_json_loads():
    path = os.path.join(SCENES_DIR, "animations.json")
    with open(path) as f:
        data = json.load(f)
    assert isinstance(data, dict)
