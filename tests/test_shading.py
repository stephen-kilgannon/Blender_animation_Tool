from unittest.mock import MagicMock, patch


def test_create_pbr_shader_creates_new_material():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        mock_bpy.data.materials.new.assert_called_once()


def test_create_pbr_shader_enables_nodes():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.use_nodes is True


def test_create_pbr_shader_creates_four_nodes():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.node_tree.nodes.new.call_count == 4


def test_create_pbr_shader_assigns_material_to_obj():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        obj.data.materials.append.assert_called_once_with(mat)


def test_create_pbr_shader_returns_material():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        result = create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert result is mat
