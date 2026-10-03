import pytest

from pipeline.draw.compositor import material_name, sort_key
from pipeline.draw.types import Path, Vec3


def _path(role="suit", weight="contour", hint="garment", depth=0.0, closed=True):
    return Path(points=(Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(1, 0, 1)),
                closed=closed, role=role, weight=weight,
                layer_hint=hint, depth=depth)


def test_material_name_is_title_cased_with_a_gp_prefix():
    assert material_name("skin") == "GP.Skin"
    assert material_name("suit") == "GP.Suit"


def test_material_name_keeps_dotted_qualifiers():
    assert material_name("skin.shadow") == "GP.Skin.Shadow"
    assert material_name("hair.hi") == "GP.Hair.Hi"


def test_material_name_handles_the_warm_line_role():
    assert material_name("line.warm") == "GP.Line.Warm"


def test_material_name_is_deterministic():
    assert material_name("suit.shadow") == material_name("suit.shadow")


def test_material_name_rejects_an_unknown_role():
    with pytest.raises(KeyError):
        material_name("leather")


def test_sort_key_orders_by_the_layer_stack_first():
    body = _path(hint="body", weight="contour", depth=-5.0)
    garment = _path(hint="garment", weight="contour", depth=5.0)
    assert sort_key(body) < sort_key(garment)


def test_sort_key_puts_farther_paths_first_within_a_layer():
    near = _path(depth=-1.0)
    far = _path(depth=3.0)
    assert sort_key(far) < sort_key(near)


def test_sort_key_is_a_tuple_of_comparable_scalars():
    key = sort_key(_path())
    assert isinstance(key, tuple)
    assert all(isinstance(k, (int, float)) for k in key)


def test_sorting_a_mixed_list_groups_by_layer():
    from pipeline.draw.constants import LAYER_STACK
    from pipeline.draw.compositor import layer_for
    paths = [
        _path(hint="fx", role="glow", weight="detail"),
        _path(hint="body", role="skin", weight="silhouette"),
        _path(hint="garment", role="suit", weight="contour"),
    ]
    ordered = sorted(paths, key=sort_key)
    indices = [LAYER_STACK.index(layer_for(p.layer_hint, p.weight, p.role))
               for p in ordered]
    assert indices == sorted(indices)
