from unittest.mock import MagicMock, patch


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
