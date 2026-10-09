from unittest.mock import MagicMock, patch

import pytest

from pipeline.draw.adapter import DrawAdapter, FILL_ROLES, OUTLINE_ROLE, STROKE_ROLES
from pipeline.draw.compositor import material_name
from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.draw.palette import build_palette
from pipeline.gp.domain.stroke_spec import StrokeSpec

STYLE = {
    "base_radius_frac": 0.0035,
    "weights": {"silhouette": 1.0, "contour": 0.62, "edge": 0.40, "detail": 0.24},
    "shadow_shift": -0.34,
    "highlight_shift": 0.22,
}


@pytest.fixture(autouse=True)
def _distinct_materials():
    def _new(name):
        mat = MagicMock()
        mat.name = name
        return mat

    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as bpy:
        bpy.data.materials.new.side_effect = _new
        bpy.data.materials.get.return_value = None
        yield bpy


def _palette():
    return build_palette({
        "skin": "#B89870", "hair": "#3D2B1A", "suit": "#2A3447",
        "shirt": "#B8D0E4", "accent": "#00FFFF", "glow": "#00FFFF",
        "line": "#1A1410", "line.warm": "#4A3528",
        "iris": "#6E8E7A", "lip": "#7A5548",
    }, STYLE)


class _FakeDrawing:
    def __init__(self):
        self.strokes = []

    def add_strokes(self, counts):
        for n in counts:
            stroke = MagicMock()
            stroke.points = [MagicMock() for _ in range(n)]
            self.strokes.append(stroke)


class _FakeFrames:
    def __init__(self):
        self._items = []

    def new(self, frame_number):
        frame = MagicMock()
        frame.frame_number = frame_number
        frame.drawing = _FakeDrawing()
        self._items.append(frame)
        return frame

    def __iter__(self):
        return iter(self._items)


class _FakeLayers:
    def __init__(self):
        self._items = []

    def new(self, name):
        layer = MagicMock()
        layer.name = name
        layer.frames = _FakeFrames()
        self._items.append(layer)
        return layer

    def get(self, name):
        return next((l for l in self._items if l.name == name), None)

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)


class _FakeGpData:
    def __init__(self):
        self.materials = []
        self.layers = _FakeLayers()


def _ready():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_materials(gp, _palette())
    adapter.build_layers(gp)
    return gp, adapter, adapter.frames_for(gp, 1)


def _strokes_written(frames):
    return sum(len(f.drawing.strokes) for f in frames.values())


def test_fill_and_stroke_role_sets_partition_the_vocabulary():
    assert set(FILL_ROLES) | set(STROKE_ROLES) == ROLES
    assert not set(FILL_ROLES) & set(STROKE_ROLES)


def test_build_materials_creates_one_per_role():
    gp = _FakeGpData()
    idx = DrawAdapter().build_materials(gp, _palette())
    assert len(idx) == len(ROLES)
    assert len(gp.materials) == len(ROLES)


def test_build_materials_returns_indices_matching_slot_order():
    gp = _FakeGpData()
    idx = DrawAdapter().build_materials(gp, _palette())
    for name, i in idx.items():
        assert gp.materials[i].name == name


def test_material_names_are_the_gp_prefixed_role_names():
    gp = _FakeGpData()
    idx = DrawAdapter().build_materials(gp, _palette())
    assert "GP.Skin" in idx
    assert "GP.Suit.Shadow" in idx
    assert "GP.Line.Warm" in idx


def _by_name():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    return {m.name: m for m in gp.materials}


def test_every_fill_role_fills():
    by_name = _by_name()
    for role in FILL_ROLES:
        assert by_name[material_name(role)].grease_pencil.show_fill is True, role


def test_base_fill_roles_carry_their_own_outline():
    by_name = _by_name()
    for role in OUTLINE_ROLE:
        assert by_name[material_name(role)].grease_pencil.show_stroke is True, role


def test_skin_and_hair_outline_in_the_warm_line_and_garments_in_the_line():
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    palette, by_name = _palette(), _by_name()
    for role in ("skin", "hair"):
        assert by_name[material_name(role)].grease_pencil.color == hex_to_rgba(palette["line.warm"])
    for role in ("suit", "shirt"):
        assert by_name[material_name(role)].grease_pencil.color == hex_to_rgba(palette["line"])


def test_overlay_roles_stroke_in_their_own_colour():
    from pipeline.draw.adapter import OVERLAY_ROLES
    by_name = _by_name()
    assert set(OVERLAY_ROLES) == {r for r in FILL_ROLES
                                  if r.endswith((".shadow", ".hi")) or r == "glow"}
    assert not {"iris", "lip"} & set(OVERLAY_ROLES)
    assert not {"iris", "lip"} & set(OUTLINE_ROLE)
    for role in OVERLAY_ROLES:
        gpm = by_name[material_name(role)].grease_pencil
        assert gpm.show_stroke is True, role
        assert gpm.show_fill is True, role
        assert tuple(gpm.color) == tuple(gpm.fill_color), role


def test_base_fills_keep_their_outline_role():
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    palette, by_name = _palette(), _by_name()
    for role, outline in OUTLINE_ROLE.items():
        assert by_name[material_name(role)].grease_pencil.color == hex_to_rgba(palette[outline])


def test_outline_roles_are_fill_roles_and_point_at_line_roles():
    assert set(OUTLINE_ROLE) <= set(FILL_ROLES)
    assert set(OUTLINE_ROLE.values()) <= set(STROKE_ROLES)


def test_line_roles_stroke_and_do_not_fill():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    by_name = {m.name: m for m in gp.materials}
    for role in STROKE_ROLES:
        mat = by_name[material_name(role)]
        assert mat.grease_pencil.show_stroke is True, role
        assert mat.grease_pencil.show_fill is False, role


def test_an_existing_material_of_the_same_name_is_reused_not_suffixed(_distinct_materials):
    stale = MagicMock()
    stale.name = "GP.Skin"
    _distinct_materials.data.materials.get.side_effect = (
        lambda name: stale if name == "GP.Skin" else None
    )
    gp = _FakeGpData()
    idx = DrawAdapter().build_materials(gp, _palette())
    assert gp.materials[idx["GP.Skin"]] is stale
    assert stale.grease_pencil.show_fill is True
    assert stale.grease_pencil.show_stroke is True
    created = [c.args[0] if c.args else c.kwargs["name"]
               for c in _distinct_materials.data.materials.new.call_args_list]
    assert "GP.Skin" not in created


def test_build_layers_creates_the_eleven_canonical_layers_in_order():
    gp = _FakeGpData()
    DrawAdapter().build_layers(gp)
    assert [l.name for l in gp.layers] == list(LAYER_STACK)


def test_build_layers_is_idempotent():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_layers(gp)
    adapter.build_layers(gp)
    assert len(gp.layers) == len(LAYER_STACK)


def test_build_layers_creates_no_body_part_named_layer():
    gp = _FakeGpData()
    DrawAdapter().build_layers(gp)
    names = {l.name for l in gp.layers}
    assert not names & {"torso", "color", "arm_l", "shoe_r", "head"}


def test_body_shadow_is_semi_transparent_and_garment_shadow_is_opaque():
    gp = _FakeGpData()
    layers = DrawAdapter().build_layers(gp)
    assert layers["body_shadow"].opacity == pytest.approx(0.4)
    assert layers["garment_shadow"].opacity == pytest.approx(1.0)
    assert layers["body_base"].opacity == pytest.approx(1.0)


def test_material_index_finds_a_present_material():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    assert DrawAdapter().material_index(gp, "GP.Suit") >= 0


def test_material_index_raises_on_a_miss_and_never_returns_zero():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    with pytest.raises(KeyError) as exc:
        DrawAdapter().material_index(gp, "GP.Leather")
    assert "GP.Leather" in str(exc.value)
    assert "GP.Suit" in str(exc.value)


def test_material_index_raises_on_an_empty_material_list():
    with pytest.raises(KeyError):
        DrawAdapter().material_index(_FakeGpData(), "GP.Suit")


def test_apply_writes_one_stroke_per_spec():
    gp, adapter, frames = _ready()
    specs = [
        StrokeSpec(points=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0)],
                   material="GP.Suit", line_width=13, cyclic=True,
                   layer="garment_base", taper=0.0),
        StrokeSpec(points=[(0.0, 0.0, 0.0), (0.5, 0.0, 0.5)],
                   material="GP.Line", line_width=5, cyclic=False,
                   layer="line", taper=0.35),
    ]
    adapter.apply(frames, specs, gp)
    assert len(frames["garment_base"].drawing.strokes) == 1
    assert len(frames["line"].drawing.strokes) == 1
    assert _strokes_written(frames) == 2


def test_apply_raises_when_a_spec_names_a_missing_layer():
    gp, adapter, frames = _ready()
    spec = StrokeSpec(points=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
                      material="GP.Suit", line_width=13, cyclic=True,
                      layer="torso", taper=0.0)
    with pytest.raises(KeyError) as exc:
        adapter.apply(frames, [spec], gp)
    assert "torso" in str(exc.value)


def test_apply_raises_when_a_spec_names_a_missing_material():
    gp, adapter, frames = _ready()
    spec = StrokeSpec(points=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
                      material="GP.Leather", line_width=13, cyclic=True,
                      layer="garment_base", taper=0.0)
    with pytest.raises(KeyError):
        adapter.apply(frames, [spec], gp)


def test_frames_for_returns_a_frame_per_layer():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_layers(gp)
    frames = adapter.frames_for(gp, 10)
    assert set(frames) == set(LAYER_STACK)


def test_frames_for_reuses_an_existing_frame_number():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_layers(gp)
    first = adapter.frames_for(gp, 10)
    second = adapter.frames_for(gp, 10)
    assert first["line"] is second["line"]


def test_frames_for_can_key_only_the_named_layers():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_layers(gp)
    frames = adapter.frames_for(gp, 2, layers={"face_features"})
    assert set(frames) == {"face_features"}
    keyed = {layer.name for layer in gp.layers
             if any(f.frame_number == 2 for f in layer.frames)}
    assert keyed == {"face_features"}


def test_the_adapter_is_a_gpadapterbase():
    from pipeline.gp.domain.stroke_spec import GpAdapterBase
    assert isinstance(DrawAdapter(), GpAdapterBase)


def test_trousers_outline_in_the_line_like_every_garment():
    assert OUTLINE_ROLE["trousers"] == "line"
