from pipeline.scene.domain.types import Shot, Scene, Layout


def test_shot_dataclass():
    shot = Shot(name="ep01_sh010", duration_frames=120, fps=24, render_profile={}, characters=[])
    assert shot.name == "ep01_sh010"


def test_shot_dataclass_stores_duration():
    shot = Shot(name="ep01_sh010", duration_frames=120, fps=24, render_profile={}, characters=[])
    assert shot.duration_frames == 120


def test_layout_dataclass():
    layout = Layout(name="office", slots=[{"id": "left", "location": [0, 0, 0]}])
    assert layout.name == "office"
    assert len(layout.slots) == 1


def test_scene_dataclass():
    scene = Scene(name="ep01", layout="office", shots=[])
    assert scene.layout == "office"


def test_scene_dataclass_default_shots():
    scene = Scene(name="ep01", layout="office")
    assert scene.shots == []
