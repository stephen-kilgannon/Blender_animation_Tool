from unittest.mock import MagicMock, patch


# ── CreateCharacterOperator ───────────────────────────────────────────────────

def test_create_character_operator_has_correct_bl_idname():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    assert CreateCharacterOperator.bl_idname == "pipeline.create_character"


def test_create_character_operator_cancels_if_no_character_name():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = ""
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_cancels_if_registry_file_not_found():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "/nonexistent/registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.load_registry", side_effect=FileNotFoundError("not found")):
        result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_cancels_if_character_not_in_registry():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "ghost"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.load_registry", return_value={}):
        with patch("pipeline.character.infrastructure.character_operators.get_character_config", side_effect=KeyError("ghost")):
            result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_cancels_if_unknown_archetype():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    config = {"archetype": "tank", "faction": "corp", "palette": "corp_grey"}
    with patch("pipeline.character.infrastructure.character_operators.load_registry", return_value={"sasha": config}):
        with patch("pipeline.character.infrastructure.character_operators.get_character_config", return_value=config):
            with patch("pipeline.character.infrastructure.character_operators.get_template_name", side_effect=ValueError("Unknown archetype: 'tank'")):
                result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_returns_finished_on_success():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    config = {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}
    with patch("pipeline.character.infrastructure.character_operators.load_registry", return_value={"sasha": config}):
        with patch("pipeline.character.infrastructure.character_operators.get_character_config", return_value=config):
            with patch("pipeline.character.infrastructure.character_operators.get_template_name", return_value="humanoid_template.blend"):
                with patch("pipeline.character.infrastructure.character_operators.bpy") as mock_bpy:
                    result = op.execute(context)
    assert result == {"FINISHED"}


def test_create_character_operator_calls_wm_link_with_correct_path():
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    config = {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}
    with patch("pipeline.character.infrastructure.character_operators.load_registry", return_value={"sasha": config}):
        with patch("pipeline.character.infrastructure.character_operators.get_character_config", return_value=config):
            with patch("pipeline.character.infrastructure.character_operators.get_template_name", return_value="humanoid_template.blend"):
                with patch("pipeline.character.infrastructure.character_operators.bpy") as mock_bpy:
                    op.execute(context)
    mock_bpy.ops.wm.link.assert_called_once_with(
        filepath="library/humanoid_template.blend",
        directory="library/humanoid_template.blend/Collection/",
        filename="sasha",
    )


# ── ApplyFactionPaletteOperator ───────────────────────────────────────────────

def test_apply_faction_palette_operator_has_correct_bl_idname():
    from pipeline.character.infrastructure.character_operators import ApplyFactionPaletteOperator
    assert ApplyFactionPaletteOperator.bl_idname == "pipeline.apply_faction_palette"


def test_apply_faction_palette_operator_cancels_if_no_selection():
    from pipeline.character.infrastructure.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "crew_cyan"
    context = MagicMock()
    context.selected_objects = []
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_apply_faction_palette_operator_cancels_if_unknown_palette():
    from pipeline.character.infrastructure.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "neon_pink"
    context = MagicMock()
    context.selected_objects = [MagicMock()]
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_apply_faction_palette_operator_returns_finished():
    from pipeline.character.infrastructure.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "crew_cyan"
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    mesh_obj.material_slots = []
    context.selected_objects = [mesh_obj]
    result = op.execute(context)
    assert result == {"FINISHED"}


# ── BuildEmotionMapOperator ───────────────────────────────────────────────────

def test_build_emotion_map_operator_has_correct_bl_idname():
    from pipeline.character.infrastructure.character_operators import BuildEmotionMapOperator
    assert BuildEmotionMapOperator.bl_idname == "pipeline.build_emotion_map"


def test_build_emotion_map_operator_cancels_if_no_active_object():
    from pipeline.character.infrastructure.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_emotion_map_operator_cancels_if_not_mesh():
    from pipeline.character.infrastructure.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object.type = "ARMATURE"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_emotion_map_operator_calls_setup_emotion_shape_keys():
    from pipeline.character.infrastructure.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object.type = "MESH"
    with patch("pipeline.character.infrastructure.character_operators.setup_emotion_shape_keys", return_value=["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]) as mock_setup:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_setup.assert_called_once_with(context.active_object)


# ── SetupSpriteCamerasOperator ────────────────────────────────────────────────

def test_setup_sprite_cameras_operator_has_correct_bl_idname():
    from pipeline.character.infrastructure.character_operators import SetupSpriteCamerasOperator
    assert SetupSpriteCamerasOperator.bl_idname == "pipeline.setup_sprite_cameras"


def test_setup_sprite_cameras_operator_cancels_if_no_character_name():
    from pipeline.character.infrastructure.character_operators import SetupSpriteCamerasOperator
    op = SetupSpriteCamerasOperator()
    op.character_name = ""
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_setup_sprite_cameras_operator_calls_setup_sprite_cameras():
    from pipeline.character.infrastructure.character_operators import SetupSpriteCamerasOperator
    op = SetupSpriteCamerasOperator()
    op.character_name = "sasha"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.setup_sprite_cameras", return_value=["sasha_front_cam", "sasha_side_cam", "sasha_quarter_cam"]) as mock_setup:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_setup.assert_called_once_with(context.scene, "sasha")


# ── LinkLibraryVFXOperator ────────────────────────────────────────────────────

def test_link_library_vfx_operator_has_correct_bl_idname():
    from pipeline.character.infrastructure.character_operators import LinkLibraryVFXOperator
    assert LinkLibraryVFXOperator.bl_idname == "pipeline.link_library_vfx"


def test_link_library_vfx_operator_cancels_if_unknown_faction():
    from pipeline.character.infrastructure.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "villain"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_link_library_vfx_operator_calls_link_library_vfx():
    from pipeline.character.infrastructure.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "crew"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.link_library_vfx", return_value="data_steam_blue") as mock_link:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_link.assert_called_once_with(context.scene, "crew", "library/devsecops_library.blend")


def test_link_library_vfx_operator_returns_finished_for_corp():
    from pipeline.character.infrastructure.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "corp"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.link_library_vfx", return_value="laser_grid_red"):
        result = op.execute(context)
    assert result == {"FINISHED"}
