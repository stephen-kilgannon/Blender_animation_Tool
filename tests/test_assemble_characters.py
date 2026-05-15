import pytest
from unittest.mock import patch, MagicMock, call
from pipeline.assemble_characters import (
    get_template_path,
    get_output_path,
    apply_color_overrides,
    apply_skin_tone,
    apply_face_scale,
)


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

    with patch("pipeline.assemble_characters.bpy"):
        from pipeline.assemble_characters import apply_color_overrides
        apply_color_overrides(
            mock_gp_data,
            colors={"suit": "#2C2C2C"},
            slot_map={"suit": "GP.Suit"},
        )
        assert mock_mat.grease_pencil.fill_color == pytest.approx(
            (0x2C/255, 0x2C/255, 0x2C/255, 1.0), abs=1e-3
        )


def test_build_costume_variants_creates_office_layer():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_humanoid_template import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {
        "office": {"frame": 1, "pieces": ["office_blazer"]},
    }

    with patch("pipeline.assemble_characters.new_gp_layer") as mock_layer, \
         patch("pipeline.assemble_characters.new_gp_frame") as mock_frame, \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)

    layer_names = [c[0][1] for c in mock_layer.call_args_list]
    assert "costume.office" in layer_names


def test_build_costume_variants_skips_unknown_variant():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_humanoid_template import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {"unknown_variant": {"frame": 99, "pieces": []}}

    with patch("pipeline.assemble_characters.new_gp_layer"), \
         patch("pipeline.assemble_characters.new_gp_frame"), \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)


def test_apply_skin_tone_sets_gp_skin_fill():
    mock_gp_data = MagicMock()
    skin_mat = MagicMock()
    skin_mat.name = "GP.Skin"
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp_data.materials = [suit_mat, skin_mat]

    apply_skin_tone(mock_gp_data, "#7A5C3A")

    expected = (0x7A / 255, 0x5C / 255, 0x3A / 255, 1.0)
    assert skin_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_apply_skin_tone_skips_non_skin_materials():
    from pipeline.assemble_characters import apply_skin_tone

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
    from pipeline.stroke_variants import attach_hair
    from pipeline.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    hair_mat = MagicMock()
    hair_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [hair_mat]
    mock_gp_obj.parent = None

    with patch("pipeline.stroke_variants.bpy"):
        attach_hair(mock_scene, mock_gp_obj, {"style": "bob", "color": "#3D2B1A"}, "library/hair.blend")

    expected = hex_to_rgba("#3D2B1A")
    assert hair_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_attach_hair_none_is_noop():
    from pipeline.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        attach_hair(mock_scene, mock_gp_obj, {"style": "none", "color": "#000000"}, "lib")
        mock_bpy.ops.wm.append.assert_not_called()


def test_attach_hair_tousled_appends_library_asset():
    from pipeline.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None
    mock_gp_obj.data.materials = []

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {}
        attach_hair(mock_scene, mock_gp_obj, {"style": "tousled", "color": "#2A1A0A"}, "lib/hair.blend")
        mock_bpy.ops.wm.append.assert_called_once()


def test_attach_accessory_appends_and_overrides_color():
    from pipeline.stroke_variants import attach_accessory
    from pipeline.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_arm_obj = MagicMock()
    mock_arm_obj.type = "ARMATURE"
    mock_arm_obj.data.bones = {"spine": MagicMock()}  # belt_right maps to spine
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = mock_arm_obj

    prop_mat = MagicMock()
    prop_obj = MagicMock()
    prop_obj.data.materials = [prop_mat]

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {"prop.hip_pouch": prop_obj}
        attach_accessory(mock_scene, mock_gp_obj,
                         {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"},
                         "lib/props.blend")
        mock_bpy.ops.wm.append.assert_called_once()

    expected = hex_to_rgba("#535C38")
    assert prop_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_attach_accessory_hides_when_no_armature():
    from pipeline.stroke_variants import attach_accessory

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None

    prop_obj = MagicMock()
    prop_obj.data.materials = []

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {"prop.hip_pouch": prop_obj}
        attach_accessory(mock_scene, mock_gp_obj,
                         {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"},
                         "lib/props.blend")

    assert prop_obj.hide_render is True


def test_assemble_reads_hair_as_dict():
    """assemble_character must pass gen.hair dict to attach_hair, not a bare string."""
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair") as mock_attach_hair, \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.assemble_characters.write_emotion_frames"), \
         patch("pipeline.assemble_characters.build_costume_variants"):
        mock_bpy.data.objects.get.return_value = MagicMock()
        assemble_character("sasha", cfg, "library", "characters")

    mock_attach_hair.assert_called_once()
    hair_arg = mock_attach_hair.call_args[0][2]
    assert isinstance(hair_arg, dict)
    assert hair_arg["style"] == "bob"
    assert hair_arg["color"] == "#3D2B1A"


def test_assemble_reads_costume_colors_from_costume_block():
    """Colors must be read from costumes.<name>.colors, not top-level colors."""
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair"), \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.assemble_characters.write_emotion_frames"), \
         patch("pipeline.assemble_characters.apply_color_overrides") as mock_colors, \
         patch("pipeline.assemble_characters.build_costume_variants"):
        mock_gp_obj = MagicMock()
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    calls = mock_colors.call_args_list
    assert any(
        call_args[0][1] == {"blazer": "#2A3447"}
        for call_args in calls
    ), "Expected costume colors to be passed to apply_color_overrides"


def test_assemble_validates_schema_on_entry():
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {"head_count": 6.8},  # many missing fields
        "costumes": {},
    }
    with patch("pipeline.assemble_characters.bpy"), \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"):
        with pytest.raises(ValueError, match="missing required gen field"):
            assemble_character("sasha", cfg, "library", "characters")


def test_bot_slot_map_is_exported():
    from pipeline.assemble_characters import BOT_SLOT_MAP
    assert isinstance(BOT_SLOT_MAP, dict)


def test_bot_slot_map_contains_cage():
    from pipeline.assemble_characters import BOT_SLOT_MAP
    assert BOT_SLOT_MAP.get("cage") == "GP.Cage"


def test_humanoid_slot_map_contains_chassis():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP
    assert "chassis" in HUMANOID_SLOT_MAP


def test_apply_color_overrides_applies_visor_via_humanoid_slot_map():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    mock_gp.materials = [visor_mat]
    apply_color_overrides(mock_gp, {"visor": "#DC143C"}, HUMANOID_SLOT_MAP)
    assert visor_mat.grease_pencil.fill_color == pytest.approx(
        (0xDC / 255, 0x14 / 255, 0x3C / 255, 1.0), abs=1e-3
    )


def test_humanoid_top_level_colors_applied_for_both_slots():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    chassis_mat = MagicMock()
    chassis_mat.name = "GP.Suit"
    mock_gp.materials = [visor_mat, chassis_mat]
    apply_color_overrides(mock_gp, {"visor": "#DC143C", "chassis": "#0A0A0A"}, HUMANOID_SLOT_MAP)
    assert visor_mat.grease_pencil.fill_color == pytest.approx(
        (0xDC / 255, 0x14 / 255, 0x3C / 255, 1.0), abs=1e-3
    )
    assert chassis_mat.grease_pencil.fill_color == pytest.approx(
        (0x0A / 255, 0x0A / 255, 0x0A / 255, 1.0), abs=1e-3
    )
