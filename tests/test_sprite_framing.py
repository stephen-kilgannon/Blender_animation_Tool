import ast
import json
import pathlib
from unittest.mock import MagicMock, patch

import pytest

from pipeline.character.domain.sprite_framing import (
    RENDER_RESOLUTION, frame_bounds, sprite_cameras, to_pixel,
)
from pipeline.gp.domain.stroke_spec import StrokeSpec

ROOT = pathlib.Path(__file__).parent.parent


def test_render_resolution_is_square_1024():
    assert RENDER_RESOLUTION == (1024, 1024)


def test_cameras_reproduce_todays_numbers():
    cams = sprite_cameras(0.0, 5.0)
    assert set(cams) == {"front", "side", "quarter", "emotion"}
    front = cams["front"]
    assert front.ortho_scale == 5.0 / 0.97
    assert front.location == (0.0, -6.0, 2.5)
    assert front.rotation == (1.5708, 0.0, 0.0)
    assert cams["side"].location == (6.0, 0.0, 2.5)
    assert cams["side"].rotation == (1.5708, 0.0, 1.5708)
    assert cams["quarter"].location == (4.243, -4.243, 2.5)
    assert cams["quarter"].rotation == (1.5708, 0.0, 0.7854)
    assert {n: c.view for n, c in cams.items()} == {
        "front": "front", "side": "side", "quarter": "quarter", "emotion": "front"}


def test_emotion_camera_frames_the_head():
    emo = sprite_cameras(0.0, 5.0)["emotion"]
    assert emo.center_v == 5.0 - 5.0 * 0.12
    assert emo.ortho_scale == 5.0 * 0.22 / 0.97
    assert emo.location == (0.0, -6.0, 5.0 - 5.0 * 0.12)
    assert emo.rotation == (1.5708, 0.0, 0.0)


def test_cameras_centre_on_an_offset_extent():
    cams = sprite_cameras(-0.5, 6.5)
    assert cams["front"].center_v == 3.0
    assert cams["front"].ortho_scale == 7.0 / 0.97
    assert cams["emotion"].center_v == 6.5 - 7.0 * 0.12


def test_to_pixel_maps_camera_centre_to_image_centre():
    cam = sprite_cameras(0.0, 5.0)["front"]
    assert to_pixel(0.0, cam.center_v, cam) == (512.0, 512.0)


def test_to_pixel_v_up_is_row_up():
    cam = sprite_cameras(0.0, 5.0)["front"]
    _, low = to_pixel(0.0, 1.0, cam)
    _, high = to_pixel(0.0, 4.0, cam)
    assert high < low


def test_to_pixel_u_right_is_column_right_and_spans_the_ortho_scale():
    cam = sprite_cameras(0.0, 5.0)["front"]
    left, _ = to_pixel(-cam.ortho_scale / 2, cam.center_v, cam)
    right, _ = to_pixel(cam.ortho_scale / 2, cam.center_v, cam)
    assert left == pytest.approx(0.0)
    assert right == pytest.approx(1024.0)


def test_frame_bounds_includes_the_stroke_radius():
    specs = [StrokeSpec(points=[(0.0, 0.0, 1.0), (0.0, 0.0, 3.0)], material="m",
                        line_width=20, cyclic=True)]
    assert frame_bounds(specs) == pytest.approx((1.0 - 0.02, 3.0 + 0.02))


def test_frame_bounds_tapers_the_radius_along_an_open_stroke():
    specs = [StrokeSpec(points=[(0.0, 0.0, 1.0), (0.0, 0.0, 3.0)], material="m",
                        line_width=20, cyclic=False, taper=1.0)]
    assert frame_bounds(specs) == pytest.approx((1.0 - 0.01, 3.0 + 0.001))


def test_frame_bounds_rejects_no_strokes():
    with pytest.raises(ValueError):
        frame_bounds([])


def _frame_one_specs(cfg):
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        return ac._draw_engine_looks(MagicMock(), cfg, "registry")


def test_frame_bounds_matches_blender_bound_box():
    fixture = json.loads((ROOT / "tests" / "fixtures" / "bound_box_z.json").read_text(encoding="utf-8"))
    names = sorted(p.stem for p in (ROOT / "registry" / "characters").glob("*.json"))
    assert sorted(fixture["characters"]) == names
    for name, recorded in fixture["characters"].items():
        cfg = json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))
        z_min, z_max = frame_bounds(_frame_one_specs(cfg))
        assert (z_min, z_max) == (recorded["z_min"], recorded["z_max"]), name


def _literals(path):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)}


def test_assemble_and_render_import_the_shared_module():
    render = "pipeline/render/infrastructure/render_batch.py"
    assemble = "pipeline/character/infrastructure/assemble_characters.py"
    assert 1024 not in _literals(render)
    assert 0.97 not in _literals(assemble)
    assert "pipeline.character.domain.sprite_framing" in (ROOT / render).read_text(encoding="utf-8")
    assert "pipeline.character.domain.sprite_framing" in (ROOT / assemble).read_text(encoding="utf-8")
    assert "bound_box" not in (ROOT / assemble).read_text(encoding="utf-8")


def test_sprite_framing_and_envelope_are_pure():
    for path in ("pipeline/character/domain/sprite_framing.py",
                 "pipeline/gp/domain/stroke_envelope.py"):
        tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert not any(m and m.split(".")[0] == "bpy" for m in imported), path


def test_gp_utils_uses_the_shared_envelope():
    from pipeline.gp.domain import stroke_envelope
    from pipeline.gp.infrastructure import gp_utils
    assert gp_utils.envelope is stroke_envelope.envelope
    assert not hasattr(gp_utils, "_envelope")
