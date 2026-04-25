import sys
import math
from unittest.mock import MagicMock


def _make_target(name, poly_centers):
    """Return a mock target object with the given face centers."""
    target = MagicMock()
    target.name = name
    polys = []
    for center in poly_centers:
        p = MagicMock()
        p.center = center
        polys.append(p)
    mesh = MagicMock()
    mesh.polygons = polys
    target.evaluated_get.return_value.to_mesh.return_value = mesh
    return target


def _make_detail_coll(obj_names):
    """Return a mock collection with one MagicMock object per name."""
    coll = MagicMock()
    objs = []
    for n in obj_names:
        o = MagicMock()
        o.name = n
        o.data = MagicMock()
        objs.append(o)
    coll.objects = objs
    return coll


def test_greebify_returns_empty_when_collection_has_no_objects():
    from pipeline.greebling import greebify
    target = _make_target("hull", [(0.0, 0.0, 0.0)])
    coll = MagicMock()
    coll.objects = []
    assert greebify(target, coll) == []


def test_greebify_creates_one_instance_per_face():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    created = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: created.append(m) or m)(MagicMock())

    target = _make_target("hull", [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0)])
    coll = _make_detail_coll(["gear"])

    result = greebify(target, coll)

    bpy.data.objects.new.side_effect = None
    assert len(result) == 3


def test_greebify_scale_within_bounds():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    instances = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: instances.append(m) or m)(MagicMock())

    target = _make_target("hull", [(float(i), 0.0, 0.0) for i in range(10)])
    coll = _make_detail_coll(["rivet"])

    greebify(target, coll, min_scale=0.5, max_scale=1.5)

    bpy.data.objects.new.side_effect = None
    for inst in instances:
        s = inst.scale[0]
        assert 0.5 <= s <= 1.5, f"scale {s} out of [0.5, 1.5]"


def test_greebify_xy_rotation_clamped():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    instances = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: instances.append(m) or m)(MagicMock())

    target = _make_target("hull", [(float(i), 0.0, 0.0) for i in range(20)])
    coll = _make_detail_coll(["panel"])
    clamp_deg = 30.0
    clamp_rad = math.radians(clamp_deg)

    greebify(target, coll, rot_clamp_deg=clamp_deg)

    bpy.data.objects.new.side_effect = None
    for inst in instances:
        rx, ry, rz = inst.rotation_euler
        assert -clamp_rad <= rx <= clamp_rad, f"rx={rx} outside ±{clamp_rad}"
        assert -clamp_rad <= ry <= clamp_rad, f"ry={ry} outside ±{clamp_rad}"


def test_greebify_is_reproducible_with_same_object_name():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]

    poly_centers = [(0.0, 0.0, 0.0)]
    coll = _make_detail_coll(["bolt"])

    scales = []
    for _ in range(2):
        inst = MagicMock()
        bpy.data.objects.new.side_effect = lambda n, d, _inst=inst: _inst
        target = _make_target("hull_same_name", poly_centers)
        greebify(target, coll)
        scales.append(inst.scale)

    bpy.data.objects.new.side_effect = None
    assert scales[0] == scales[1], "Same object name must produce same scale"
