import pathlib
from unittest.mock import MagicMock, call, patch

import pytest

from pipeline.character.domain.look_frames import LOOK_FRAME_STRIDE, VIEW_FRAMES, look_frame

ROOT = pathlib.Path(__file__).parent.parent


def test_the_first_look_keeps_the_established_view_frames():
    assert [look_frame(0, v) for v in ("front", "side", "quarter")] == [1, 10, 20]


def test_the_second_look_keeps_the_established_offset_of_thirty():
    assert [look_frame(1, v) for v in ("front", "side", "quarter")] == [31, 40, 50]


def test_frames_never_collide_across_looks_and_views():
    frames = [look_frame(i, v) for i in range(4) for v in VIEW_FRAMES]
    assert len(frames) == len(set(frames))


def test_the_stride_clears_every_view_frame():
    assert LOOK_FRAME_STRIDE > max(VIEW_FRAMES.values())


def test_an_unknown_view_raises_and_names_the_valid_ones():
    with pytest.raises(KeyError) as exc:
        look_frame(0, "top")
    assert "top" in str(exc.value) and "front" in str(exc.value)


@pytest.mark.parametrize("module", [
    "pipeline/character/infrastructure/assemble_characters.py",
    "pipeline/render/infrastructure/render_batch.py",
])
def test_no_build_module_names_a_look(module):
    src = (ROOT / module).read_text(encoding="utf-8")
    for name in ('"office"', '"field"', '"default"'):
        assert name not in src, f"{module} hardcodes the look {name}"


def test_render_batch_derives_frames_from_look_order_not_names():
    import pipeline.render.infrastructure.render_batch as rb
    with patch("pipeline.render.infrastructure.render_batch.bpy") as mock_bpy, \
         patch("pipeline.render.infrastructure.render_batch._set_render_settings"), \
         patch("pipeline.render.infrastructure.render_batch.render_pass") as mock_pass, \
         patch("os.makedirs"):
        scene = MagicMock()
        mock_bpy.context.scene = scene
        mock_bpy.data.objects.__iter__ = MagicMock(return_value=iter([]))
        mock_bpy.data.objects.get.return_value = None
        rb.render_character("x", "x.blend",
                            cfg={"looks": {"alpha": {"pieces": []}, "beta": {"pieces": []}}})
    frames = [c.args[0] for c in scene.frame_set.call_args_list]
    assert frames[:6] == [1, 10, 20, 1, 10, 20]
    assert frames[6:12] == [31, 40, 50, 31, 40, 50]
    outputs = [c.args[2] for c in mock_pass.call_args_list]
    assert any(o.endswith("turnaround_beta_front.png") for o in outputs)
