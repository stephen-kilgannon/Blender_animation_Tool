import sys
import pytest
from unittest.mock import MagicMock


def test_get_evaluated_object_calls_evaluated_get_with_depsgraph():
    from pipeline.shared.infrastructure.depsgraph import get_evaluated_object
    obj = MagicMock()
    depsgraph = MagicMock()
    result = get_evaluated_object(obj, depsgraph=depsgraph)
    obj.evaluated_get.assert_called_once_with(depsgraph)
    assert result is obj.evaluated_get.return_value


def test_get_evaluated_object_fetches_depsgraph_from_context_when_none():
    from pipeline.shared.infrastructure.depsgraph import get_evaluated_object
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    get_evaluated_object(obj)
    bpy.context.evaluated_depsgraph_get.assert_called()


def test_with_evaluated_mesh_returns_callback_result():
    from pipeline.shared.infrastructure.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    sentinel = object()
    result = with_evaluated_mesh(obj, lambda obj_eval, mesh: sentinel)
    assert result is sentinel


def test_with_evaluated_mesh_calls_to_mesh_clear_on_success():
    from pipeline.shared.infrastructure.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    obj_eval = obj.evaluated_get.return_value
    with_evaluated_mesh(obj, lambda o, m: None)
    obj_eval.to_mesh_clear.assert_called_once()


def test_with_evaluated_mesh_calls_to_mesh_clear_on_exception():
    """Safety: temporary mesh must be freed even when the callback raises."""
    from pipeline.shared.infrastructure.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    obj_eval = obj.evaluated_get.return_value

    def bad_callback(o, m):
        raise RuntimeError("simulated callback failure")

    with pytest.raises(RuntimeError, match="simulated callback failure"):
        with_evaluated_mesh(obj, bad_callback)

    obj_eval.to_mesh_clear.assert_called_once()
