from unittest.mock import MagicMock, patch
from dataclasses import dataclass
import pytest
from pipeline.gp.application.draw_registry import draw_look, DRAW_REGISTRY
from pipeline.gp.domain.stroke_spec import StrokeSpec

@dataclass(frozen=True)
class _MockParams:
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls()

def _mock_draw_fn(lm, params):
    return [StrokeSpec(points=[(0,0,0)], material="GP.Suit")]

def _mock_layers():
    return {"color": MagicMock(), "shadow": MagicMock()}

def test_draw_look_dispatches_registered_piece():
    calls = []
    def tracking_fn(lm, params):
        calls.append(True)
        return []

    with patch.dict("pipeline.gp.application.draw_registry.DRAW_REGISTRY",
                    {"test_piece": (_MockParams, tracking_fn)}):
        mock_gp_data = MagicMock()
        mock_gp_data.materials = []
        draw_look(_mock_layers(), {}, {}, {"pieces": ["test_piece"]}, mock_gp_data)

    assert len(calls) == 1

def test_draw_look_skips_unknown_piece():
    look = {"pieces": ["does_not_exist"], "colors": {}}
    with pytest.raises(ValueError, match="Unknown costume piece"):
        draw_look(_mock_layers(), {}, {}, look, MagicMock())

def test_draw_look_raises_on_unknown_piece():
    look = {"pieces": ["not_a_real_piece"], "colors": {}}
    with pytest.raises(ValueError, match="Unknown costume piece"):
        draw_look({}, {}, {}, look, MagicMock())

def test_draw_look_supports_dict_piece_entry():
    calls = []
    captured_overrides = {}

    @dataclass(frozen=True)
    class _P:
        @classmethod
        def resolve(cls, anatomy, colors, overrides={}):
            captured_overrides.update(overrides)
            return cls()

    def fn(lm, params):
        calls.append(True)
        return []

    with patch.dict("pipeline.gp.application.draw_registry.DRAW_REGISTRY", {"p": (_P, fn)}):
        draw_look(_mock_layers(), {}, {},
                  {"pieces": [{"type": "p", "params": {"custom_key": 42}}]},
                  MagicMock())

    assert len(calls) == 1
    assert captured_overrides.get("custom_key") == 42

def test_draw_registry_is_dict():
    assert isinstance(DRAW_REGISTRY, dict)

def test_draw_look_accepts_layers_dict():
    from pipeline.gp.application.draw_registry import draw_look
    import inspect
    sig = inspect.signature(draw_look)
    params = list(sig.parameters.keys())
    assert params[0] == "layers", f"First param must be 'layers', got {params[0]!r}"
    assert "frame" not in params, "draw_look must not accept 'frame' param"
