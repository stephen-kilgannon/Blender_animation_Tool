from unittest.mock import MagicMock, patch


def test_create_pbr_shader_operator_has_correct_bl_idname():
    from pipeline.render.infrastructure.render_operators import CreatePBRShaderOperator
    assert CreatePBRShaderOperator.bl_idname == "pipeline.create_pbr_shader"


def test_create_pbr_shader_operator_cancels_if_no_active_object():
    from pipeline.render.infrastructure.render_operators import CreatePBRShaderOperator
    op = CreatePBRShaderOperator()
    op.roughness_seed = 0
    op.color_seed = 0
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_pbr_shader_operator_calls_create_pbr_shader():
    from pipeline.render.infrastructure.render_operators import CreatePBRShaderOperator
    op = CreatePBRShaderOperator()
    op.roughness_seed = 5
    op.color_seed = 3
    context = MagicMock()
    with patch("pipeline.render.infrastructure.render_operators.create_pbr_shader") as mock_create:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_create.assert_called_once_with(
        context.active_object,
        roughness_seed=5,
        color_seed=3,
    )


def test_set_render_settings_operator_has_correct_bl_idname():
    from pipeline.render.infrastructure.render_operators import SetRenderSettingsOperator
    assert SetRenderSettingsOperator.bl_idname == "pipeline.set_render_settings"


def test_set_render_settings_operator_execute_returns_finished():
    from pipeline.render.infrastructure.render_operators import SetRenderSettingsOperator
    op = SetRenderSettingsOperator()
    op.engine = "CYCLES"
    op.resolution_x = 1920
    op.resolution_y = 1080
    op.frame_start = 1
    op.frame_end = 250
    op.output_path = "//render/"
    op.file_format = "PNG"
    context = MagicMock()
    with patch("pipeline.render.infrastructure.render_operators.set_render_settings") as mock_set:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_set.assert_called_once_with(
        context.scene,
        engine="CYCLES",
        resolution_x=1920,
        resolution_y=1080,
        frame_start=1,
        frame_end=250,
        output_path="//render/",
        file_format="PNG",
    )
