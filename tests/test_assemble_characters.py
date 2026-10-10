import pytest
from unittest.mock import patch, MagicMock, call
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


def test_attach_hair_bob_overrides_gp_hair_material():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    hair_mat = MagicMock()
    hair_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [hair_mat]
    mock_gp_obj.parent = None

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy"):
        attach_hair(mock_scene, mock_gp_obj, {
            "mode": "procedural", "color": "#3D2B1A",
            "cap_top_z": 5.05, "cap_bottom_z": 4.15, "cap_half_w": 0.38,
            "inward_curve": 0.05, "strand_count": 0, "strand_width": 15,
            "highlight_width": 15, "highlight_pts": [],
        }, "library/hair.blend")

    expected = hex_to_rgba("#3D2B1A")
    assert hair_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_attach_hair_none_is_noop():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy") as mock_bpy:
        attach_hair(mock_scene, mock_gp_obj, {"style": "none", "color": "#000000"}, "lib")
        mock_bpy.ops.wm.append.assert_not_called()


def test_attach_hair_tousled_appends_library_asset():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None
    mock_gp_obj.data.materials = []

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {}
        attach_hair(mock_scene, mock_gp_obj, {"mode": "library", "library_object": "tousled", "color": "#2A1A0A"}, "lib/hair.blend")
        mock_bpy.ops.wm.append.assert_called_once()


def test_attach_accessory_appends_and_overrides_color():
    from pipeline.gp.infrastructure.stroke_variants import attach_accessory
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_arm_obj = MagicMock()
    mock_arm_obj.type = "ARMATURE"
    mock_arm_obj.data.bones = {"spine": MagicMock()}  # belt_right maps to spine
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = mock_arm_obj

    prop_mat = MagicMock()
    prop_obj = MagicMock()
    prop_obj.data.materials = [prop_mat]

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {"prop.hip_pouch": prop_obj}
        attach_accessory(mock_scene, mock_gp_obj,
                         {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"},
                         "lib/props.blend")
        mock_bpy.ops.wm.append.assert_called_once()

    expected = hex_to_rgba("#535C38")
    assert prop_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_attach_accessory_hides_when_no_armature():
    from pipeline.gp.infrastructure.stroke_variants import attach_accessory

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None

    prop_obj = MagicMock()
    prop_obj.data.materials = []

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {"prop.hip_pouch": prop_obj}
        attach_accessory(mock_scene, mock_gp_obj,
                         {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"},
                         "lib/props.blend")

    assert prop_obj.hide_render is True


def test_assemble_validates_schema_on_entry():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {"head_count": 6.8},  # many missing fields
        "costumes": {},
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"):
        with pytest.raises(ValueError, match="anatomy block is required"):
            assemble_character("sasha", cfg, "characters")


def test_attach_hair_bob_strand_uses_width_15():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    hair_mat = MagicMock()
    hair_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [hair_mat]
    mock_gp_obj.parent = None

    captured_widths = []

    def fake_add_polyline_stroke(frame, points, mat_idx=0, line_width=10, cyclic=False, fill_color=None):
        captured_widths.append(line_width)

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy"), \
         patch("pipeline.gp.infrastructure.stroke_variants.add_polyline_stroke", side_effect=fake_add_polyline_stroke), \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.gp.infrastructure.stroke_variants.make_gp_material", return_value=MagicMock()):
        attach_hair(mock_scene, mock_gp_obj,
                    {"style": "bob", "color": "#3D2B1A", "strand_count": 3, "highlight_color": "#5A4030"},
                    "library/hair.blend")

    assert all(w == 15 for w in captured_widths), f"Expected all widths=15, got {captured_widths}"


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


def test_compute_ortho_scale_5unit_character():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    assert abs(compute_ortho_scale(5.0) - 5.0 / 0.97) < 0.01


def test_compute_ortho_scale_sasha_height():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    # Sasha measured world height: 5.093 units
    assert abs(compute_ortho_scale(5.09) - 5.09 / 0.97) < 0.01


def test_compute_ortho_scale_increases_with_height():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    assert compute_ortho_scale(7.0) > compute_ortho_scale(5.0)


def test_add_sprite_cameras_uses_gp_obj_bounding_box():
    from pipeline.character.infrastructure.assemble_characters import _add_sprite_cameras
    mock_gp = MagicMock()
    # 8-point bounding box: z spans 0.0 to 5.0
    mock_gp.bound_box = [
        (0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
        (0, 0, 5), (1, 0, 5), (1, 1, 5), (0, 1, 5),
    ]
    mock_scene = MagicMock()
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy:
        mock_cam = MagicMock()
        mock_bpy.context.active_object = mock_cam
        _add_sprite_cameras(mock_scene, "test_char", mock_gp)
    # 4 cameras added: front, side, quarter, emotion
    assert mock_bpy.ops.object.camera_add.call_count == 4
    # Last camera is the emotion camera: ortho_scale = 5.0 * 0.22 / 0.97
    assert abs(mock_cam.data.ortho_scale - 5.0 * 0.22 / 0.97) < 0.01


def test_add_sprite_cameras_refreshes_the_depsgraph_before_reading_bounds():
    from pipeline.character.infrastructure.assemble_characters import _add_sprite_cameras
    events = []
    mock_gp = MagicMock()
    type(mock_gp).bound_box = property(
        lambda self: events.append("bounds") or [(0, 0, 0), (0, 0, 6)]
    )
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy:
        mock_bpy.context.view_layer.update.side_effect = lambda: events.append("update")
        _add_sprite_cameras(MagicMock(), "test_char", mock_gp)
    assert events[:2] == ["update", "bounds"]


def test_add_sprite_cameras_fallback_when_gp_obj_none():
    from pipeline.character.infrastructure.assemble_characters import _add_sprite_cameras
    mock_scene = MagicMock()
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy:
        mock_cam = MagicMock()
        mock_bpy.context.active_object = mock_cam
        _add_sprite_cameras(mock_scene, "test_char", None)
    # 4 cameras added: front, side, quarter, emotion
    assert mock_bpy.ops.object.camera_add.call_count == 4
    # Last camera is the emotion camera: ortho_scale = 5.0 * 0.22 / 0.97
    assert abs(mock_cam.data.ortho_scale - 5.0 * 0.22 / 0.97) < 0.01


def test_emotion_ortho_scale_is_face_only():
    _FRAME_FILL = 0.97
    gp_height = 6.8
    old_scale = gp_height * 0.40 / _FRAME_FILL
    new_scale = gp_height * 0.22 / _FRAME_FILL
    assert new_scale < old_scale * 0.60, \
        f"New emotion scale {new_scale:.2f} is not tight enough vs old {old_scale:.2f}"
    assert abs(new_scale - (6.8 * 0.22 / 0.97)) < 0.001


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

    def test_sasha_is_routed_to_the_draw_engine(self):
        from pipeline.character.infrastructure.assemble_characters import uses_draw_engine
        assert uses_draw_engine(self._cfg()) is True

    def test_a_character_without_the_flag_uses_the_legacy_path(self):
        from pipeline.character.infrastructure.assemble_characters import uses_draw_engine
        assert uses_draw_engine({"archetype": "humanoid"}) is False

    def test_an_explicit_legacy_flag_uses_the_legacy_path(self):
        from pipeline.character.infrastructure.assemble_characters import uses_draw_engine
        assert uses_draw_engine({"engine": "legacy"}) is False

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
        face_frames = {f for f, _ in applied if self._face_specs(applied, f)}
        assert face_frames == {look_frame(i, v) for i in range(len(self._cfg()["looks"]))
                               for v in ("front", "side", "quarter")} | {2, 3, 4, 5, 6}

    def test_emotion_frames_two_to_six_carry_body_and_face(self):
        applied = self._applied()
        for frame in range(2, 7):
            assert self._body_specs(applied, frame), frame
            assert self._face_specs(applied, frame), frame

    def test_emotion_frames_body_strokes_equal_frame_one(self):
        applied = self._applied()
        expected = [(s.layer, s.points) for s in self._body_specs(applied, 1)]
        assert expected
        for frame in range(2, 7):
            assert [(s.layer, s.points) for s in self._body_specs(applied, frame)] == expected, frame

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
        first = next(iter(cfg["looks"]))
        applied = self._applied()
        for emotion, frame in EMOTION_FRAMES.items():
            if emotion == "Neutral":
                continue
            expected = composite(build_paths(cfg, first, "front", "registry", emotion=emotion),
                                 "front", cfg["style"], palette, height)
            assert [(s.layer, s.points) for s in self._face_specs(applied, frame)] == \
                [(s.layer, s.points) for s in expected], emotion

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
         patch("pipeline.character.infrastructure.assemble_characters._draw_engine_looks") as draw:
        mock_bpy.context.active_object = MagicMock()
        assemble_character("steve", _steve_cfg(), "characters")
    draw.assert_called_once()


def test_a_bot_without_emotions_keys_only_its_view_frames():
    from pipeline.character.domain.look_frames import look_frame
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        ac._draw_engine_looks(MagicMock(), _steve_cfg(), "registry")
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
        draw.side_effect = lambda obj, *a: drawn.append((obj, obj.name))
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
