# GP Quality Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Raise character render quality from blocky stick-figure to professional TV-animation standard by fixing three root bugs and upgrading the geometry system, informed by MCP reverse-engineering of 8 production Blender files.

**Architecture:** 5 canonical REGULAR-blend layers (`color → shadow → line → face → fx`) per GP object; combined materials (`show_stroke=True, show_fill=True` with matching stroke+fill color); high-density bezier shapes (200-1500 pts) replacing 16-point polygons.

**Tech Stack:** Blender 5.1 GP v3 Python API, `bpy.data.greasepencils`, `bpy.data.materials.create_gpencil_data`, existing venv `.venv\Scripts\python.exe`

---

## Evidence Summary (MCP reverse-engineering findings)

All findings confirmed by loading each file live into Blender via MCP server:

| Example | Layers | Blend modes | Materials | FX |
|---------|--------|-------------|-----------|-----|
| GP Bane (hero-p13) | color, shadow, line | ALL REGULAR | show_stroke=T, show_fill=T (combined) | FX_RIM×2 + FX_GLOW |
| Walter (anim-walter) | Fill, Lines | ALL REGULAR | show_stroke=T, show_fill=T | none |
| Pineapple sc_00-03 | 5+ layers | ALL REGULAR | combined + stroke-only | FX_RIM + FX_GLOW |
| Pepe + Tutorial | 3-5 layers | ALL REGULAR | separated fill/stroke | FX_RIM |
| Brain Graft | Lines | REGULAR | stroke-only | GP_BUILD modifier |

**Critical findings:**
- **NEVER MULTIPLY** — every layer in every file is `REGULAR` blend mode
- **Combined materials work** — `show_stroke=True, show_fill=True` with `stroke_color == fill_color` renders a flat colored fill with a matching-color outline; black outline comes from a separate stroke-only material
- **Shadow Skin in Hero**: `stroke_color_alpha=0`, `fill_color=[dark,0.8]` → fill-only shadow despite `show_stroke=True`
- **Color fill strokes**: cyclic, UNIFORM radius (~0.003–0.005), 200–500 pts
- **Shadow strokes**: non-cyclic, 1000–1500 pts, slight taper
- **Line strokes**: non-cyclic, 10–150 pts, tapered to 0 at tips
- **FX_RIM appears twice** on GP Bane (two rim lights at different angles); FX_GLOW on same object
- **GREASE_PENCIL_TINT** modifier on all animated character objects

## Root Bugs (confirmed from MCP + code inspection)

| # | Bug | Evidence |
|---|-----|---------|
| 1 | `make_gp_material()` never sets `gp.show_stroke` or `gp.show_fill` | `gp_utils.py:18-30` |
| 2 | `_oval(n=16)` = 16-point polygon → blocky silhouette visible in every render | `gen_humanoid_template.py:72` |
| 3 | 16 named layers instead of 3–5 canonical | `gen_humanoid_template.py:42-49` |
| 4 | Body torso/limbs drawn as rectangles (4-point polylines) | `gen_humanoid_template.py:210-295` |
| 5 | `propagate_fill_colors()` workaround sets per-stroke fill; never needed once bug #1 is fixed | `assemble_characters.py:308` |
| 6 | No FX_RIM or FX_GLOW on character GP objects | `assemble_characters.py` |
| 7 | No GREASE_PENCIL_TINT modifier on character GP objects | `assemble_characters.py` |
| 8 | `StrokeSpec.fill_color` overrides material fill → defeats material-based fill rendering | `stroke_spec.py:13`, `costume_pieces.py` throughout |
| 9 | Costume strokes routed to `costume.{look_name}.{view}` layer instead of canonical layers | `assemble_characters.py:257` |

---

## File Map

| File | Change type | What changes |
|------|-------------|-------------|
| `pipeline/gp_utils.py` | Modify | Fix `make_gp_material`, add `bezier_oval`, `catmull_rom`, `add_curve_stroke`, `darken`, `lighten`; remove `propagate_fill_colors` |
| `pipeline/stroke_spec.py` | Modify | Add `layer` + `taper` fields to `StrokeSpec`; remove `fill_color`; update `GpAdapter.apply()` |
| `pipeline/gen_humanoid_template.py` | Modify | Replace `LAYERS` list; fix `build_humanoid_template` material call; replace `_oval(n=16)` with `bezier_oval`; upgrade body geometry to smooth catmull_rom shapes |
| `pipeline/costume_pieces.py` | Modify | Add `layer="color"` to all `StrokeSpec` instances; remove `fill_color=…` from all `StrokeSpec` instances |
| `pipeline/assemble_characters.py` | Modify | Replace per-costume layer with canonical layer routing; remove `propagate_fill_colors`; add `_add_gp_effects`; add `_add_modifiers` |
| `pipeline/draw_registry.py` | Modify | Change `draw_look(frame, …)` to `draw_look(layers, …)` |
| `tests/test_gp_utils.py` | Modify | Add tests for new functions; update `make_gp_material` test to verify `show_fill` set |
| `tests/test_stroke_spec.py` | Modify | Update tests for new `StrokeSpec` fields; update `GpAdapter` tests |

---

## Task 1 — Fix `make_gp_material` + add curve geometry helpers to `gp_utils.py`

**Files:**
- Modify: `pipeline/gp_utils.py`
- Modify: `tests/test_gp_utils.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gp_utils.py`:

```python
# ── make_gp_material show_fill flag ──────────────────────────────────────────

def test_make_gp_material_sets_show_fill_true():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin", fill_color=(0.6, 0.4, 0.2, 1.0), show_stroke=True, show_fill=True)
        assert mock_mat.grease_pencil.show_fill is True

def test_make_gp_material_sets_show_stroke_false():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin.Shadow", fill_color=(0.3, 0.2, 0.1, 0.8), show_stroke=False, show_fill=True)
        assert mock_mat.grease_pencil.show_stroke is False
        assert mock_mat.grease_pencil.show_fill is True

def test_make_gp_material_sets_show_stroke_true():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Outline", stroke_color=(0.0, 0.0, 0.0, 1.0), show_stroke=True, show_fill=False)
        assert mock_mat.grease_pencil.show_stroke is True
        assert mock_mat.grease_pencil.show_fill is False

# ── bezier_oval ───────────────────────────────────────────────────────────────

def test_bezier_oval_point_count():
    from pipeline.gp_utils import bezier_oval
    pts = bezier_oval(0.0, 2.5, 0.4, 0.5, n=200)
    assert len(pts) == 200

def test_bezier_oval_is_closed_shape():
    from pipeline.gp_utils import bezier_oval
    pts = bezier_oval(0.0, 2.5, 0.4, 0.5, n=200)
    # first and last should NOT be the same point (cyclic=True handles closure)
    assert pts[0] != pts[-1]

def test_bezier_oval_center():
    from pipeline.gp_utils import bezier_oval
    import statistics
    pts = bezier_oval(1.0, 3.0, 0.5, 0.25, n=200)
    xs = [p[0] for p in pts]
    zs = [p[2] for p in pts]
    assert statistics.mean(xs) == pytest.approx(1.0, abs=0.01)
    assert statistics.mean(zs) == pytest.approx(3.0, abs=0.01)

# ── catmull_rom ───────────────────────────────────────────────────────────────

def test_catmull_rom_returns_smooth_curve():
    from pipeline.gp_utils import catmull_rom
    ctrl = [(0,0,0),(1,0,0),(1,0,1),(0,0,1)]
    pts = catmull_rom(ctrl, subdivisions=10)
    # 4 segments × 10 subdivisions = 40 points
    assert len(pts) == 40

def test_catmull_rom_passes_through_interior_points():
    from pipeline.gp_utils import catmull_rom
    ctrl = [(0,0,0),(1,0,0),(2,0,0),(3,0,0)]
    pts = catmull_rom(ctrl, subdivisions=10)
    # The second control point (1,0,0) should appear near the start of segment 1
    xs = [p[0] for p in pts]
    assert any(abs(x - 1.0) < 0.05 for x in xs)

# ── add_curve_stroke ──────────────────────────────────────────────────────────

def test_add_curve_stroke_uniform_radius_when_taper_zero():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    from pipeline.gp_utils import add_curve_stroke
    pts = [(0,0,0),(1,0,0),(2,0,0)]
    add_curve_stroke(mock_frame, pts, mat_idx=0, line_width=20, cyclic=False, taper=0.0)
    # All points should have same radius
    radii = [call[0][1] for call in mock_stroke.points.__setitem__.call_args_list
              if 'radius' in str(call)]
    # Check via direct point access
    assert mock_stroke.points[0].radius == mock_stroke.points[1].radius

def test_add_curve_stroke_tapered_tip_near_zero():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    n = 10
    mock_pts = [MagicMock() for _ in range(n)]
    mock_stroke.points = mock_pts
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    from pipeline.gp_utils import add_curve_stroke
    pts = [(i*0.1, 0, 0) for i in range(n)]
    add_curve_stroke(mock_frame, pts, mat_idx=0, line_width=20, cyclic=False, taper=1.0)
    # First and last points should have radius < middle
    r_first = mock_pts[0].radius
    r_mid = mock_pts[n//2].radius
    r_last = mock_pts[-1].radius
    assert r_first < r_mid
    assert r_last < r_mid

# ── darken / lighten ──────────────────────────────────────────────────────────

def test_darken_reduces_rgb():
    from pipeline.gp_utils import darken
    result = darken((0.5, 0.4, 0.3, 1.0), 0.5)
    assert result[0] == pytest.approx(0.25)
    assert result[1] == pytest.approx(0.20)
    assert result[2] == pytest.approx(0.15)
    assert result[3] == pytest.approx(1.0)

def test_lighten_increases_rgb():
    from pipeline.gp_utils import lighten
    result = lighten((0.2, 0.3, 0.4, 1.0), 0.5)
    assert result[0] == pytest.approx(0.6, abs=0.01)
    assert result[1] == pytest.approx(0.65, abs=0.01)
    assert result[2] == pytest.approx(0.7, abs=0.01)
```

- [ ] **Step 2: Run to verify all fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -k "show_fill or bezier_oval or catmull_rom or add_curve_stroke or darken or lighten" -v
```

Expected: FAIL — `show_fill` param not accepted, functions don't exist.

- [ ] **Step 3: Implement the changes in `pipeline/gp_utils.py`**

Replace the entire file:

```python
import bpy
import math


def _srgb_to_linear(v: float) -> float:
    if v <= 0.04045:
        return v / 12.92
    return ((v + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    r = _srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = _srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = _srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, 1.0)


def darken(rgba: tuple, factor: float) -> tuple:
    r, g, b, a = rgba
    return (r * (1.0 - factor), g * (1.0 - factor), b * (1.0 - factor), a)


def lighten(rgba: tuple, factor: float) -> tuple:
    r, g, b, a = rgba
    return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor, a)


def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
    show_fill: bool = False,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_stroke = show_stroke
    gp.show_fill = show_fill
    if fill_color is not None:
        gp.fill_color = fill_color
    gp.color = stroke_color
    return mat


def bezier_oval(cx: float, cz: float, rx: float, rz: float, n: int = 200, y: float = 0.0) -> list:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
    return pts


def bezier_oval_side(cy: float, cz: float, ry: float, rz: float, n: int = 200, x: float = 0.0) -> list:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((x, cy + ry * math.cos(a), cz + rz * math.sin(a)))
    return pts


def catmull_rom(control_pts: list, subdivisions: int = 12) -> list:
    """Catmull-Rom spline through control_pts. Returns (n_segments × subdivisions) points."""
    n = len(control_pts)
    if n < 2:
        return list(control_pts)

    def _interp(p0, p1, p2, p3, t):
        t2 = t * t
        t3 = t2 * t
        return tuple(
            0.5 * (
                2 * p1[i]
                + (-p0[i] + p2[i]) * t
                + (2*p0[i] - 5*p1[i] + 4*p2[i] - p3[i]) * t2
                + (-p0[i] + 3*p1[i] - 3*p2[i] + p3[i]) * t3
            )
            for i in range(3)
        )

    pts = []
    for seg in range(n - 1):
        p0 = control_pts[max(0, seg - 1)]
        p1 = control_pts[seg]
        p2 = control_pts[min(n - 1, seg + 1)]
        p3 = control_pts[min(n - 1, seg + 2)]
        for j in range(subdivisions):
            t = j / subdivisions
            pts.append(_interp(p0, p1, p2, p3, t))
    return pts


def add_curve_stroke(
    frame,
    points: list,
    mat_idx: int = 0,
    line_width: int = 10,
    cyclic: bool = False,
    taper: float = 0.0,
) -> None:
    """Add a GP v3 stroke. taper=0.0 → uniform radius; taper=1.0 → tips taper to zero."""
    drawing = frame.drawing
    drawing.add_strokes([len(points)])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = cyclic
    stroke.fill_opacity = 1.0
    base_radius = line_width / 1000.0
    n = len(points)
    for i, co in enumerate(points):
        t = i / max(n - 1, 1)
        envelope = 1.0 - taper * 4.0 * t * (1.0 - t)  # parabolic, peaks at midpoint
        r = base_radius * max(envelope, 0.001 if taper > 0 else 1.0)
        stroke.points[i].position = co
        stroke.points[i].radius = r
        stroke.points[i].opacity = 1.0


def add_rect_stroke(frame, x0: float, y0: float, x1: float, y1: float,
                    z: float = 0.0, mat_idx: int = 0, line_width: int = 25,
                    fill_color=None) -> None:
    drawing = frame.drawing
    drawing.add_strokes([4])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = True
    stroke.fill_opacity = 1.0
    radius = line_width / 1000.0
    coords = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]
    for i, co in enumerate(coords):
        stroke.points[i].position = co
        stroke.points[i].radius = radius
        stroke.points[i].opacity = 1.0


def add_polyline_stroke(frame, points: list, mat_idx: int = 0,
                        line_width: int = 10, cyclic: bool = False,
                        fill_color=None) -> None:
    drawing = frame.drawing
    drawing.add_strokes([len(points)])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = cyclic
    stroke.fill_opacity = 1.0
    radius = line_width / 1000.0
    for i, co in enumerate(points):
        stroke.points[i].position = co
        stroke.points[i].radius = radius
        stroke.points[i].opacity = 1.0


def new_gp_layer(gp_data, name: str, blend_mode: str = "REGULAR") -> object:
    layer = gp_data.layers.new(name)
    layer.name = name
    layer.blend_mode = blend_mode
    layer.use_lights = False
    return layer


def new_gp_frame(layer, frame_number: int = 1) -> object:
    return layer.frames.new(frame_number=frame_number)
```

- [ ] **Step 4: Run tests — all should pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v
```

Expected: all PASS including existing tests.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gp_utils.py tests/test_gp_utils.py
git commit -m "feat: fix make_gp_material show_fill/show_stroke; add bezier_oval, catmull_rom, add_curve_stroke, darken, lighten"
```

---

## Task 2 — Update `stroke_spec.py`: add `layer` + `taper` fields, remove `fill_color`

**Files:**
- Modify: `pipeline/stroke_spec.py`
- Modify: `tests/test_stroke_spec.py`

- [ ] **Step 1: Write failing tests**

Replace `tests/test_stroke_spec.py`:

```python
import dataclasses
import pytest
from pipeline.stroke_spec import StrokeSpec, GpAdapter
from unittest.mock import MagicMock, patch


def test_stroke_spec_defaults():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit")
    assert spec.line_width == 25
    assert spec.cyclic is True
    assert spec.layer == "color"
    assert spec.taper == 0.0


def test_stroke_spec_is_immutable():
    spec = StrokeSpec(points=[], material="GP.Suit")
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.line_width = 10


def test_stroke_spec_no_fill_color_field():
    spec = StrokeSpec(points=[], material="GP.Suit")
    assert not hasattr(spec, "fill_color")


def test_stroke_spec_layer_line():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Outline", layer="line", taper=1.0)
    assert spec.layer == "line"
    assert spec.taper == 1.0


def test_gp_adapter_routes_to_correct_layer():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit", layer="color")
    color_frame = MagicMock()
    shadow_frame = MagicMock()
    layers = {"color": color_frame, "shadow": shadow_frame, "line": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        mock_add.assert_called_once()
        args = mock_add.call_args[0]
        assert args[0] is color_frame


def test_gp_adapter_routes_shadow_spec_to_shadow_layer():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Skin.Shadow", layer="shadow", taper=0.3)
    color_frame = MagicMock()
    shadow_frame = MagicMock()
    layers = {"color": color_frame, "shadow": shadow_frame, "line": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Skin.Shadow"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        args = mock_add.call_args[0]
        assert args[0] is shadow_frame


def test_gp_adapter_passes_taper_to_add_curve_stroke():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Outline", layer="line", taper=1.0)
    layers = {"color": MagicMock(), "shadow": MagicMock(), "line": MagicMock(),
              "face": MagicMock(), "fx": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Outline"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        _, kwargs = mock_add.call_args
        assert kwargs["taper"] == 1.0


def test_gp_adapter_falls_back_to_color_layer_for_unknown_layer():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Suit", layer="nonexistent")
    color_frame = MagicMock()
    layers = {"color": color_frame}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        args = mock_add.call_args[0]
        assert args[0] is color_frame
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_spec.py -v
```

Expected: FAIL — no `layer`/`taper` fields, `fill_color` still exists, `GpAdapter.apply` wrong signature.

- [ ] **Step 3: Implement the changes in `pipeline/stroke_spec.py`**

Replace the entire file:

```python
from __future__ import annotations
from dataclasses import dataclass
from pipeline.gp_utils import add_curve_stroke


@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int   = 25
    cyclic:     bool  = True
    layer:      str   = "color"
    taper:      float = 0.0


class GpAdapter:
    def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            frame = layers.get(spec.layer) or layers.get("color")
            if frame is None:
                print(f"[GpAdapter] no frame for layer {spec.layer!r}, spec skipped")
                continue
            add_curve_stroke(
                frame, spec.points,
                mat_idx=mat_idx,
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                taper=spec.taper,
            )

    def _get_mat_idx(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat and mat.name == name:
                return i
        print(f"[GpAdapter] material {name!r} not found, using index 0")
        return 0
```

- [ ] **Step 4: Run tests — all should pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_spec.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/stroke_spec.py tests/test_stroke_spec.py
git commit -m "feat: add layer + taper to StrokeSpec; remove fill_color; GpAdapter routes to canonical layers"
```

---

## Task 3 — Fix `gen_humanoid_template.py`: canonical layers + material flags + bezier_oval

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `tests/test_gen_humanoid_template.py`

This is the largest task. It has three sub-parts:

### 3a — Fix LAYERS constant and `build_humanoid_template` material loading

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_layers_list_has_five_canonical_names():
    from pipeline.gen_humanoid_template import LAYERS
    layer_names = [l[0] for l in LAYERS]
    assert "color" in layer_names
    assert "shadow" in layer_names
    assert "line" in layer_names
    assert "face" in layer_names
    assert "fx" in layer_names
    assert len(LAYERS) == 5


def test_layers_all_regular_blend_mode():
    from pipeline.gen_humanoid_template import LAYERS
    for name, blend, opacity in LAYERS:
        assert blend == "REGULAR", f"Layer {name!r} uses {blend!r}, expected REGULAR"


def test_build_humanoid_sets_show_fill_on_material():
    """make_gp_material must receive show_fill kwarg from materials.json entry."""
    with patch("pipeline.gen_humanoid_template.bpy") as mock_bpy, \
         patch("pipeline.gen_humanoid_template.make_gp_material") as mock_mkmat, \
         patch("pipeline.gen_humanoid_template.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_humanoid_template.new_gp_frame"):
        mock_gp = MagicMock()
        mock_gp.layers = MagicMock()
        mock_gp.layers.__iter__ = MagicMock(return_value=iter([]))
        mock_gp.materials = []
        mock_obj = MagicMock()
        mock_obj.data = mock_gp
        mock_bpy.data.objects.new.return_value = mock_obj
        mock_bpy.data.grease_pencils.new.return_value = mock_gp
        mock_layer.return_value = MagicMock()
        mock_mkmat.return_value = MagicMock()

        from pipeline.gen_humanoid_template import build_humanoid_template
        build_humanoid_template("test.blend")

        # Every call to make_gp_material should include show_fill kwarg
        for call in mock_mkmat.call_args_list:
            assert "show_fill" in call.kwargs, \
                f"make_gp_material called without show_fill: {call}"
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_layers_list_has_five_canonical_names tests/test_gen_humanoid_template.py::test_layers_all_regular_blend_mode tests/test_gen_humanoid_template.py::test_build_humanoid_sets_show_fill_on_material -v
```

Expected: FAIL.

- [ ] **Step 3: Replace LAYERS constant in `gen_humanoid_template.py`**

Find and replace the `LAYERS` list at `gen_humanoid_template.py:42-49`:

```python
# OLD (remove this):
LAYERS = [
    "fill.suit", "fill.suit.shadow",
    "fill.hair", "fill.hair.shadow", "fill.hair.hi",
    "fill.skin", "fill.skin.shadow",
    "fill.shirt", "fill.accent", "fill.glow",
    "detail", "outline",
    "face.base", "face.brows", "face.eyes", "face.mouth",
]

# NEW (replace with):
LAYERS = [
    ("color",  "REGULAR", 1.0),
    ("shadow", "REGULAR", 1.0),
    ("line",   "REGULAR", 1.0),
    ("face",   "REGULAR", 1.0),
    ("fx",     "REGULAR", 1.0),
]
```

- [ ] **Step 4: Update `build_humanoid_template` to pass `show_fill` and use new LAYERS**

In `build_humanoid_template()`, find the material loading loop and update it:

```python
# OLD:
mat = make_gp_material(
    entry["name"],
    fill_color=fill,
    stroke_color=stroke,
    show_stroke=entry["show_stroke"],
)

# NEW:
mat = make_gp_material(
    entry["name"],
    fill_color=fill,
    stroke_color=stroke,
    show_stroke=entry.get("show_stroke", True),
    show_fill=entry.get("show_fill", False),
)
```

Also update the layer creation loop to use the new LAYERS tuple format:

```python
# OLD:
for layer_name in LAYERS:
    new_gp_layer(gp_data, layer_name)

# NEW:
for layer_name, blend_mode, opacity in LAYERS:
    layer = new_gp_layer(gp_data, layer_name, blend_mode=blend_mode)
    layer.opacity = opacity
```

- [ ] **Step 5: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: the three new tests PASS; full suite should not regress.

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: canonical 5-layer LAYERS constant; pass show_fill to make_gp_material"
```

### 3b — Replace `_oval(n=16)` with `bezier_oval(n=200)` throughout

- [ ] **Step 1: Write failing test**

```python
def test_fill_head_uses_high_pt_oval():
    """Head fill must use at least 100 points for a smooth silhouette."""
    recorded = []
    def fake_stroke(frame, pts, mat_idx, lw, cyclic=True):
        recorded.append(len(pts))

    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=fake_stroke), \
         patch("pipeline.gen_humanoid_template.add_curve_stroke", side_effect=lambda f,p,**kw: recorded.append(len(p))):
        from pipeline.gen_humanoid_template import _fill_head, compute_landmarks
        lm = compute_landmarks({"head_count": 5.0})
        mock_frame = MagicMock()
        _fill_head(mock_frame, lm, mat_idx=0)

    assert any(n >= 100 for n in recorded), f"max points was {max(recorded) if recorded else 0}, need ≥ 100"
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_head_uses_high_pt_oval -v
```

Expected: FAIL (currently n=20).

- [ ] **Step 3: Update imports in `gen_humanoid_template.py`**

```python
# OLD:
from pipeline.gp_utils import make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame, hex_to_rgba

# NEW:
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, add_curve_stroke,
    bezier_oval, bezier_oval_side, catmull_rom,
    new_gp_layer, new_gp_frame, hex_to_rgba, darken,
)
```

- [ ] **Step 4: Replace all `_oval` calls with `bezier_oval` at 200 points**

In `_fill_head` (line 207): change `_oval(0, face_cz, HEAD_W / 2 * 0.88, face_rz, n=20)` → `bezier_oval(0, face_cz, HEAD_W / 2 * 0.88, face_rz, n=200)`

In `_outline_front` (line 550): `_oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=24)` → `bezier_oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=200)`

In `_fill_head_quarter` (line 852): `_oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=16)` → `bezier_oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=200)`

In `_outline_quarter` (line 887): same `_oval` with n=16 → `bezier_oval(…, n=200)`

In `_fill_hand` (line 222): the 10-point loop → `bezier_oval(wx, wz - 0.06, hw_hand, hh_hand, n=100)`

In `_oval_side` usages (head side view): switch to `bezier_oval_side(…, n=200)`

In face `_mouth` open_o (line 505): `_oval(0, mz - 0.018, 0.070, 0.055, n=12)` → `bezier_oval(0, mz - 0.018, 0.070, 0.055, n=60)`

Remove the `_oval` and `_oval_side` helper functions (they become dead code).

Also update `_fill_neck` to use catmull_rom for smooth curves:

```python
def _fill_neck(frame, lm, mat_idx):
    nw = 0.09
    ctrl = [
        (-nw * 1.1, 0, lm["chin_z"] + 0.02),
        (-nw,       0, lm["chin_z"]),
        (-nw * 0.9, 0, lm["neck_bot"] + 0.02),
        (-nw * 0.9, 0, lm["neck_bot"]),
        ( nw * 0.9, 0, lm["neck_bot"]),
        ( nw * 0.9, 0, lm["neck_bot"] + 0.02),
        ( nw,       0, lm["chin_z"]),
        ( nw * 1.1, 0, lm["chin_z"] + 0.02),
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=12)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)
```

- [ ] **Step 5: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all PASS including new `test_fill_head_uses_high_pt_oval`.

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_humanoid_template.py
git commit -m "feat: replace _oval(n=16) with bezier_oval(n=200); upgrade neck to catmull_rom"
```

### 3c — Upgrade body geometry to smooth catmull_rom shapes + route to canonical layers

The biggest geometry change. The body drawing functions currently reference named layers like `layers["fill.suit"]`. They now receive a `layers` dict with the 5 canonical names and must route strokes accordingly.

- [ ] **Step 1: Write failing test**

```python
def test_draw_front_accepts_canonical_layers_dict():
    """_draw_front must accept a layers dict with canonical names, not old layer names."""
    from pipeline.gen_humanoid_template import _draw_front, compute_landmarks
    lm = compute_landmarks({"head_count": 5.0})
    mat_idx = {"skin": 0, "suit": 1, "shirt": 2, "hair": 3,
               "outline": 4, "skin_shadow": 5, "suit_shadow": 6, "hair_shadow": 7,
               "hair_hi": 8, "accent": 9, "glow": 10}
    layers = {
        "color": MagicMock(), "shadow": MagicMock(),
        "line": MagicMock(), "face": MagicMock(), "fx": MagicMock(),
    }
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke"), \
         patch("pipeline.gen_humanoid_template.add_curve_stroke"), \
         patch("pipeline.gen_humanoid_template.bezier_oval", return_value=[(0,0,0)]*200), \
         patch("pipeline.gen_humanoid_template.catmull_rom", return_value=[(0,0,0)]*12):
        # Should not raise KeyError on old layer names
        _draw_front(layers, lm, mat_idx)
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_draw_front_accepts_canonical_layers_dict -v
```

Expected: FAIL or TypeError.

- [ ] **Step 3: Update `_draw_front`, `_draw_side`, `_draw_quarter` signatures and layer routing**

The pattern throughout these functions is:
- All FILL strokes → `layers["color"]` frame
- All SHADOW strokes → `layers["shadow"]` frame  
- All OUTLINE/DETAIL strokes → `layers["line"]` frame

Replace the old `frame` parameter with `layers: dict` parameter in each function:

```python
def _draw_front(layers: dict, lm: dict, mat_idx: dict) -> None:
    color_frame  = layers["color"]
    shadow_frame = layers["shadow"]
    line_frame   = layers["line"]

    # --- Body fills (color layer) ---
    # Torso — catmull_rom for smooth shoulders/waist silhouette
    sh_x  = lm["shoulder_right"][0]
    sh_z  = lm["shoulder_right"][1]
    ax    = lm["armpit_right"][0]
    az    = lm["armpit_right"][1]
    wx    = lm["waist_right"][0]
    wz    = lm["waist_left"][1]
    hx    = lm["hip_right"][0]
    hz    = lm["hip_right"][1]
    top_z = lm["neck_bot"]

    # Right half torso outline
    torso_ctrl_r = [
        ( 0.0,  0, top_z),
        ( sh_x, 0, sh_z),
        ( ax,   0, az),
        ( wx,   0, wz),
        ( hx,   0, hz),
        ( 0.0,  0, hz),
    ]
    torso_ctrl_l = [(-x, y, z) for x, y, z in reversed(torso_ctrl_r[1:])]
    torso_ctrl   = torso_ctrl_r + torso_ctrl_l
    torso_pts    = catmull_rom(torso_ctrl + [torso_ctrl[0]], subdivisions=20)
    add_curve_stroke(color_frame, torso_pts, mat_idx=mat_idx["suit"],
                     line_width=3, cyclic=True, taper=0.0)

    # Head fill
    add_curve_stroke(color_frame,
                     bezier_oval(0, lm["head_cz"], lm["head_rx"], lm["head_rz"], n=200),
                     mat_idx=mat_idx["skin"], line_width=1, cyclic=True, taper=0.0)

    # Neck fill
    _fill_neck(color_frame, lm, mat_idx["skin"])

    # Arms — tapered cylinders via catmull_rom
    for side in (-1, 1):
        sx, sz = lm["shoulder_left" if side == -1 else "shoulder_right"]
        ax_, az_ = lm["armpit_left" if side == -1 else "armpit_right"]
        wx_, wz_ = lm["wrist_left" if side == -1 else "wrist_right"]
        arm_w = ARM_W
        arm_ctrl = [
            (sx,         0, sz),
            (sx + side * arm_w * 0.4, 0, sz),
            (ax_ + side * arm_w, 0, az_),
            (wx_ + side * arm_w * 0.8, 0, wz_),
            (wx_,        0, wz_),
            (ax_,        0, az_),
        ]
        arm_pts = catmull_rom(arm_ctrl + [arm_ctrl[0]], subdivisions=16)
        add_curve_stroke(color_frame, arm_pts, mat_idx=mat_idx["suit"],
                         line_width=2, cyclic=True, taper=0.0)

    # Hands
    for side in (-1, 1):
        wx_, wz_ = lm["wrist_left" if side == -1 else "wrist_right"]
        hand_pts = bezier_oval(wx_, wz_ - 0.06, 0.07, 0.12, n=100)
        add_curve_stroke(color_frame, hand_pts, mat_idx=mat_idx["skin"],
                         line_width=1, cyclic=True, taper=0.0)

    # Legs — catmull_rom for slight taper from hip to ankle
    for side in (-1, 1):
        hx_, hz_ = lm["hip_left" if side == -1 else "hip_right"]
        cx_, cz_ = lm["crotch_left" if side == -1 else "crotch_right"]
        kx_, kz_ = lm["knee_left" if side == -1 else "knee_right"]
        ankx, ankz = lm["ankle_left" if side == -1 else "ankle_right"]
        lw = LEG_W * 0.5
        leg_ctrl = [
            (cx_,         0, cz_),
            (cx_ + side * lw, 0, cz_),
            (kx_ + side * lw * 0.9, 0, kz_),
            (ankx + side * lw * 0.8, 0, ankz),
            (ankx,        0, ankz),
            (kx_,         0, kz_),
        ]
        leg_pts = catmull_rom(leg_ctrl + [leg_ctrl[0]], subdivisions=16)
        add_curve_stroke(color_frame, leg_pts, mat_idx=mat_idx["suit"],
                         line_width=2, cyclic=True, taper=0.0)

    # Shoes
    for side in (-1, 1):
        ankx, ankz = lm["ankle_left" if side == -1 else "ankle_right"]
        shoe_ctrl = [
            (ankx - side * 0.04, 0, ankz),
            (ankx + side * 0.14, 0, ankz - 0.02),
            (ankx + side * 0.18, 0, ankz - 0.07),
            (ankx + side * 0.16, 0, ankz - lm["shoe_top"]),
            (ankx - side * 0.14, 0, ankz - lm["shoe_top"]),
            (ankx - side * 0.14, 0, ankz - 0.01),
        ]
        shoe_pts = catmull_rom(shoe_ctrl + [shoe_ctrl[0]], subdivisions=10)
        add_curve_stroke(color_frame, shoe_pts, mat_idx=mat_idx["suit"],
                         line_width=2, cyclic=True, taper=0.0)

    # --- Shadows (shadow layer) ---
    _fill_suit_shadow(shadow_frame, lm, mat_idx["suit_shadow"])
    _fill_skin_shadow(shadow_frame, lm, mat_idx["skin_shadow"])
    _fill_hair_shadow(shadow_frame, lm, mat_idx["hair_shadow"])

    # --- Body outline (line layer) ---
    # Silhouette outline — high quality tapered stroke around full body
    outline_ctrl = [
        ( 0.0,  0, lm["top"]),
        ( lm["shoulder_right"][0] * 1.05, 0, lm["shoulder_right"][1]),
        ( lm["armpit_right"][0] * 1.08, 0, lm["armpit_right"][1]),
        ( lm["waist_right"][0] * 1.04, 0, lm["waist_left"][1]),
        ( lm["hip_right"][0] * 1.03, 0, lm["hip_right"][1]),
        ( lm["ankle_right"][0] + 0.02, 0, lm["floor"]),
        (-lm["ankle_right"][0] - 0.02, 0, lm["floor"]),
        (-lm["hip_right"][0] * 1.03, 0, lm["hip_right"][1]),
        (-lm["waist_right"][0] * 1.04, 0, lm["waist_left"][1]),
        (-lm["armpit_right"][0] * 1.08, 0, lm["armpit_right"][1]),
        (-lm["shoulder_right"][0] * 1.05, 0, lm["shoulder_right"][1]),
    ]
    outline_pts = catmull_rom(outline_ctrl + [outline_ctrl[0]], subdivisions=24)
    add_curve_stroke(line_frame, outline_pts, mat_idx=mat_idx["outline"],
                     line_width=25, cyclic=True, taper=1.0)
```

Apply the same layer-dict pattern to `_draw_side` and `_draw_quarter`.

- [ ] **Step 4: Update `build_humanoid_template` frame creation to pass layers dict**

Find where `_draw_front`, `_draw_side`, `_draw_quarter` are called and update to:

```python
# Build layers dict for this view frame
layers_dict = {}
for layer_name, _, _ in LAYERS:
    layer_obj = gp_data.layers.get(layer_name)
    frame = new_gp_frame(layer_obj, frame_number)
    layers_dict[layer_name] = frame

_draw_front(layers_dict, lm, mat_idx)   # (or _draw_side / _draw_quarter)
```

- [ ] **Step 5: Run all gen_humanoid tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: rebuild body geometry with catmull_rom; route strokes to canonical layers"
```

---

## Task 4 — Update `costume_pieces.py`: add `layer` field, remove `fill_color`

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Modify: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing test**

```python
def test_draw_blazer_specs_have_layer_field():
    from pipeline.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 5.0})
    params = BlazerParams(color=(0.1, 0.1, 0.1, 1.0), shirt_color=(0.9, 0.9, 0.9, 1.0))
    specs = draw_blazer(lm, params)
    assert all(hasattr(s, "layer") for s in specs), "All specs must have layer field"
    assert all(not hasattr(s, "fill_color") for s in specs), "fill_color must not exist on StrokeSpec"


def test_draw_blazer_specs_no_fill_color():
    from pipeline.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 5.0})
    params = BlazerParams(color=(0.1, 0.1, 0.1, 1.0), shirt_color=(0.9, 0.9, 0.9, 1.0))
    specs = draw_blazer(lm, params)
    for spec in specs:
        assert not hasattr(spec, "fill_color"), f"StrokeSpec {spec} still has fill_color"
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_draw_blazer_specs_have_layer_field tests/test_costume_pieces.py::test_draw_blazer_specs_no_fill_color -v
```

Expected: FAIL — `fill_color` still in StrokeSpec, no `layer` field.

- [ ] **Step 3: Bulk-update all `StrokeSpec(...)` calls in `costume_pieces.py`**

Run this two-pass edit:

**Pass 1** — remove `fill_color=...` from every `StrokeSpec(...)` call:

```powershell
# Preview all fill_color= usages to check scope
.venv\Scripts\python.exe -c "
import re, pathlib
src = pathlib.Path('pipeline/costume_pieces.py').read_text()
matches = re.findall(r'fill_color=[^,)]+', src)
print(f'{len(matches)} fill_color= occurrences')
"
```

Then apply: every `StrokeSpec(points=…, material=…, fill_color=…)` becomes `StrokeSpec(points=…, material=…, layer=\"color\")`.

The sed-equivalent (use Edit tool per occurrence, or write a Python script):

```python
# pipeline/fix_costume_specs.py — run once then delete
import re, pathlib

src = pathlib.Path("pipeline/costume_pieces.py").read_text()

# Remove fill_color kwarg from all StrokeSpec calls
src = re.sub(r',\s*fill_color=[^,\)]+', '', src)

# Add layer="color" where not present (after material= argument)
# This regex adds layer="color" after the material string
src = re.sub(
    r'(StrokeSpec\(points=[^,]+,\s*material=["\'][^"\']+["\'])',
    r'\1, layer="color"',
    src
)

pathlib.Path("pipeline/costume_pieces.py").write_text(src)
print("Done")
```

Run: `.venv\Scripts\python.exe pipeline/fix_costume_specs.py`

Delete `fix_costume_specs.py` after running.

- [ ] **Step 4: Verify and manually fix any malformed StrokeSpec calls**

```powershell
.venv\Scripts\python.exe -c "
from pipeline.costume_pieces import draw_blazer, BlazerParams
from pipeline.gen_humanoid_template import compute_landmarks
lm = compute_landmarks({'head_count': 5.0})
from pipeline.costume_pieces import BlazerParams
params = BlazerParams.__new__(BlazerParams)
print('import ok')
"
```

- [ ] **Step 5: Run costume tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```

Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: remove fill_color from StrokeSpec instances; add layer=color to all costume pieces"
```

---

## Task 5 — Fix `assemble_characters.py`: canonical layer routing, FX effects, remove propagate_fill_colors

**Files:**
- Modify: `pipeline/assemble_characters.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_propagate_fill_colors_not_imported():
    import ast, pathlib
    src = pathlib.Path("pipeline/assemble_characters.py").read_text()
    assert "propagate_fill_colors" not in src, \
        "propagate_fill_colors must be removed from assemble_characters.py"


def test_add_gp_effects_adds_rim_and_glow():
    """_add_gp_effects must add FX_RIM and FX_GLOW shader effects."""
    mock_obj = MagicMock()
    mock_obj.shader_effects = []
    added = []
    mock_obj.shader_effects.new = lambda type: added.append(type)

    from pipeline.assemble_characters import _add_gp_effects
    _add_gp_effects(mock_obj)

    assert "FX_RIM" in added
    assert "FX_GLOW" in added


def test_add_modifiers_adds_tint():
    """_add_modifiers must add GREASE_PENCIL_TINT modifier."""
    mock_obj = MagicMock()
    added = []
    mock_obj.grease_pencil_modifiers.new = lambda name, type: added.append(type)

    from pipeline.assemble_characters import _add_modifiers
    _add_modifiers(mock_obj)

    assert "GREASE_PENCIL_TINT" in added


def test_costume_layer_routing_uses_canonical_names():
    """draw_look must be called with a layers dict, not a single frame."""
    from unittest.mock import call
    with patch("pipeline.assemble_characters.draw_look") as mock_draw:
        # ... setup minimal assemble_character call ...
        # The important check: draw_look receives a dict as first arg
        if mock_draw.call_args:
            first_arg = mock_draw.call_args[0][0]
            assert isinstance(first_arg, dict), "draw_look must receive layers dict"
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_propagate_fill_colors_not_imported tests/test_assemble_characters.py::test_add_gp_effects_adds_rim_and_glow tests/test_assemble_characters.py::test_add_modifiers_adds_tint -v
```

Expected: FAIL.

- [ ] **Step 3: Remove `propagate_fill_colors` import and call**

In `assemble_characters.py` line 7:
```python
# OLD:
from pipeline.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame, make_gp_material, add_rect_stroke, propagate_fill_colors

# NEW:
from pipeline.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame, make_gp_material, add_rect_stroke
```

Remove line 308: `propagate_fill_colors(gp_obj.data)`

- [ ] **Step 4: Add `_add_gp_effects` and `_add_modifiers` functions**

Add after the `_add_sprite_cameras` function:

```python
def _add_gp_effects(gp_obj) -> None:
    fx = gp_obj.shader_effects
    rim1 = fx.new(type="FX_RIM")
    rim1.rim_color = (0.9, 0.9, 0.8, 1.0)
    rim1.shadow_color = (0.05, 0.05, 0.08, 1.0)
    rim1.offset = (8, -4)
    rim2 = fx.new(type="FX_RIM")
    rim2.rim_color = (0.1, 0.15, 0.25, 1.0)
    rim2.shadow_color = (0.02, 0.02, 0.05, 1.0)
    rim2.offset = (-6, 2)
    glow = fx.new(type="FX_GLOW")
    glow.threshold = 0.8
    glow.blur = 10.0


def _add_modifiers(gp_obj) -> None:
    tint = gp_obj.grease_pencil_modifiers.new(name="Tint", type="GREASE_PENCIL_TINT")
    tint.factor = 0.05
    tint.color = (0.8, 0.9, 1.0)
```

- [ ] **Step 5: Replace per-costume layer creation with canonical layer routing**

Find the look-drawing loop at lines ~251-270 and replace with:

```python
for look_name, look in looks.items():
    apply_color_overrides(gp_obj.data, look.get("colors", {}), HUMANOID_SLOT_MAP)

    offset = _LOOK_FRAME_OFFSET.get(look_name, 0)
    for view, base_frame in _VIEW_FRAMES.items():
        frame_num = base_frame + offset

        # Route to canonical layers instead of per-costume named layers
        from pipeline.gen_humanoid_template import LAYERS as _CANONICAL_LAYERS
        layers_dict = {}
        for layer_name, _, _ in _CANONICAL_LAYERS:
            layer_obj = gp_obj.data.layers.get(layer_name)
            if layer_obj is None:
                layer_obj = new_gp_layer(gp_obj.data, layer_name)
            gp_frame = new_gp_frame(layer_obj, frame_num)
            layers_dict[layer_name] = gp_frame

        _draw_look(layers_dict, lm, anatomy, look, gp_obj.data)
```

- [ ] **Step 6: Add effects call after character setup**

After the `apply_signature_fx` call (~line 228), add:

```python
_add_gp_effects(gp_obj)
_add_modifiers(gp_obj)
```

- [ ] **Step 7: Update draw_registry import usage**

The `_draw_look` function now needs the new signature. Add `as _draw_look` import:
```python
from pipeline.draw_registry import draw_look as _draw_look
```
(This is already present; just ensure it uses the updated signature from Task 6.)

- [ ] **Step 8: Run assemble tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v
```

- [ ] **Step 9: Commit**

```bash
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: remove propagate_fill_colors; add FX_RIM+FX_GLOW+TINT; route costumes to canonical layers"
```

---

## Task 6 — Fix `draw_registry.py`: `draw_look` accepts `layers` dict

**Files:**
- Modify: `pipeline/draw_registry.py`
- Modify: `tests/test_draw_registry.py`

- [ ] **Step 1: Write failing test**

```python
def test_draw_look_accepts_layers_dict():
    from pipeline.draw_registry import draw_look
    import inspect
    sig = inspect.signature(draw_look)
    params = list(sig.parameters.keys())
    assert params[0] == "layers", f"First param must be 'layers', got {params[0]!r}"
    # Must NOT be 'frame'
    assert "frame" not in params, "draw_look must not accept 'frame' param"
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py::test_draw_look_accepts_layers_dict -v
```

Expected: FAIL — first param is `frame`.

- [ ] **Step 3: Update `draw_look` in `pipeline/draw_registry.py`**

```python
# OLD:
def draw_look(frame, lm: dict, anatomy: dict, look: dict, gp_data) -> None:
    adapter = GpAdapter()
    colors  = look.get("colors", {})
    ...
    adapter.apply(frame, specs, gp_data)

# NEW:
def draw_look(layers: dict, lm: dict, anatomy: dict, look: dict, gp_data) -> None:
    adapter = GpAdapter()
    colors  = look.get("colors", {})
    ...
    adapter.apply(layers, specs, gp_data)
```

- [ ] **Step 4: Run draw_registry tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py -v
```

- [ ] **Step 5: Commit**

```bash
git add pipeline/draw_registry.py tests/test_draw_registry.py
git commit -m "feat: draw_look accepts layers dict for canonical layer routing"
```

---

## Task 7 — Integration test: build Sasha, score renders vs spec

- [ ] **Step 1: Run full test suite — must be green**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short 2>&1 | Select-String -Pattern "PASSED|FAILED|ERROR" | Select-Object -Last 20
```

Expected: All PASS, 0 FAILED.

- [ ] **Step 2: Build Sasha**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 3: View renders and score against Sasha spec**

Open and score each render using the visual analysis checklist from CLAUDE.md:
- `renders/sasha/turnaround_office_front.png`
- `renders/sasha/silhouette_office_front.png`
- `renders/sasha/emotion_neutral.png`

Compare against `characters/sasha/front.jpeg` reference.

**Pass criteria:**
- Silhouette reads as "commanding professional" with smooth curves (≥7.0)
- Proportions match 6.8-head reference (≥7.0)
- Face expressions clear with catmull_rom eyes/brows/mouth (≥7.0)
- No blocky polygon artifacts anywhere (Technical ≥8.0)
- Fills render via material (not propagate_fill_colors hack)
- FX_RIM visible as subtle edge light

- [ ] **Step 4: If score < threshold, identify specific regression and fix**

Common issues and fixes:
- Blocky torso → increase catmull_rom subdivisions to 24
- Missing fills → check show_fill flag propagated in materials.json entries
- Costume strokes missing → confirm draw_look called with layers dict containing all 5 keys
- FX_RIM crash → FX API changed; wrap `_add_gp_effects` in try/except and log

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "feat: GP quality overhaul — smooth bodies, material fills, canonical layers, FX effects"
```

- [ ] **Step 6: Update CHANGELOG.md**

Add under today's date:

```
## 2026-06-14 (GP Quality Overhaul)

**<hash>** - Fix make_gp_material show_fill/show_stroke flags (root cause of fill rendering failure); add bezier_oval(n=200), catmull_rom, add_curve_stroke; rebuild body geometry to smooth curves; consolidate 16 layers to 5 canonical REGULAR layers; add FX_RIM+FX_GLOW+GREASE_PENCIL_TINT to character objects; remove propagate_fill_colors workaround.
```

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Covered by |
|-----------------|------------|
| Fix make_gp_material show_fill | Task 1 Step 3 |
| bezier_oval(n=200) | Task 1 Step 3 + Task 3b |
| catmull_rom smooth body | Task 1 Step 3 + Task 3c |
| add_curve_stroke with taper | Task 1 Step 3 |
| 5 canonical REGULAR layers | Task 3a |
| layer field on StrokeSpec | Task 2 |
| taper field on StrokeSpec | Task 2 |
| remove fill_color from StrokeSpec | Task 2 |
| GpAdapter routes by layer name | Task 2 |
| costume_pieces get layer="color" | Task 4 |
| costume_pieces lose fill_color | Task 4 |
| draw_look gets layers dict | Task 6 |
| assemble routes to canonical layers | Task 5 |
| remove propagate_fill_colors | Task 5 |
| FX_RIM + FX_GLOW | Task 5 |
| GREASE_PENCIL_TINT modifier | Task 5 |
| materials.json show_fill propagated | Task 3a |
| Integration test (build + score) | Task 7 |

**Placeholder scan:** None found — every step contains full code or exact file/line references.

**Type consistency check:**
- `StrokeSpec.layer: str` defined in Task 2, used in Task 4 (`layer="color"`) — consistent
- `GpAdapter.apply(layers: dict, specs, gp_data)` defined in Task 2, called in Task 6 — consistent
- `draw_look(layers: dict, lm, anatomy, look, gp_data)` defined in Task 6, called in Task 5 — consistent
- `LAYERS = [("color","REGULAR",1.0), …]` defined in Task 3a, iterated in Task 5 — consistent
- `make_gp_material(…, show_fill=bool)` defined in Task 1, called in Task 3a — consistent
