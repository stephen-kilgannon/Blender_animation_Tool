import pytest
from unittest.mock import patch, MagicMock, call

import pytest
from pipeline.character.infrastructure.assemble_characters import (
    get_output_path,
)


@pytest.fixture(autouse=True)
def _flat_background():
    with patch("pipeline.character.infrastructure.assemble_characters.set_flat_background"):
        yield


def test_get_output_path():
    path = get_output_path("sasha", base_dir="characters")
    assert path == "characters/sasha/sasha.blend"


def test_assemble_validates_schema_on_entry():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {"head_count": 6.8},  # many missing fields
        "costumes": {},
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"):
        with pytest.raises(ValueError, match="(?s)sasha.*anatomy"):
            assemble_character("sasha", cfg, "characters")


def test_add_gp_effects_adds_glow():
    from pipeline.character.infrastructure.assemble_characters import _add_gp_effects
    mock_obj = MagicMock()
    added_types = []

    def tracking_new(name, type):
        added_types.append(type)
        return MagicMock()

    mock_obj.shader_effects.new.side_effect = tracking_new
    _add_gp_effects(mock_obj)
    assert "FX_GLOW" in added_types
    assert added_types.count("FX_RIM") == 0


def _column(z_min, z_max):
    from pipeline.gp.domain.stroke_spec import StrokeSpec
    return [StrokeSpec(points=[(0.0, 0.0, z_min), (0.0, 0.0, z_max)], material="m",
                       line_width=0, cyclic=True)]


def test_add_sprite_cameras_frames_the_given_strokes():
    from pipeline.character.infrastructure.assemble_characters import _add_sprite_cameras
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy:
        cams = []
        type(mock_bpy.context).active_object = property(
            lambda self: cams.append(MagicMock()) or cams[-1])
        _add_sprite_cameras(MagicMock(), "test_char", _column(0.0, 5.0), 4.0)
    calls = mock_bpy.ops.object.camera_add.call_args_list
    assert [c.kwargs["location"] for c in calls] == [
        (0.0, -6.0, 2.5), (6.0, 0.0, 2.5), (4.243, -4.243, 2.5), (0.0, -6.0, 4.5)]
    assert [c.name for c in cams] == [f"test_char_{n}_cam"
                                      for n in ("front", "side", "quarter", "emotion")]
    assert [c.data.ortho_scale for c in cams] == pytest.approx([5.0 / 0.97] * 3 + [1.2])


class TestDrawEngineRouting:
    def _cfg(self):
        import json
        import pathlib
        root = pathlib.Path(__file__).parent.parent
        return json.loads(
            (root / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
        )

    def _src(self):
        import pathlib
        return (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
                / "infrastructure" / "assemble_characters.py").read_text(encoding="utf-8")

    def _specs(self, cfg, look, view):
        from pipeline.draw.compositor import composite
        from pipeline.draw.engine import build_paths
        from pipeline.draw.palette import build_palette
        palette = build_palette(cfg["palette"], cfg["style"])
        return composite(build_paths(cfg, look, view, "registry"), view,
                         cfg["style"], palette, cfg["anatomy"]["head_count"])

    def test_the_source_no_longer_reorders_fill_hair_layers(self):
        assert "fill.hair" not in self._src()
        assert '"face.base"' not in self._src()

    def test_every_look_composites_garments_in_all_three_views(self):
        from pipeline.draw.constants import VIEWS
        cfg = self._cfg()
        for look in cfg["looks"]:
            for view in VIEWS:
                garments = [s for s in self._specs(cfg, look, view)
                            if s.layer.startswith("garment")]
                assert garments, f"no garment strokes composited for {look}/{view}"

    def test_no_composited_stroke_lands_in_a_body_part_layer(self):
        from pipeline.draw.constants import LAYER_STACK
        cfg = self._cfg()
        for look in cfg["looks"]:
            layers = {s.layer for s in self._specs(cfg, look, "front")}
            assert layers <= set(LAYER_STACK)
            assert "torso" not in layers

    def test_draw_engine_looks_writes_every_look_at_its_own_frames(self):
        from pipeline.character.domain.look_frames import look_frame
        from pipeline.character.infrastructure import assemble_characters as ac
        cfg = {**self._cfg(), "looks": {
            "alpha": self._cfg()["looks"][next(iter(self._cfg()["looks"]))],
            "beta": self._cfg()["looks"][next(iter(self._cfg()["looks"]))],
        }}
        adapter = MagicMock()
        adapter.frames_for.side_effect = lambda gp, n, **k: {"frame": n}
        with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
            ac._draw_engine_looks(MagicMock(), cfg, "registry")
        requested = [c.args[1] for c in adapter.frames_for.call_args_list]
        assert requested == [look_frame(i, v) for i in range(2)
                             for v in ("front", "side", "quarter")] + [2, 3, 4, 5, 6]
        assert adapter.apply.call_count == 6 * 2 + 5
        adapter.build_materials.assert_called_once()

    def _applied(self):
        from pipeline.character.infrastructure import assemble_characters as ac
        adapter = MagicMock()
        adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
        with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
            ac._draw_engine_looks(MagicMock(), self._cfg(), "registry")
        return [(c.args[0]["frame"], c.args[1]) for c in adapter.apply.call_args_list]

    def _face_specs(self, applied, frame):
        return [s for f, specs in applied if f == frame for s in specs
                if s.layer.startswith("face")]

    def _body_specs(self, applied, frame):
        return [s for f, specs in applied if f == frame for s in specs
                if not s.layer.startswith("face")]

    def test_every_view_frame_carries_a_neutral_face(self):
        from pipeline.character.domain.look_frames import look_frame
        applied = self._applied()
        from pipeline.character.domain.look_frames import emotion_shell_frame
        from pipeline.draw.constants import EMOTIONS
        from pipeline.draw.shell import shell_emotion
        cfg = self._cfg()
        first = next(iter(cfg["looks"]))
        shells = {emotion_shell_frame(e) for e in EMOTIONS if shell_emotion(cfg, first, e)}
        face_frames = {f for f, _ in applied if self._face_specs(applied, f)}
        assert face_frames == {look_frame(i, v) for i in range(len(cfg["looks"]))
                               for v in ("front", "side", "quarter")} | {2, 3, 4, 5, 6} | shells

    def test_emotion_frames_two_to_six_carry_body_and_face(self):
        applied = self._applied()
        for frame in range(2, 7):
            assert self._body_specs(applied, frame), frame
            assert self._face_specs(applied, frame), frame

    def test_unposed_emotion_frames_body_strokes_equal_frame_one(self):
        from pipeline.draw.face import EMOTION_FRAMES
        cfg = self._cfg()
        applied = self._applied()
        from pipeline.draw.shell import shell_emotion, shell_for
        expected = [(s.layer, s.points) for s in self._body_specs(applied, 1)]
        assert expected
        first = next(iter(cfg["looks"]))
        traced = shell_for(cfg, first, "front")
        for emotion, frame in EMOTION_FRAMES.items():
            if shell_emotion(cfg, first, emotion) and frame != 1:
                continue
            got = [(s.layer, s.points) for s in self._body_specs(applied, frame)]
            if traced or "pose" not in cfg["emotions"][emotion]:
                assert got == expected, emotion
            else:
                assert got != expected, emotion

    def test_emotion_frame_faces_are_that_emotions_only(self):
        from pipeline.draw.compositor import composite
        from pipeline.draw.engine import build_paths
        from pipeline.draw.face import EMOTION_FRAMES
        from pipeline.draw.palette import build_palette
        from pipeline.draw.skeleton import solve_skeleton
        from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
        cfg = self._cfg()
        palette = build_palette(cfg["palette"], cfg["style"])
        height = solve_skeleton(resolve_anatomy(load_anatomy(cfg["archetype"], "registry"),
                                                cfg.get("anatomy", {}))).height()
        from pipeline.draw.shell import shell_emotion
        first = next(iter(cfg["looks"]))
        applied = self._applied()
        neutral_face = [(s.layer, s.points) for s in self._face_specs(applied, 1)]
        for emotion, frame in EMOTION_FRAMES.items():
            if emotion == "Neutral" or shell_emotion(cfg, first, emotion):
                continue
            expected = composite(build_paths(cfg, first, "front", "registry", emotion=emotion),
                                 "front", cfg["style"], palette, height)
            got = [item for item in ((s.layer, s.points) for s in self._face_specs(applied, frame))
                   if item not in neutral_face]
            assert got == [(s.layer, s.points) for s in expected], emotion

    def test_emotion_frames_key_every_layer(self):
        from pipeline.character.infrastructure import assemble_characters as ac
        adapter = MagicMock()
        adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
        with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter), \
                patch("pipeline.draw.engine.build_paths", return_value=[]):
            ac._draw_engine_looks(MagicMock(), self._cfg(), "registry")
        keyed = [c for c in adapter.frames_for.call_args_list if 2 <= c.args[1] <= 6]
        assert len(keyed) == 5
        for call in keyed:
            assert call.kwargs.get("layers") is None and len(call.args) == 2

    def test_each_emotion_frame_differs_from_neutral(self):
        applied = self._applied()
        neutral = [s.points for f, specs in applied if f == 1 for s in specs
                   if s.layer.startswith("face")]
        for frame in (2, 3, 4, 5, 6):
            face = [s.points for f, specs in applied if f == frame for s in specs]
            assert face != neutral, frame


def test_apply_emotion_specs_is_gone():
    import pipeline.character.infrastructure.assemble_characters as m
    assert not hasattr(m, "apply_emotion_specs")


def test_the_source_no_longer_calls_the_legacy_emotion_path():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8-sig")
    assert "apply_emotion_specs" not in src
    assert "_resolve_emotion_spec" not in src


def test_emotion_data_comes_only_from_the_registry():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8-sig")
    for shape in ("grimace", "open_o", "smile", "frown"):
        assert shape not in src, (
            f"mouth shape {shape!r} is still hardcoded in assemble_characters.py"
        )


def _steve_cfg():
    import json
    import pathlib
    root = pathlib.Path(__file__).parent.parent
    return json.loads((root / "registry" / "characters" / "steve.json").read_text(encoding="utf-8"))


def test_a_draw_engine_bot_is_routed_to_the_draw_engine():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters._draw_engine_looks",
               return_value=_column(0.0, 5.0)) as draw:
        mock_bpy.context.active_object = MagicMock()
        assemble_character("steve", _steve_cfg(), "characters")
    draw.assert_called_once()


def test_a_bot_without_emotions_keys_only_its_view_frames():
    from pipeline.character.domain.look_frames import look_frame
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        cfg = _steve_cfg()
        del cfg["emotions"]
        ac._draw_engine_looks(MagicMock(), cfg, "registry")
    requested = [c.args[1] for c in adapter.frames_for.call_args_list]
    assert requested == [look_frame(0, v) for v in ("front", "side", "quarter")]
    assert adapter.apply.call_count == 3


def _assemble_src():
    import pathlib
    return (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
            / "infrastructure" / "assemble_characters.py").read_text(
                encoding="utf-8")


def test_there_is_no_legacy_drawing_branch():
    src = _assemble_src()
    for name in ("_legacy_looks", "_CANONICAL_LAYERS", "_draw_look",
                 "compute_landmarks", "HUMANOID_SLOT_MAP", "BOT_SLOT_MAP"):
        assert name not in src, f"{name} is still present"


def test_it_does_not_import_the_legacy_modules():
    src = _assemble_src()
    assert "gen_humanoid_template" not in src
    assert "draw_registry" not in src
    assert "costume_pieces" not in src


def test_bots_go_through_the_draw_engine_too():
    assert 'archetype == "bot"' not in _assemble_src()


def test_the_draw_engine_function_survives():
    from pipeline.character.infrastructure.assemble_characters import (
        _draw_engine_looks,
    )
    assert callable(_draw_engine_looks)


def _assemble_sasha_with_mock_bpy():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters._draw_engine_looks") as draw:
        gp_obj = MagicMock()
        mock_bpy.context.active_object = gp_obj
        drawn = []
        draw.side_effect = lambda obj, *a: drawn.append((obj, obj.name)) or _column(0.0, 5.0)
        assemble_character("sasha", TestDrawEngineRouting()._cfg(), "characters")
    return mock_bpy, gp_obj, drawn


def test_a_character_is_built_from_an_empty_file_not_a_template():
    mock_bpy, _, _ = _assemble_sasha_with_mock_bpy()
    mock_bpy.ops.wm.read_factory_settings.assert_called_once_with(use_empty=True)
    mock_bpy.ops.object.grease_pencil_add.assert_called_once_with(type="EMPTY")
    mock_bpy.ops.wm.open_mainfile.assert_not_called()
    mock_bpy.ops.wm.append.assert_not_called()


def test_the_new_grease_pencil_object_is_what_the_draw_engine_fills():
    _, gp_obj, drawn = _assemble_sasha_with_mock_bpy()
    assert drawn == [(gp_obj, "HUM.GP")]


def test_assemble_reads_nothing_from_the_library():
    src = _assemble_src()
    for name in ("library_dir", "TEMPLATE_MAP", "get_template_path", "shutil",
                 "_template.blend"):
        assert name not in src, f"{name} is still present"
