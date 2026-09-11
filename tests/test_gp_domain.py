from pipeline.gp.domain.stroke_spec import StrokeSpec, GpAdapterBase


def test_stroke_spec_is_pure_python():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="outline")
    assert spec.material == "outline"
    assert spec.line_width == 25


def test_gp_adapter_base_is_abstract():
    import pytest
    with pytest.raises(TypeError):
        GpAdapterBase()
