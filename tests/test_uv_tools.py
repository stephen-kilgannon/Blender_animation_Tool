import sys
from unittest.mock import MagicMock, patch


def test_estimate_texel_density_basic_calculation():
    from pipeline.uv_tools import estimate_texel_density
    # 50% UV coverage, 100 world units², 1024px texture
    result = estimate_texel_density(0.5, 100.0, texture_size=1024)
    assert abs(result - (0.5 * 1024 * 1024 / 100.0)) < 0.001


def test_estimate_texel_density_returns_zero_for_zero_world_area():
    from pipeline.uv_tools import estimate_texel_density
    assert estimate_texel_density(0.5, 0.0, texture_size=1024) == 0.0


def test_smart_unwrap_selected_returns_count_of_processed_objects():
    from pipeline.uv_tools import smart_unwrap_selected
    obj1, obj2 = MagicMock(), MagicMock()
    count = smart_unwrap_selected([obj1, obj2])
    assert count == 2


def test_smart_unwrap_selected_calls_smart_project_for_each_object():
    from pipeline.uv_tools import smart_unwrap_selected
    import sys
    bpy = sys.modules["bpy"]
    with patch.object(bpy.ops.uv, "smart_project") as mock_sp:
        obj = MagicMock()
        smart_unwrap_selected([obj])
    mock_sp.assert_called_once()


def test_find_overdense_returns_only_objects_above_threshold():
    from pipeline import uv_tools
    obj_high = MagicMock()
    obj_low = MagicMock()

    # Patch internal helpers so we control the density inputs precisely
    with patch.object(uv_tools, "_uv_coverage", side_effect=[1.0, 0.001]):
        with patch.object(uv_tools, "_world_area", side_effect=[1.0, 1000.0]):
            # obj_high: 1.0 * 100² / 1.0 = 10000 (above 5000)
            # obj_low:  0.001 * 100² / 1000.0 = 0.01 (below 5000)
            result = uv_tools.find_overdense_objects(
                [obj_high, obj_low], texture_size=100, max_density=5000.0
            )

    assert len(result) == 1
    assert result[0][0] is obj_high
    assert result[0][1] > 5000.0
