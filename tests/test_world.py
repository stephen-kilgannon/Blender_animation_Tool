from types import SimpleNamespace
from unittest.mock import MagicMock

from pipeline.shared.infrastructure.world import FLAT_GREY, set_flat_background


def _node(kind):
    return SimpleNamespace(
        type=kind,
        inputs={"Color": SimpleNamespace(default_value=None),
                "Strength": SimpleNamespace(default_value=None)},
        outputs={"Background": object()},
    )


def _world(with_background=True):
    background, output = _node("BACKGROUND"), _node("OUTPUT_WORLD")
    output.inputs["Surface"] = object()
    nodes = MagicMock()
    present = [background, output] if with_background else [output]
    nodes.__iter__ = lambda self: iter(present)
    nodes.new.return_value = background
    world = SimpleNamespace(color=None, node_tree=SimpleNamespace(nodes=nodes, links=MagicMock()))
    return world, background


def test_the_background_node_carries_the_flat_grey():
    world, background = _world()
    set_flat_background(world)
    assert tuple(background.inputs["Color"].default_value) == (*FLAT_GREY, 1.0)


def test_the_background_strength_is_one():
    world, background = _world()
    set_flat_background(world)
    assert background.inputs["Strength"].default_value == 1.0


def test_the_viewport_colour_matches_the_render_colour():
    world, _ = _world()
    set_flat_background(world)
    assert tuple(world.color) == FLAT_GREY


def test_a_world_without_a_background_node_gets_one_linked_to_the_output():
    world, _ = _world(with_background=False)
    set_flat_background(world)
    world.node_tree.nodes.new.assert_called_once_with("ShaderNodeBackground")
    world.node_tree.links.new.assert_called_once()


def test_the_flat_grey_is_the_linear_value_of_the_reference_grey():
    assert FLAT_GREY == (0.2, 0.2, 0.2)
