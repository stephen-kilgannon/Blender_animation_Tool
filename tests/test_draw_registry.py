from unittest.mock import MagicMock, patch
from dataclasses import dataclass
from pipeline.draw_registry import draw_look, DRAW_REGISTRY
from pipeline.stroke_spec import StrokeSpec

@dataclass(frozen=True)
class _MockParams:
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls()

def _mock_draw_fn(lm, params):
    return [StrokeSpec(points=[(0,0,0)], material="GP.Suit")]

def test_draw_look_dispatches_registered_piece():
    calls = []
    def tracking_fn(lm, params):
        calls.append(True)
        return []

    with patch.dict("pipeline.draw_registry.DRAW_REGISTRY",
                    {"test_piece": (_MockParams, tracking_fn)}):
        mock_frame   = MagicMock()
        mock_gp_data = MagicMock()
        mock_gp_data.materials = []
        draw_look(mock_frame, {}, {}, {"pieces": ["test_piece"]}, mock_gp_data)

    assert len(calls) == 1

def test_draw_look_skips_unknown_piece(capsys):
    draw_look(MagicMock(), {}, {}, {"pieces": ["does_not_exist"]}, MagicMock())
    assert "Unknown piece" in capsys.readouterr().out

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

    with patch.dict("pipeline.draw_registry.DRAW_REGISTRY", {"p": (_P, fn)}):
        draw_look(MagicMock(), {}, {},
                  {"pieces": [{"type": "p", "params": {"custom_key": 42}}]},
                  MagicMock())

    assert len(calls) == 1
    assert captured_overrides.get("custom_key") == 42

def test_draw_registry_is_dict():
    assert isinstance(DRAW_REGISTRY, dict)
