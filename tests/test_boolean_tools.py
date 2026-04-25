import sys
from unittest.mock import MagicMock, call


def _make_modifier(name, mod_type):
    m = MagicMock()
    m.name = name
    m.type = mod_type
    return m


def test_apply_booleans_applies_only_boolean_modifiers():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    bpy.ops.object.modifier_apply.reset_mock()
    obj = MagicMock()
    bool_mod = _make_modifier("Boolean", "BOOLEAN")
    solid_mod = _make_modifier("Solidify", "SOLIDIFY")
    obj.modifiers = [bool_mod, solid_mod]

    count = apply_booleans(obj)

    bpy.ops.object.modifier_apply.assert_called_once_with(modifier="Boolean")
    assert count == 1


def test_apply_booleans_returns_zero_when_no_booleans():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    bpy.ops.object.modifier_apply.reset_mock()
    obj = MagicMock()
    obj.modifiers = [_make_modifier("Solidify", "SOLIDIFY")]

    count = apply_booleans(obj)

    bpy.ops.object.modifier_apply.assert_not_called()
    assert count == 0


def test_apply_booleans_sets_object_active():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    obj.modifiers = []

    apply_booleans(obj)

    assert bpy.context.view_layer.objects.active is obj


def test_create_proxy_names_proxy_with_suffix():
    from pipeline.boolean_tools import create_proxy
    bpy = sys.modules["bpy"]
    bpy.data.objects.new.reset_mock()
    obj = MagicMock()
    obj.name = "Starship_Hull"

    create_proxy(obj)

    name_arg = bpy.data.objects.new.call_args[0][0]
    assert name_arg == "Starship_Hull_proxy"


def test_create_proxy_adds_decimate_modifier_with_ratio():
    from pipeline.boolean_tools import create_proxy
    bpy = sys.modules["bpy"]
    bpy.data.objects.new.reset_mock()
    obj = MagicMock()
    obj.name = "Hull"
    proxy = bpy.data.objects.new.return_value

    create_proxy(obj, ratio=0.25)

    proxy.modifiers.new.assert_called_once_with(name="Decimate", type="DECIMATE")
    assert proxy.modifiers.new.return_value.ratio == 0.25
