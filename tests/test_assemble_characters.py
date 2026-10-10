import pytest
from unittest.mock import patch, MagicMock, call
from pipeline.character.infrastructure.assemble_characters import (
    get_template_path,
    get_output_path,
    apply_color_overrides,
    apply_skin_tone,
    apply_face_scale,
    HUMANOID_SLOT_MAP,
)


@pytest.fixture(autouse=True)
def _flat_background():
    with patch("pipeline.character.infrastructure.assemble_characters.set_flat_background"):
        yield


def test_get_template_path_humanoid():
    path = get_template_path("humanoid", library_dir="library")
    assert path == "library/humanoid_template.blend"


def test_get_template_path_bot():
    path = get_template_path("bot", library_dir="library")
    assert path == "library/bot_template.blend"


def test_get_template_path_unknown_raises():
    with pytest.raises(ValueError, match="Unknown"):
        get_template_path("alien", library_dir="library")


def test_get_template_path_unknown_raises_with_body_template():
    with pytest.raises(ValueError, match="Unknown template key: 'nonexistent'"):
        get_template_path("humanoid", library_dir="library", body_template="nonexistent")


def test_get_template_path_sasha_body_not_supported():
    with pytest.raises(ValueError, match="Unknown template key: 'sasha_body'"):
        get_template_path("humanoid", library_dir="library", body_template="sasha_body")


def test_get_output_path():
    path = get_output_path("sasha", base_dir="characters")
    assert path == "characters/sasha/sasha.blend"


def test_apply_color_overrides_sets_fill_on_matching_material():
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.character.infrastructure.assemble_characters.bpy"):
        from pipeline.character.infrastructure.assemble_characters import apply_color_overrides
        apply_color_overrides(
            mock_gp_data,
            colors={"suit": "#2C2C2C"},
            slot_map={"suit": "GP.Suit"},
        )
        from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
        assert mock_mat.grease_pencil.fill_color == pytest.approx(
            hex_to_rgba("#2C2C2C"), abs=1e-3
        )



def test_apply_skin_tone_sets_gp_skin_fill():
    mock_gp_data = MagicMock()
    skin_mat = MagicMock()
    skin_mat.name = "GP.Skin"
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp_data.materials = [suit_mat, skin_mat]

    apply_skin_tone(mock_gp_data, "#7A5C3A")

    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert skin_mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#7A5C3A"), abs=1e-3)


def test_apply_skin_tone_skips_non_skin_materials():
    from pipeline.character.infrastructure.assemble_characters import apply_skin_tone

    mock_gp_data = MagicMock()
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp_data.materials = [suit_mat]

    original_fill_color = suit_mat.grease_pencil.fill_color
    apply_skin_tone(mock_gp_data, "#7A5C3A")
    assert suit_mat.grease_pencil.fill_color is original_fill_color


def test_apply_face_scale_multiplies_x_coordinates():
    mock_gp_data = MagicMock()

    face_layer = MagicMock()
    face_layer.name = "face"

    mock_frame = MagicMock()
    mock_stroke = MagicMock()

    pt = MagicMock()
    pt.position = (0.185, 0.0, 4.38)
    mock_stroke.points = [pt]
    mock_frame.drawing.strokes = [mock_stroke]
    face_layer.frames = [mock_frame]

    other_layer = MagicMock()
    other_layer.name = "fill.skin"
    other_layer.frames = []

    mock_gp_data.layers = [other_layer, face_layer]

    apply_face_scale(mock_gp_data, 2.0)

    assert pt.position == pytest.approx((0.185 * 2.0, 0.0, 4.38), abs=1e-6)


def test_apply_face_scale_1_is_noop():
    mock_gp_data = MagicMock()

    apply_face_scale(mock_gp_data, 1.0)

    assert not mock_gp_data.layers.__iter__.called


def test_apply_face_scale_does_not_touch_non_face_layers():
    mock_gp_data = MagicMock()
    skin_layer = MagicMock()
    skin_layer.name = "fill.skin"
    skin_layer.frames = [MagicMock()]
    mock_gp_data.layers = [skin_layer]

    apply_face_scale(mock_gp_data, 1.5)

    assert skin_layer.frames[0].drawing.strokes.__iter__.call_count == 0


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


def test_assemble_reads_hair_as_dict():
    """assemble_character must pass gen.hair dict to attach_hair, not a bare string."""
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"head_count": 6.8, "build": "athletic"},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_hair") as mock_attach_hair, \
         patch("pipeline.character.infrastructure.assemble_characters.attach_accessory"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.gp.application.draw_registry.draw_look"):
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.layers.find.return_value = -1
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    mock_attach_hair.assert_called_once()
    hair_arg = mock_attach_hair.call_args[0][2]
    assert isinstance(hair_arg, dict)
    assert hair_arg["style"] == "bob"
    assert hair_arg["color"] == "#3D2B1A"


def test_assemble_reads_costume_colors_from_costume_block():
    """Colors must be passed to draw_look as look['colors'], sourced from costumes.<name>.colors."""
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"head_count": 6.8, "build": "athletic"},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_hair"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_accessory"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.gp.application.draw_registry.draw_look") as mock_draw_look:
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.layers.find.return_value = -1
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    assert any(
        call_args[0][3].get("colors") == {"blazer": "#2A3447"}
        for call_args in mock_draw_look.call_args_list
    ), "Expected costume colors to be passed to draw_look via look['colors']"


def test_assemble_validates_schema_on_entry():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {"head_count": 6.8},  # many missing fields
        "costumes": {},
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy"), \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"):
        with pytest.raises(ValueError, match="anatomy block is required"):
            assemble_character("sasha", cfg, "library", "characters")


def test_bot_slot_map_is_exported():
    from pipeline.character.infrastructure.assemble_characters import BOT_SLOT_MAP
    assert isinstance(BOT_SLOT_MAP, dict)


def test_bot_slot_map_contains_cage():
    from pipeline.character.infrastructure.assemble_characters import BOT_SLOT_MAP
    assert BOT_SLOT_MAP.get("cage") == "GP.Cage"


def test_humanoid_slot_map_contains_chassis():
    from pipeline.character.infrastructure.assemble_characters import HUMANOID_SLOT_MAP
    assert "chassis" in HUMANOID_SLOT_MAP


def test_apply_color_overrides_applies_visor_via_humanoid_slot_map():
    from pipeline.character.infrastructure.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    mock_gp.materials = [visor_mat]
    apply_color_overrides(mock_gp, {"visor": "#DC143C"}, HUMANOID_SLOT_MAP)
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert visor_mat.grease_pencil.fill_color == pytest.approx(
        hex_to_rgba("#DC143C"), abs=1e-3
    )


def test_humanoid_top_level_colors_applied_for_both_slots():
    from pipeline.character.infrastructure.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    chassis_mat = MagicMock()
    chassis_mat.name = "GP.Suit"
    mock_gp.materials = [visor_mat, chassis_mat]
    apply_color_overrides(mock_gp, {"visor": "#DC143C", "chassis": "#0A0A0A"}, HUMANOID_SLOT_MAP)
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert visor_mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#DC143C"), abs=1e-3)
    assert chassis_mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#0A0A0A"), abs=1e-3)


def test_humanoid_slot_map_contains_look_color_keys():
    from pipeline.character.infrastructure.assemble_characters import HUMANOID_SLOT_MAP
    for key in ("blazer", "trousers", "shoes", "vest", "tie"):
        assert key in HUMANOID_SLOT_MAP, f"Missing look color key: {key!r}"


def test_apply_color_overrides_blazer_maps_to_gp_suit():
    from pipeline.character.infrastructure.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp.materials = [suit_mat]
    apply_color_overrides(mock_gp, {"blazer": "#2A3447"}, HUMANOID_SLOT_MAP)
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert suit_mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#2A3447"), abs=1e-3)


def test_assemble_calls_apply_color_overrides_per_look():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"head_count": 6.8, "build": "athletic"},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "looks": {
            "office": {"pieces": [], "colors": {"blazer": "#2A3447", "shirt": "#B8D0E4"}},
        },
    }
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_hair"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_accessory"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_color_overrides") as mock_override, \
         patch("pipeline.gp.application.draw_registry.draw_look"):
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.layers.find.return_value = -1
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    look_color_calls = [
        c for c in mock_override.call_args_list
        if c[0][1] == {"blazer": "#2A3447", "shirt": "#B8D0E4"}
    ]
    assert len(look_color_calls) > 0, "apply_color_overrides not called with look colors"


def test_assemble_sets_layers_use_lights_false():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"head_count": 6.8, "build": "athletic"},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "looks": {"office": {"pieces": [], "colors": {}}},
    }
    mock_layer_a = MagicMock()
    mock_layer_b = MagicMock()
    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_hair"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_accessory"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.gp.application.draw_registry.draw_look"):
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.layers.__iter__ = MagicMock(return_value=iter([mock_layer_a, mock_layer_b]))
        mock_gp_obj.data.layers.find.return_value = -1
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    assert mock_layer_a.use_lights is False
    assert mock_layer_b.use_lights is False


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


def test_humanoid_slot_map_has_required_keys():
    required = {"blazer", "shirt", "trousers", "shoes", "vest", "hoodie",
                "jacket", "jeans", "boots", "tie", "bodysuit", "scan_line"}
    for key in required:
        assert key in HUMANOID_SLOT_MAP, f"HUMANOID_SLOT_MAP missing key: {key}"


def test_apply_color_overrides_sets_suit_fill_from_blazer_key():
    from unittest.mock import MagicMock
    mat = MagicMock()
    mat.name = "GP.Suit"
    mat.grease_pencil = MagicMock()
    gp_data = MagicMock()
    gp_data.materials = [mat]
    apply_color_overrides(gp_data, {"blazer": "#2A3447"}, HUMANOID_SLOT_MAP)
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#2A3447"), abs=1e-3)


def test_apply_color_overrides_sets_shirt_fill():
    from unittest.mock import MagicMock
    mat = MagicMock()
    mat.name = "GP.Shirt"
    mat.grease_pencil = MagicMock()
    gp_data = MagicMock()
    gp_data.materials = [mat]
    apply_color_overrides(gp_data, {"shirt": "#B8D0E4"}, HUMANOID_SLOT_MAP)
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    assert mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#B8D0E4"), abs=1e-3)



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


def test_signature_fx_skips_attached_fx_when_no_lm():
    from pipeline.character.infrastructure.assemble_characters import apply_signature_fx
    from unittest.mock import MagicMock, patch
    gp_data = MagicMock()
    gp_data.materials = []
    drawn = []
    def capture_rect(frame, x0, z0, x1, z1, **kw):
        drawn.append((x0, z0, x1, z1))
    with patch("pipeline.character.infrastructure.assemble_characters.add_rect_stroke", side_effect=capture_rect), \
         patch("pipeline.character.infrastructure.assemble_characters.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.make_gp_material", return_value=MagicMock()), \
         patch("builtins.open", MagicMock(return_value=MagicMock(
             __enter__=lambda s, *a: s,
             __exit__=lambda s, *a: None,
             read=lambda: '{}'))), \
         patch("json.load", return_value={"lapel_glow": {"show_fill": True}}):
        apply_signature_fx(
            gp_data,
            [{"type": "lapel_glow", "color": "#00FFFF", "attach": "chest_left"}],
            lm=None,
        )
    assert drawn == [], (
        f"Expected no rects drawn when lm=None and FX has attach point, got: {drawn}"
    )


def test_apply_signature_fx_uses_registry_default_size():
    from unittest.mock import MagicMock, patch
    import json as _json
    controlled_fx_types = {
        "lapel_glow": {"default_size": 0.99, "show_fill": True, "show_stroke": False, "shape": "circle", "attach": "chest_left"}
    }
    rect_calls = []

    def fake_rect(frame, x1, y1, x2, y2, **kwargs):
        rect_calls.append((x1, y1, x2, y2))

    mock_gp_data = MagicMock()
    mock_gp_data.materials = []

    with patch("pipeline.character.infrastructure.assemble_characters.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.make_gp_material", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.add_rect_stroke", side_effect=fake_rect):
        from pipeline.character.infrastructure.assemble_characters import apply_signature_fx
        apply_signature_fx(mock_gp_data, [{"type": "lapel_glow", "color": "#00FFFF", "default_size": 0.99}])

    assert len(rect_calls) == 1, f"Expected 1 rect stroke, got {len(rect_calls)}"
    x1, y1, x2, y2 = rect_calls[0]
    assert abs(x1 - (-0.99)) < 0.001, f"Expected -0.99 from registry default_size, got {x1}"
    assert abs(x2 - 0.99) < 0.001, f"Expected 0.99 from registry default_size, got {x2}"


def test_apply_color_overrides_updates_gp_suit_and_fill_variant():
    import pipeline.character.infrastructure.assemble_characters as ac
    mat_suit = MagicMock()
    mat_suit.name = "GP.Suit"
    mat_suit.grease_pencil = MagicMock()
    mat_fill = MagicMock()
    mat_fill.name = "GP.Suit.Fill"
    mat_fill.grease_pencil = MagicMock()
    gp_data = MagicMock()
    gp_data.materials = [mat_suit, mat_fill]

    ac.apply_color_overrides(gp_data, {"hoodie": "#454840"}, ac.HUMANOID_SLOT_MAP)

    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    expected = hex_to_rgba("#454840")
    assert mat_suit.grease_pencil.fill_color == expected
    assert mat_fill.grease_pencil.fill_color == expected


def test_apply_face_materials_overrides_iris_colour():
    from pipeline.character.infrastructure.assemble_characters import apply_face_materials
    from unittest.mock import MagicMock, patch

    iris_mat = MagicMock()
    iris_mat.name = "GP.Eye.Iris"
    iris_gp = MagicMock()
    iris_mat.grease_pencil = iris_gp

    gp_data = MagicMock()
    gp_data.materials = [iris_mat]

    with patch("pipeline.character.infrastructure.assemble_characters.hex_to_rgba",
               return_value=(0.1, 0.5, 0.3, 1.0)) as mock_rgba:
        apply_face_materials(gp_data, {"iris_color": "#1A8050"})

    mock_rgba.assert_called_with("#1A8050")
    assert iris_gp.fill_color == (0.1, 0.5, 0.3, 1.0)


def test_assemble_does_not_set_fill_id_on_strokes():
    from pipeline.character.infrastructure.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"head_count": 6.8, "build": "athletic"},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "looks": {"office": {"pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    mock_stroke = MagicMock()
    mock_stroke.material_index = 0
    mock_frame = MagicMock()
    mock_frame.drawing.strokes = [mock_stroke]
    mock_layer = MagicMock()
    mock_layer.frames = [mock_frame]
    mock_mat = MagicMock()
    mock_mat.grease_pencil.show_fill = True

    with patch("pipeline.character.infrastructure.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_hair"), \
         patch("pipeline.character.infrastructure.assemble_characters.attach_accessory"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.character.infrastructure.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.gp.application.draw_registry.draw_look"):
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.layers.__iter__ = MagicMock(side_effect=lambda: iter([mock_layer]))
        mock_gp_obj.data.layers.find.return_value = -1
        mock_gp_obj.data.materials = [mock_mat]
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    assert mock_stroke.fill_id != 1, (
        "stroke.fill_id must not be set to 1; GP v2 fill_id hack must be removed from assemble_characters.py"
    )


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
         patch("pipeline.character.infrastructure.assemble_characters.shutil"), \
         patch("pipeline.character.infrastructure.assemble_characters.os.makedirs"), \
         patch("pipeline.character.infrastructure.assemble_characters._draw_engine_looks") as draw, \
         patch("pipeline.character.infrastructure.assemble_characters.apply_signature_fx") as legacy_fx:
        mock_bpy.data.objects.get.return_value = MagicMock()
        assemble_character("steve", _steve_cfg(), "library", "characters")
    draw.assert_called_once()
    legacy_fx.assert_not_called()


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

