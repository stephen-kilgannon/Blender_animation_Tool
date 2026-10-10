import json, os

REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")
SCENES_DIR   = os.path.join(REGISTRY_DIR, "scenes")
RENDER_DIR   = os.path.join(REGISTRY_DIR, "render")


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
