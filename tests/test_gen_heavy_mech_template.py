from unittest.mock import patch, MagicMock


def test_build_template_saves_file():
    with patch("pipeline.character.infrastructure.gen_heavy_mech_template.bpy") as mock_bpy, \
         patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_gp_bpy:
        mock_bpy.context.active_object = MagicMock()
        mock_bpy.data.collections.new.return_value = MagicMock()
        mock_gp_bpy.data.materials.new.return_value = MagicMock()
        mock_gp_bpy.data.materials.create_gpencil_data.return_value = None
        from pipeline.character.infrastructure.gen_heavy_mech_template import build_template
        build_template("library/heavy_mech_template.blend")
        mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(
            filepath="library/heavy_mech_template.blend"
        )


def test_layer_order_defined():
    from pipeline.character.infrastructure.gen_heavy_mech_template import LAYER_ORDER
    assert "fill.chassis" in LAYER_ORDER
    assert "outline" in LAYER_ORDER
