import json, os

REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")
SCENES_DIR   = os.path.join(REGISTRY_DIR, "scenes")
RENDER_DIR   = os.path.join(REGISTRY_DIR, "render")


# ── materials (pipeline config — slot structure, lives at registry root) ──────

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


# ── Registry (thin passthrough — reads directly from character cfg) ───────────

from pipeline.character.infrastructure.registry_loader import Registry

REG = Registry()


def test_registry_resolve_anatomy_returns_anatomy_block():
    cfg = {"anatomy": {"head_count": 6.8, "hip_hw": 0.72, "torso_hw_s": 0.5}}
    result = REG.resolve_anatomy(cfg)
    assert result["head_count"] == 6.8
    assert result["hip_hw"] == 0.72
    assert result["torso_hw_s"] == 0.5


def test_registry_resolve_anatomy_empty_returns_empty():
    assert REG.resolve_anatomy({}) == {}


def test_registry_resolve_pose_returns_pose_block():
    cfg = {"pose": {"weight_shift": 0.08, "arm_spread_l": 0.18}}
    result = REG.resolve_pose(cfg)
    assert result["weight_shift"] == 0.08
    assert result["arm_spread_l"] == 0.18


def test_registry_resolve_pose_empty_returns_empty():
    assert REG.resolve_pose({}) == {}


# ── scenes and render domain files ───────────────────────────────────────────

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
