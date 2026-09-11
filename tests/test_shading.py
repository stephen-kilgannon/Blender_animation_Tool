from unittest.mock import MagicMock, patch, call


def test_create_pbr_shader_creates_new_material():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        mock_bpy.data.materials.new.assert_called_once_with(name="Starship_pbr")


def test_create_pbr_shader_enables_nodes():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.use_nodes is True


def test_create_pbr_shader_creates_four_nodes():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.node_tree.nodes.new.call_args_list == [
            call("ShaderNodeBsdfPrincipled"),
            call("ShaderNodeTexNoise"),
            call("ShaderNodeTexVoronoi"),
            call("ShaderNodeOutputMaterial"),
        ]


def test_create_pbr_shader_assigns_material_to_obj():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        obj.data.materials.append.assert_called_once_with(mat)


def test_create_pbr_shader_returns_material():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        result = create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert result is mat


def test_create_pbr_shader_seeds_are_applied_to_scale_inputs():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "AB"  # ord("A") + ord("B") = 65 + 66 = 131; 131 % 20 + 1 = 12
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        bsdf_node = MagicMock()
        noise_node = MagicMock()
        voronoi_node = MagicMock()
        output_node = MagicMock()
        mat.node_tree.nodes.new.side_effect = [bsdf_node, noise_node, voronoi_node, output_node]
        create_pbr_shader(obj, roughness_seed=0, color_seed=0)
        assert noise_node.inputs["Scale"].default_value == 12
        assert voronoi_node.inputs["Scale"].default_value == 12


def test_create_pbr_shader_wires_nodes_correctly():
    from pipeline.asset.infrastructure.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.asset.infrastructure.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        bsdf_node = MagicMock()
        noise_node = MagicMock()
        voronoi_node = MagicMock()
        output_node = MagicMock()
        mat.node_tree.nodes.new.side_effect = [bsdf_node, noise_node, voronoi_node, output_node]
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        links = mat.node_tree.links
        assert links.new.call_count == 3
        links.new.assert_any_call(noise_node.outputs["Fac"], bsdf_node.inputs["Roughness"])
        links.new.assert_any_call(voronoi_node.outputs["Color"], bsdf_node.inputs["Base Color"])
        links.new.assert_any_call(bsdf_node.outputs["BSDF"], output_node.inputs["Surface"])
