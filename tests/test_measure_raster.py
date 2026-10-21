import ast
import json
import pathlib

import numpy as np
import pytest

from pipeline.character.domain.sprite_framing import (
    RENDER_RESOLUTION, frame_bounds, framing_specs, sprite_cameras, to_pixel,
)
from pipeline.draw.landmarks import build_landmarks
from pipeline.draw.types import Path, Vec3
from pipeline.gp.domain.stroke_spec import StrokeSpec
from pipeline.qa.measure.raster import (
    drawn_paths, landmark_pixels, paint, rasterise, render_frame, stroke_radius_px,
)
from pipeline.qa.measure.vocabulary import vocabulary_for

ROOT = pathlib.Path(__file__).parent.parent
# a 9.9328-unit figure frames at ortho 10.24, so one world unit is 100 pixels
CAM = sprite_cameras(0.0, 0.97 * 10.24)["front"]


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _drawn(role, corners, closed=True, line_width=10):
    points = [(u, 0.0, CAM.center_v + v) for u, v in corners]
    path = Path(points=tuple(Vec3(*p) for p in points), closed=closed, role=role,
                weight="edge", layer_hint="body", depth=0.0)
    spec = StrokeSpec(points=points, material=role, line_width=line_width, cyclic=closed,
                      layer="body_base", taper=0.0)
    return path, spec


def _square(role, u0, v0, u1, v1, **kw):
    return _drawn(role, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], **kw)


def test_a_closed_square_path_fills_its_pixels():
    out = paint([_square("iris", -1.0, -1.0, 1.0, 1.0)], [3], "front", CAM)
    assert out.shape == RENDER_RESOLUTION[::-1]
    assert out.dtype == np.uint8
    assert (out[412:612, 412:612] == 3).all()
    assert (out > 0).sum() == 200 * 200


def test_a_later_path_covers_an_earlier_one():
    out = paint([_square("iris", -1.0, -1.0, 1.0, 1.0), _square("iris", 0.0, 0.0, 2.0, 2.0)],
                [1, 2], "front", CAM)
    assert (out[412:512, 512:612] == 2).all()
    assert (out[512:612, 412:512] == 1).all()


def test_line_roles_draw_only_their_stroke():
    line = _drawn("line", [(-1.0, 0.0), (1.0, 0.0)], closed=False, line_width=50)
    out = paint([line], [1], "front", CAM)
    assert (out[:, 512] > 0).sum() == 2 * 5
    ring = paint([_square("line", -1.0, -1.0, 1.0, 1.0, line_width=50)], [1], "front", CAM)
    assert ring[512, 512] == 0
    assert ring[512, 412] == 1


def test_an_outlined_fill_paints_its_stroke_beyond_the_fill():
    out = paint([_square("skin", -1.0, -1.0, 1.0, 1.0, line_width=50)], [1], "front", CAM)
    assert (out[512, :] > 0).sum() == 200 + 2 * 5


def test_labels_follow_the_vocabulary_regions():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg)
    out = rasterise(cfg, "office", "front", vocab)
    drawn = set(np.unique(out)) - {0}
    assert drawn <= {vocab.label_of(r) for r in vocab.regions}
    assert {vocab.label_of("skin"), vocab.label_of("jacket")} <= drawn


def test_render_frame_is_the_camera_blender_uses():
    cfg = _cfg("sasha")
    cams = sprite_cameras(*frame_bounds(framing_specs(cfg)))
    assert render_frame(cfg, "field", "side") == cams["side"]


def test_emotion_frame_uses_the_emotion_camera():
    cfg = _cfg("sasha")
    cams = sprite_cameras(*frame_bounds(framing_specs(cfg)))
    assert render_frame(cfg, "office", "front", emotion="Happy") == cams["emotion"]
    vocab = vocabulary_for(cfg)
    face = rasterise(cfg, "office", "front", vocab, emotion="Happy")
    body = rasterise(cfg, "office", "front", vocab)
    eye = vocab.label_of("eye")
    assert (face == eye).sum() > 10 * (body == eye).sum()


def test_emotion_frames_draw_only_the_first_looks_front():
    cfg = _cfg("sasha")
    with pytest.raises(ValueError, match="first look"):
        render_frame(cfg, "field", "front", emotion="Happy")
    with pytest.raises(ValueError, match="first look"):
        drawn_paths(cfg, "office", "side", emotion="Happy")


def test_drawn_paths_are_layer_major_with_the_face_after_the_body():
    from pipeline.draw.constants import LAYER_STACK
    drawn = drawn_paths(_cfg("sasha"), "office", "front")
    layers = [LAYER_STACK.index(spec.layer) for _, spec in drawn]
    assert layers == sorted(layers)
    assert any(p.layer_hint == "face" for p, _ in drawn)


def test_rasterise_is_deterministic():
    cfg = _cfg("steve")
    vocab = vocabulary_for(cfg)
    first = rasterise(cfg, "default", "quarter", vocab)
    assert np.array_equal(first, rasterise(cfg, "default", "quarter", vocab))


def test_stroke_radius_px_is_the_line_width_in_render_pixels():
    from pipeline.character.domain.sprite_framing import figure_height
    from pipeline.draw.compositor import line_width_for
    cfg = _cfg("sasha")
    cam = render_frame(cfg, "office", "front")
    path, _ = drawn_paths(cfg, "office", "front")[0]
    width = line_width_for(path.weight, cfg["style"], figure_height(cfg))
    assert stroke_radius_px(path, cfg, cam) == pytest.approx(
        width / 1000.0 * RENDER_RESOLUTION[0] / cam.ortho_scale)


def test_landmark_pixels_project_build_landmarks_through_the_render_frame():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg)
    cam = render_frame(cfg, "office", "front", emotion="Neutral")
    world = build_landmarks(cfg, "office", "front", vocab.landmarks, emotion="Neutral")
    pixels = landmark_pixels(cfg, "office", "front", vocab, emotion="Neutral")
    assert set(pixels) == set(world)
    for name, (u, v) in world.items():
        assert pixels[name] == to_pixel(u, v, cam)


def test_the_rasteriser_imports_no_bpy():
    tree = ast.parse((ROOT / "pipeline" / "qa" / "measure" / "raster.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert "pipeline.draw.adapter" not in imported
    assert not any(m and m.split(".")[0] == "bpy" for m in imported)


def test_an_emotion_of_a_character_without_emotions_raises():
    from pipeline.character.domain.sprite_framing import frame_passes
    cfg = _cfg("steve")
    with pytest.raises(ValueError, match="no 'emotions' block"):
        frame_passes(cfg, "default", "front", emotion="Happy")
    with pytest.raises(ValueError, match="no 'emotions' block"):
        render_frame(cfg, "default", "front", emotion="Happy")


def test_rasterise_refuses_more_regions_than_uint8_labels_hold():
    from dataclasses import replace
    cfg = _cfg("steve")
    vocab = vocabulary_for(cfg)
    wide = replace(vocab, regions={f"r{i}": {"sources": ["*"]} for i in range(256)})
    with pytest.raises(ValueError, match="at most 255"):
        rasterise(cfg, "default", "front", wide)
