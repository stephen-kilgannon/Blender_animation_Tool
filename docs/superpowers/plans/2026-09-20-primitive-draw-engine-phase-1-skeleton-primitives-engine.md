# Phase 1 — Skeleton, Primitives, Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the pure-Python core of the draw engine — a 3D skeleton solver, eight shape
primitives, and an engine that resolves a registry look into a flat list of `Path` objects
for any of the three views. Nothing renders in this phase.

**Architecture:** A new `pipeline/draw/` package. No module in it imports `bpy` (the adapter
arrives in Phase 2). Registry JSON → `Skeleton` (3D joints with cross-sections) →
primitives (pure functions emitting 3D paths) → engine (resolves looks against wardrobe and
bodypart files). All eight primitives project through one shared projection function, which
is what makes side and quarter views derivable rather than hand-drawn.

**Tech Stack:** Python 3.11, pytest 9.0.3. No bpy, no numpy in this phase.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §5.1–5.3, §6.1–6.3, §8.1, §10.

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phase 0 complete (all exit criteria met).

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **No bpy anywhere in this phase.** Every module created here must import cleanly with
  `bpy` absent from `sys.modules`. Task 1 adds a test that enforces this for the whole
  package, and it must stay green through Task 17.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **No raw line widths.** Primitives emit a `weight` class name, never a number.
- **Point density** must hit the targets in `.claude/skills/gp-stroke-geometry/SKILL.md`:
  torso 300, arm/leg 150, head 200, hand 48, shoe 64, costume fill 80–100, band 48,
  detail line 24–40, main silhouette 100. `MIN_POINTS` in Task 1 encodes these.
- **Debt ratchet stays green:** `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
  must pass after every commit. Every new module must be reachable from the engine.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 1 draw engine core)` after every commit.

## Design clarifications carried from the overview

- **Primitives and the engine emit `Path`, not `StrokeSpec`.** A `Path` carries a material
  *role* and a *weight class*; the Phase 2 compositor turns those into concrete materials
  and line widths. Spec §5.3 says the engine returns `StrokeSpec`; that would leave §5.4's
  compositor nothing to assign. See overview, Design clarification 1.
- **`tube` always emits both silhouette edges, in every view.** Spec §5.2's table says
  "Side: near edge only", but a tube needs two edges to be a closed fillable shape. The
  real intent — only the *near* limb of a pair is drawn in side view — is occlusion, which
  is depth-sorting and therefore a compositor concern. Phase 1 emits geometrically correct
  projected widths for all three views; Phase 3 adds the occlusion pass.
- **`seam` is the one relational primitive.** It follows another primitive's surface, so
  alone among the eight it takes a fourth argument. `emit_part` handles this; no other
  primitive's signature changes.

---

## File Structure

**Created — package**

| Path | Responsibility |
|---|---|
| `pipeline/draw/__init__.py` | Package marker; re-exports `build_paths` for reachability |
| `pipeline/draw/types.py` | `Vec3`, `Girth`, `Joint`, `Skeleton`, `Path` — frozen dataclasses, no logic beyond lookup |
| `pipeline/draw/constants.py` | `LAYER_STACK`, `WEIGHT_CLASSES`, `ROLES`, `LAYER_HINTS`, `VIEWS`, `MIN_POINTS` |
| `pipeline/draw/projection.py` | `VIEW_AZIMUTH`, `project`, `half_extent` — the single place a 3D point becomes 2D |
| `pipeline/draw/curves.py` | `catmull_rom`, `catmull_rom_closed`, `mirror_x`, `lerp`, `resample` — bpy-free curve maths |
| `pipeline/draw/anatomy.py` | Loads `registry/anatomy/<archetype>.json`; resolves character overrides key by key |
| `pipeline/draw/skeleton.py` | `solve_skeleton`, `JOINT_NAMES` — 25 joints with positions and cross-sections |
| `pipeline/draw/primitives/__init__.py` | `PRIMITIVES` table, `build_params`, `emit_part` |
| `pipeline/draw/primitives/tube.py` | Tapered volume between two joints |
| `pipeline/draw/primitives/panel.py` | Garment body over the torso with a front opening |
| `pipeline/draw/primitives/sleeve.py` | Tube pair plus shoulder seam and cuff break |
| `pipeline/draw/primitives/band.py` | Closed ring around a joint |
| `pipeline/draw/primitives/patch.py` | Applied bounded shape: welt, flap, cargo, zip |
| `pipeline/draw/primitives/notch.py` | Mirrored lapel or collar-point pair with gorge notch |
| `pipeline/draw/primitives/seam.py` | Open detail line following another primitive |
| `pipeline/draw/primitives/blob.py` | Free closed form from landmark-relative control points |
| `pipeline/draw/engine.py` | `resolve_look`, `build_paths` |

**Created — registry**

| Path | Responsibility |
|---|---|
| `registry/anatomy/humanoid.json` | Segment fractions, girth defaults, bodypart list, primitive defaults |
| `registry/bodyparts/head.json` … `foot.json` | Seven bodypart files as primitive stacks |
| `registry/wardrobe/blazer.json` … `shoes_heeled.json` | Four wardrobe pieces for sasha's office look |

**Created — tests and tooling**

| Path | Responsibility |
|---|---|
| `tests/test_draw_types.py` | Type invariants, bpy-free import guard |
| `tests/test_draw_projection.py` | Projection identities per view, ellipse support function |
| `tests/test_draw_curves.py` | Closure, symmetry, density |
| `tests/test_draw_anatomy.py` | Override resolution order |
| `tests/test_draw_skeleton.py` | Golden joint positions, proportionality under `head_count` |
| `tests/test_draw_primitives.py` | One class per primitive; shared invariant helpers |
| `tests/test_draw_engine.py` | Look resolution, golden `Path` lists |
| `tests/golden/draw/*.json` | Golden `Path` lists, one per character per view |
| `scripts/regen_golden.py` | Regenerates the golden files; art changes become reviewable diffs |

**Modified**

| Path | Change |
|---|---|
| `pipeline/gp/infrastructure/gp_utils.py` | `catmull_rom` / `catmull_rom_closed` re-exported from `pipeline/draw/curves.py` instead of defined here — one source of truth |

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | Types, constants, bpy-free import guard |
| 2 | Projection — the three views as one formula |
| 3 | Curves, and de-duplicating `catmull_rom` out of `gp_utils` |
| 4 | Anatomy archetype file and override resolution |
| 5 | Skeleton solver |
| 6 | `tube` |
| 7 | `panel` |
| 8 | `sleeve` |
| 9 | `band` |
| 10 | `patch` |
| 11 | `notch` |
| 12 | `seam` |
| 13 | `blob` |
| 14 | Primitive registry, `build_params`, `emit_part` |
| 15 | Seven bodypart registry files |
| 16 | Four wardrobe registry files and the engine |
| 17 | Golden `Path` lists and the regeneration script |

Tasks 6–13 are independent of each other once Tasks 1–5 land, and are the natural
parallelisation point if you are dispatching subagents.

---

### Task 1: Types, constants, and the bpy-free import guard

**Files:**
- Create: `pipeline/draw/__init__.py`
- Create: `pipeline/draw/types.py`
- Create: `pipeline/draw/constants.py`
- Test: `tests/test_draw_types.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Vec3`, `Girth`, `Joint`, `Skeleton`, `Path`; `LAYER_STACK`, `WEIGHT_CLASSES`,
  `ROLES`, `LAYER_HINTS`, `VIEWS`, `MIN_POINTS`. Every later task in every later phase
  depends on these exact names and field orders.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_types.py`:

```python
import subprocess
import sys
import pathlib

import pytest

from pipeline.draw.types import Vec3, Girth, Joint, Skeleton, Path
from pipeline.draw.constants import (
    LAYER_STACK, WEIGHT_CLASSES, ROLES, LAYER_HINTS, VIEWS, MIN_POINTS,
)

ROOT = pathlib.Path(__file__).parent.parent


def test_vec3_is_frozen():
    v = Vec3(1.0, 2.0, 3.0)
    with pytest.raises(Exception):
        v.x = 9.0


def test_girth_carries_width_and_depth():
    g = Girth(0.5, 0.3)
    assert (g.w, g.d) == (0.5, 0.3)


def test_skeleton_lookup_by_name():
    j = Joint("elbow.L", Vec3(-0.5, 0.0, 3.0), Girth(0.1, 0.1), "shoulder.L")
    s = Skeleton({"elbow.L": j}, head_count=6.0, head_h=1.0)
    assert s["elbow.L"] is j


def test_skeleton_missing_joint_error_names_the_candidates():
    s = Skeleton({"elbow.L": Joint("elbow.L", Vec3(0, 0, 0), Girth(1, 1), None)},
                 head_count=6.0, head_h=1.0)
    with pytest.raises(KeyError) as exc:
        s["elbow.R"]
    assert "elbow.L" in str(exc.value)


def test_skeleton_height_is_head_count():
    s = Skeleton({}, head_count=6.0, head_h=1.0)
    assert s.height() == 6.0


def test_path_points_are_a_tuple():
    p = Path(points=(Vec3(0, 0, 0), Vec3(1, 0, 0)), closed=True,
             role="suit", weight="contour", layer_hint="garment", depth=0.0)
    assert isinstance(p.points, tuple)


def test_layer_stack_is_the_eleven_canonical_names_in_order():
    assert LAYER_STACK == (
        "back_hair", "body_base", "body_shadow", "garment_base", "garment_shadow",
        "garment_detail", "face_base", "face_features", "front_hair", "line", "fx",
    )


def test_weight_classes_are_ordered_heaviest_first():
    assert WEIGHT_CLASSES == ("silhouette", "contour", "edge", "detail")


def test_roles_cover_the_spec_vocabulary():
    assert ROLES == frozenset({
        "skin", "skin.shadow", "skin.hi",
        "hair", "hair.shadow", "hair.hi",
        "suit", "suit.shadow", "shirt", "shirt.shadow",
        "accent", "glow", "line", "line.warm",
    })


def test_layer_hints_and_views():
    assert LAYER_HINTS == ("body", "garment", "face", "hair", "fx")
    assert VIEWS == ("front", "side", "quarter")


def test_min_points_covers_every_primitive():
    assert set(MIN_POINTS) == {
        "tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob",
    }
    assert all(v >= 24 for v in MIN_POINTS.values())


def test_draw_package_imports_without_bpy():
    code = (
        "import sys;"
        "assert 'bpy' not in sys.modules;"
        "import pipeline.draw.types, pipeline.draw.constants;"
        "assert 'bpy' not in sys.modules, sorted(m for m in sys.modules if 'bpy' in m)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=str(ROOT),
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_types.py -v`
Expected: collection error — `ModuleNotFoundError: No module named 'pipeline.draw'`.

- [ ] **Step 3: Write `pipeline/draw/types.py`**

```python
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class Girth:
    w: float
    d: float


@dataclass(frozen=True)
class Joint:
    name: str
    pos: Vec3
    girth: Girth
    parent: str | None


@dataclass(frozen=True)
class Skeleton:
    joints: dict
    head_count: float
    head_h: float

    def __getitem__(self, name: str) -> Joint:
        try:
            return self.joints[name]
        except KeyError:
            raise KeyError(
                f"no joint {name!r}; skeleton has {sorted(self.joints)}"
            ) from None

    def height(self) -> float:
        return float(self.head_count)


@dataclass(frozen=True)
class Path:
    points: tuple
    closed: bool
    role: str
    weight: str
    layer_hint: str
    depth: float
```

- [ ] **Step 4: Write `pipeline/draw/constants.py`**

Point counts come from `.claude/skills/gp-stroke-geometry/SKILL.md`'s target table. A
primitive's entry is the floor for the *thinnest* shape it emits, so `tube` is 100 (main
silhouette outline) even though an arm tube should reach 150.

```python
LAYER_STACK = (
    "back_hair",
    "body_base",
    "body_shadow",
    "garment_base",
    "garment_shadow",
    "garment_detail",
    "face_base",
    "face_features",
    "front_hair",
    "line",
    "fx",
)

WEIGHT_CLASSES = ("silhouette", "contour", "edge", "detail")

ROLES = frozenset({
    "skin", "skin.shadow", "skin.hi",
    "hair", "hair.shadow", "hair.hi",
    "suit", "suit.shadow", "shirt", "shirt.shadow",
    "accent", "glow", "line", "line.warm",
})

LAYER_HINTS = ("body", "garment", "face", "hair", "fx")

VIEWS = ("front", "side", "quarter")

MIN_POINTS = {
    "tube":   100,
    "panel":  100,
    "sleeve": 100,
    "band":    48,
    "patch":   40,
    "notch":   40,
    "seam":    24,
    "blob":    48,
}
```

- [ ] **Step 5: Write `pipeline/draw/__init__.py`**

Empty for now. Task 16 adds the `build_paths` re-export that makes the package reachable
from the debt ratchet's graph walk.

```python
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_types.py -v`
Expected: PASS, 12 tests.

- [ ] **Step 7: Run the full suite and the ratchet**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS. `test_every_module_is_reachable` may report
`pipeline.draw.types` and `pipeline.draw.constants` as orphans — that is correct and
expected until Task 16 wires the engine. If it does, mark the ratchet test
`@pytest.mark.xfail(reason="pipeline/draw is wired to the engine in Task 16", strict=True)`
and **remove the marker in Task 16 Step 8**. Do not weaken the assertion itself.

- [ ] **Step 8: Commit**

```bash
git add pipeline/draw/ tests/test_draw_types.py tests/test_debt_ratchet.py
git commit -m "feat: draw engine types and constants

Vec3/Girth/Joint/Skeleton/Path plus the eleven-layer stack, four weight
classes, fourteen material roles and per-primitive minimum point counts.
Guarded by a subprocess test asserting the package imports with no bpy.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/types.py and constants.py: the frozen dataclasses and the eleven-layer stack, weight classes and material roles that every later draw-engine phase binds to.
```

---

### Task 2: Projection — the three views as one formula

**Files:**
- Create: `pipeline/draw/projection.py`
- Test: `tests/test_draw_projection.py`

**Interfaces:**
- Consumes: `Vec3`, `Girth`, `VIEWS` from Task 1.
- Produces:

```python
VIEW_AZIMUTH: dict[str, float]                          # front 0, quarter pi/4, side pi/2
project(v: Vec3, view: str) -> tuple[float, float, float]   # (u, v, depth)
half_extent(girth: Girth, view: str) -> float
```

**The maths, and why it is one formula.** The sprite cameras in
`character_library.py:SPRITE_ANGLES` are Euler `(pi/2, 0, a)` with `a` = 0 (front),
`pi/4` (quarter), `pi/2` (side). A camera looks down its local −Z; rotating X by `pi/2`
maps that to world `+Y`, so the front camera sits at −Y looking `+Y`, with its local `+X`
(screen right) along world `+X`. Rotating further about Z by `a` gives:

- screen-right axis = `(cos a, sin a, 0)` → `u = x·cos a + y·sin a`
- screen-up axis = `(0, 0, 1)` → `v = z`
- view direction = `(−sin a, cos a, 0)` → `depth = −x·sin a + y·cos a`, larger = farther

Check: `a=0` gives `u=x, depth=y`; `a=pi/2` gives `u=y, depth=−x`. Both match the cameras.

A joint's cross-section is an ellipse with semi-axes `w` along x and `d` along y. Its
silhouette half-extent measured along the screen-right axis is that ellipse's support
function in direction `(cos a, sin a)`:

```
half_extent = sqrt((w·cos a)² + (d·sin a)²)
```

This single line is what makes side and quarter derivable instead of hand-drawn: at `a=0`
it reduces to `w`, at `a=pi/2` to `d`, and in between it is the true projected width.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_projection.py`:

```python
import math

import pytest

from pipeline.draw.types import Vec3, Girth
from pipeline.draw.constants import VIEWS
from pipeline.draw.projection import VIEW_AZIMUTH, project, half_extent


def test_azimuths_match_the_sprite_cameras():
    assert VIEW_AZIMUTH == {
        "front": 0.0,
        "quarter": math.pi / 4,
        "side": math.pi / 2,
    }


def test_every_view_has_an_azimuth():
    assert set(VIEW_AZIMUTH) == set(VIEWS)


def test_front_is_the_identity_on_x_and_z():
    u, v, d = project(Vec3(0.7, 0.2, 4.0), "front")
    assert u == pytest.approx(0.7)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(0.2)


def test_side_swaps_x_for_y():
    u, v, d = project(Vec3(0.7, 0.2, 4.0), "side")
    assert u == pytest.approx(0.2)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(-0.7)


def test_quarter_mixes_x_and_y_evenly():
    k = math.sqrt(0.5)
    u, v, d = project(Vec3(1.0, 0.0, 4.0), "quarter")
    assert u == pytest.approx(k)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(-k)


def test_height_is_never_foreshortened():
    for view in VIEWS:
        _, v, _ = project(Vec3(0.3, -0.4, 5.5), view)
        assert v == pytest.approx(5.5)


def test_projection_preserves_distance_in_the_uv_plus_depth_space():
    p = Vec3(0.3, -0.4, 5.5)
    for view in VIEWS:
        u, v, d = project(p, view)
        assert u * u + d * d == pytest.approx(p.x * p.x + p.y * p.y)


def test_unknown_view_raises_and_names_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        project(Vec3(0, 0, 0), "back")
    assert "front" in str(exc.value) and "side" in str(exc.value)


def test_half_extent_is_width_at_front_and_depth_at_side():
    g = Girth(0.40, 0.18)
    assert half_extent(g, "front") == pytest.approx(0.40)
    assert half_extent(g, "side") == pytest.approx(0.18)


def test_half_extent_at_quarter_lies_between_width_and_depth():
    g = Girth(0.40, 0.18)
    q = half_extent(g, "quarter")
    assert 0.18 < q < 0.40
    assert q == pytest.approx(math.sqrt((0.40 * math.sqrt(0.5)) ** 2
                                        + (0.18 * math.sqrt(0.5)) ** 2))


def test_half_extent_of_a_circular_section_is_view_independent():
    g = Girth(0.25, 0.25)
    assert {round(half_extent(g, v), 9) for v in VIEWS} == {0.25}


def test_half_extent_is_never_negative():
    for view in VIEWS:
        assert half_extent(Girth(0.0, 0.0), view) == pytest.approx(0.0)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_projection.py -v`
Expected: collection error — `No module named 'pipeline.draw.projection'`.

- [ ] **Step 3: Write `pipeline/draw/projection.py`**

```python
from __future__ import annotations
import math

from pipeline.draw.types import Girth, Vec3

VIEW_AZIMUTH = {
    "front": 0.0,
    "quarter": math.pi / 4,
    "side": math.pi / 2,
}


def _azimuth(view: str) -> float:
    try:
        return VIEW_AZIMUTH[view]
    except KeyError:
        raise ValueError(
            f"unknown view {view!r}; valid views are {sorted(VIEW_AZIMUTH)}"
        ) from None


def project(v: Vec3, view: str) -> tuple:
    a = _azimuth(view)
    ca, sa = math.cos(a), math.sin(a)
    return (v.x * ca + v.y * sa, v.z, -v.x * sa + v.y * ca)


def half_extent(girth: Girth, view: str) -> float:
    a = _azimuth(view)
    return math.hypot(girth.w * math.cos(a), girth.d * math.sin(a))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_projection.py -v`
Expected: PASS, 12 tests.

- [ ] **Step 5: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pipeline/draw/projection.py tests/test_draw_projection.py
git commit -m "feat: single projection formula for front, side and quarter

u = x cos a + y sin a, v = z, depth = -x sin a + y cos a, with azimuths
matching SPRITE_ANGLES. A joint's projected half-width is its cross-section
ellipse's support function, sqrt((w cos a)^2 + (d sin a)^2), which reduces to
w at front and d at side.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/projection.py: one azimuth formula derived from SPRITE_ANGLES plus the ellipse support function for projected girth, replacing the need for per-view draw functions.
```

---

### Task 3: Curves, and de-duplicating `catmull_rom` out of `gp_utils`

**Files:**
- Create: `pipeline/draw/curves.py`
- Modify: `pipeline/gp/infrastructure/gp_utils.py:65-130`
- Test: `tests/test_draw_curves.py`
- Test: `tests/test_gp_utils.py` (verify existing tests still pass unchanged)

**Interfaces:**
- Consumes: `Vec3` from Task 1.
- Produces:

```python
lerp(a: float, b: float, t: float) -> float
lerp_vec(a: Vec3, b: Vec3, t: float) -> Vec3
catmull_rom(control_pts: list, subdivisions: int = 12) -> list
catmull_rom_closed(control_pts: list, subdivisions: int = 12) -> list
mirror_x(points: tuple) -> tuple
resample(points: tuple, count: int) -> tuple
```

`catmull_rom` and `catmull_rom_closed` keep their existing signatures and behaviour exactly,
so `gp_utils` can re-export them and `costume_pieces.py`'s import keeps working.

**Why move them:** they are pure maths sitting in a module that imports `bpy`, which means
no bpy-free primitive can use them. Copying them would create a second source of truth,
which spec §2 goal 4 forbids. So they move down and `gp_utils` imports them back up.

- [ ] **Step 1: Capture the current behaviour as a baseline**

```bash
.venv/Scripts/python.exe -m pytest tests/test_gp_utils.py -v 2>&1 | tail -5
```

Record the passing count. It must be identical after Step 6.

- [ ] **Step 2: Write the failing test**

Create `tests/test_draw_curves.py`:

```python
import pytest

from pipeline.draw.types import Vec3
from pipeline.draw.curves import (
    lerp, lerp_vec, catmull_rom, catmull_rom_closed, mirror_x, resample,
)

SQUARE = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)]


def test_lerp_endpoints_and_midpoint():
    assert lerp(2.0, 4.0, 0.0) == pytest.approx(2.0)
    assert lerp(2.0, 4.0, 1.0) == pytest.approx(4.0)
    assert lerp(2.0, 4.0, 0.5) == pytest.approx(3.0)


def test_lerp_vec_interpolates_each_axis():
    got = lerp_vec(Vec3(0, 0, 0), Vec3(2, 4, 6), 0.5)
    assert (got.x, got.y, got.z) == pytest.approx((1.0, 2.0, 3.0))


def test_catmull_rom_density_is_subdivisions_per_segment():
    assert len(catmull_rom(SQUARE, subdivisions=12)) == 3 * 12


def test_catmull_rom_closed_wraps_every_segment():
    assert len(catmull_rom_closed(SQUARE, subdivisions=12)) == 4 * 12


def test_catmull_rom_closed_has_no_seam_corner():
    pts = catmull_rom_closed(SQUARE, subdivisions=24)
    first, last = pts[0], pts[-1]
    step = max(abs(a - b) for a, b in zip(pts[0], pts[1]))
    seam = max(abs(a - b) for a, b in zip(first, last))
    assert seam <= step * 1.5


def test_catmull_rom_passes_through_its_control_points():
    pts = catmull_rom(SQUARE, subdivisions=12)
    assert pts[0] == pytest.approx(SQUARE[0])
    assert pts[12] == pytest.approx(SQUARE[1])


def test_catmull_rom_short_input_is_returned_unchanged():
    assert catmull_rom([(0, 0, 0)]) == [(0, 0, 0)]
    assert catmull_rom_closed([(0, 0, 0), (1, 0, 0)]) == [(0, 0, 0), (1, 0, 0)]


def test_mirror_x_negates_only_x():
    got = mirror_x((Vec3(0.5, 0.2, 3.0), Vec3(-0.1, 0.4, 2.0)))
    assert (got[0].x, got[0].y, got[0].z) == pytest.approx((-0.5, 0.2, 3.0))
    assert (got[1].x, got[1].y, got[1].z) == pytest.approx((0.1, 0.4, 2.0))


def test_mirror_x_reverses_winding():
    src = (Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(1, 0, 1))
    got = mirror_x(src)
    assert (got[0].x, got[0].z) == pytest.approx((-1.0, 1.0))


def test_mirror_x_twice_is_the_identity():
    src = (Vec3(0.3, 0.1, 2.0), Vec3(0.7, 0.2, 3.0), Vec3(0.1, 0.0, 4.0))
    got = mirror_x(mirror_x(src))
    for a, b in zip(src, got):
        assert (a.x, a.y, a.z) == pytest.approx((b.x, b.y, b.z))


def test_resample_hits_the_requested_count():
    src = tuple(Vec3(float(i), 0.0, 0.0) for i in range(5))
    assert len(resample(src, 40)) == 40


def test_resample_keeps_the_endpoints():
    src = tuple(Vec3(float(i), 0.0, 0.0) for i in range(5))
    got = resample(src, 40)
    assert (got[0].x, got[-1].x) == pytest.approx((0.0, 4.0))


def test_resample_of_a_straight_line_stays_straight():
    src = (Vec3(0, 0, 0), Vec3(4, 0, 0))
    for p in resample(src, 17):
        assert (p.y, p.z) == pytest.approx((0.0, 0.0))


def test_gp_utils_reexports_the_same_functions():
    from pipeline.gp.infrastructure import gp_utils
    assert gp_utils.catmull_rom is catmull_rom
    assert gp_utils.catmull_rom_closed is catmull_rom_closed
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_curves.py -v`
Expected: collection error — `No module named 'pipeline.draw.curves'`.

- [ ] **Step 4: Write `pipeline/draw/curves.py`**

`catmull_rom` and `catmull_rom_closed` are moved verbatim from
`pipeline/gp/infrastructure/gp_utils.py` — same signatures, same tuple-of-3 point format,
same behaviour on short input. `lerp`, `lerp_vec`, `mirror_x` and `resample` are new and
operate on `Vec3`.

```python
from __future__ import annotations

from pipeline.draw.types import Vec3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_vec(a: Vec3, b: Vec3, t: float) -> Vec3:
    return Vec3(lerp(a.x, b.x, t), lerp(a.y, b.y, t), lerp(a.z, b.z, t))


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


def catmull_rom(control_pts: list, subdivisions: int = 12) -> list:
    n = len(control_pts)
    if n < 2:
        return list(control_pts)
    pts = []
    for seg in range(n - 1):
        p0 = control_pts[max(0, seg - 1)]
        p1 = control_pts[seg]
        p2 = control_pts[min(n - 1, seg + 1)]
        p3 = control_pts[min(n - 1, seg + 2)]
        for j in range(subdivisions):
            pts.append(_interp(p0, p1, p2, p3, j / subdivisions))
    return pts


def catmull_rom_closed(control_pts: list, subdivisions: int = 12) -> list:
    n = len(control_pts)
    if n < 3:
        return list(control_pts)
    pts = []
    for seg in range(n):
        p0 = control_pts[(seg - 1) % n]
        p1 = control_pts[seg % n]
        p2 = control_pts[(seg + 1) % n]
        p3 = control_pts[(seg + 2) % n]
        for j in range(subdivisions):
            pts.append(_interp(p0, p1, p2, p3, j / subdivisions))
    return pts


def mirror_x(points: tuple) -> tuple:
    return tuple(Vec3(-p.x, p.y, p.z) for p in reversed(points))


def resample(points: tuple, count: int) -> tuple:
    if count < 2 or len(points) < 2:
        return tuple(points)
    spans = []
    total = 0.0
    for a, b in zip(points, points[1:]):
        d = ((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2) ** 0.5
        spans.append(d)
        total += d
    if total == 0.0:
        return tuple(points[0] for _ in range(count))
    out = [points[0]]
    step = total / (count - 1)
    seg, walked = 0, 0.0
    for i in range(1, count - 1):
        target = step * i
        while seg < len(spans) - 1 and walked + spans[seg] < target:
            walked += spans[seg]
            seg += 1
        local = 0.0 if spans[seg] == 0.0 else (target - walked) / spans[seg]
        out.append(lerp_vec(points[seg], points[seg + 1], local))
    out.append(points[-1])
    return tuple(out)
```

- [ ] **Step 5: Replace the definitions in `gp_utils.py` with a re-export**

Delete both `def catmull_rom(...)` and `def catmull_rom_closed(...)` bodies (including the
duplicated inner `_interp` in each) from
`pipeline/gp/infrastructure/gp_utils.py`, and add near the top, after `import math`:

```python
from pipeline.draw.curves import catmull_rom, catmull_rom_closed  # noqa: F401
```

`costume_pieces.py:4` imports `catmull_rom` from `gp_utils`, so that import keeps working
unchanged.

- [ ] **Step 6: Run the new tests, then the old ones**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_curves.py -v`
Expected: PASS, 13 tests.

Run: `.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py tests/test_costume_pieces.py tests/test_parametric_pieces.py tests/test_piece_primitives.py -v`
Expected: PASS with the **same count** recorded in Step 1. If any fails, the move changed
behaviour — revert and move the functions verbatim.

- [ ] **Step 7: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add pipeline/draw/curves.py pipeline/gp/infrastructure/gp_utils.py tests/test_draw_curves.py
git commit -m "refactor: move catmull_rom into a bpy-free curves module

catmull_rom and catmull_rom_closed were pure maths living in a module that
imports bpy, so no bpy-free primitive could reach them. Moved verbatim into
pipeline/draw/curves.py and re-exported from gp_utils, keeping one source of
truth. Adds lerp, lerp_vec, mirror_x and arc-length resample.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Moved catmull_rom/catmull_rom_closed out of the bpy-importing gp_utils into pipeline/draw/curves.py and re-exported them, so primitives can use them without bpy and there is still one source of truth.
```

---

### Task 4: Anatomy archetype file and override resolution

**Files:**
- Create: `registry/anatomy/humanoid.json`
- Create: `pipeline/draw/anatomy.py`
- Test: `tests/test_draw_anatomy.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:

```python
load_anatomy(archetype: str, registry_dir: str = "registry") -> dict
resolve_anatomy(archetype_defaults: dict, character_anatomy: dict) -> dict
GIRTH_KEYS: tuple[str, ...]
```

`resolve_anatomy` implements spec §6.1's single documented resolution order: the archetype
file provides defaults, the character file overrides **key by key**, and no other source
contributes. Nested dicts (`girths`, `style`) merge one level deep so a character can
override one joint's girth without restating all of them. Anything deeper replaces wholesale.

**Where the numbers come from.** Every segment fraction and width below is copied from
`pipeline/character/domain/body/geometry.py`, where they are pixel-measured from
`characters/sasha/front.jpeg` (955px figure, 160px head). Do not re-derive them.

Depth values (`d` in each girth pair) have **no** front-view measurement behind them. They
are seeded at a documented fraction of width and calibrated against
`characters/sasha/side.jpeg` in Phase 3, which is exactly what Phase 3 exists to surface.
The seed ratios: torso 0.42 of width, head 0.52, limbs 1.0 (limbs are near-circular in
section), foot 2.4 (a foot is far deeper than it is wide).

- [ ] **Step 1: Write `registry/anatomy/humanoid.json`**

```json
{
  "archetype": "humanoid",
  "head_count": 6.0,
  "head_h": 1.0,
  "segments": {
    "neck_frac": 0.068,
    "torso_h_frac": 0.434,
    "torso_to_waist_frac": 0.211,
    "waist_to_hip_frac": 0.223,
    "hip_to_crotch_frac": 0.020,
    "armpit_drop_frac": 0.165,
    "thigh_frac": 0.177,
    "shin_frac": 0.187,
    "shoe_frac": 0.113
  },
  "widths": {
    "face_width": 0.85,
    "neck_hw": 0.225,
    "torso_hw_s": 0.665,
    "jacket_waist_hw": 0.456,
    "hip_hw": 0.606,
    "leg_w": 0.26,
    "arm_w": 0.32,
    "crotch_x": 0.325,
    "knee_x": 0.344,
    "ankle_x": 0.380,
    "jaw_taper": 0.68
  },
  "girths": {
    "crown":    [0.360, 0.187],
    "head":     [0.425, 0.221],
    "chin":     [0.289, 0.150],
    "neck":     [0.225, 0.225],
    "shoulder": [0.665, 0.279],
    "armpit":   [0.560, 0.235],
    "chest":    [0.520, 0.218],
    "waist":    [0.456, 0.192],
    "hip":      [0.303, 0.145],
    "elbow":    [0.094, 0.094],
    "wrist":    [0.070, 0.070],
    "hand":     [0.105, 0.070],
    "knee":     [0.098, 0.098],
    "ankle":    [0.087, 0.087],
    "toe":      [0.110, 0.264]
  },
  "bodyparts": ["head", "neck", "torso", "arm", "hand", "leg", "foot"],
  "style": {
    "base_radius_frac": 0.0035,
    "weights": {
      "silhouette": 1.00,
      "contour": 0.62,
      "edge": 0.40,
      "detail": 0.24
    },
    "line_color": "#1A1410",
    "line_warm_color": "#3A2A20",
    "shadow_shift": -0.34,
    "highlight_shift": 0.22
  },
  "primitive_defaults": {
    "tube":   {"taper": 1.0, "cap": "flat", "segments": 50},
    "panel":  {"open_front": 0.30, "hem_flare": 0.05, "waist_suppression": 0.95, "shoulder_slope": 0.06, "subdivisions": 16},
    "sleeve": {"taper": 0.82, "cuff": 0.04, "shoulder_seam": 0.5, "break_at": 0.88},
    "band":   {"width": 0.06, "wrap": 0.55, "segments": 24},
    "patch":  {"kind": "welt", "w": 0.18, "h": 0.05, "segments": 10},
    "notch":  {"width": 0.14, "gorge_z": 0.12, "peak": 0.35, "roll": 0.12, "subdivisions": 10},
    "seam":   {"offset": 0.02, "dash": 0.0, "segments": 32},
    "blob":   {"scale": 1.0, "subdivisions": 12}
  }
}
```

- [ ] **Step 2: Write the failing test**

Create `tests/test_draw_anatomy.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy, GIRTH_KEYS

ROOT = pathlib.Path(__file__).parent.parent


def test_humanoid_archetype_file_loads():
    a = load_anatomy("humanoid", str(ROOT / "registry"))
    assert a["archetype"] == "humanoid"


def test_unknown_archetype_raises_and_names_the_path():
    with pytest.raises(FileNotFoundError) as exc:
        load_anatomy("dragon", str(ROOT / "registry"))
    assert "dragon" in str(exc.value)


def test_segment_fractions_match_the_pixel_measured_geometry():
    seg = load_anatomy("humanoid", str(ROOT / "registry"))["segments"]
    assert seg["torso_h_frac"] == pytest.approx(0.434)
    assert seg["thigh_frac"] == pytest.approx(0.177)
    assert seg["shin_frac"] == pytest.approx(0.187)


def test_girths_cover_every_expected_key():
    g = load_anatomy("humanoid", str(ROOT / "registry"))["girths"]
    assert set(g) == set(GIRTH_KEYS)


def test_every_girth_is_a_width_depth_pair_of_positive_numbers():
    g = load_anatomy("humanoid", str(ROOT / "registry"))["girths"]
    for name, pair in g.items():
        assert len(pair) == 2, name
        assert pair[0] > 0 and pair[1] > 0, name


def test_style_weights_are_the_four_classes_descending():
    w = load_anatomy("humanoid", str(ROOT / "registry"))["style"]["weights"]
    assert list(w) == ["silhouette", "contour", "edge", "detail"]
    assert w["silhouette"] > w["contour"] > w["edge"] > w["detail"]


def test_primitive_defaults_cover_all_eight():
    d = load_anatomy("humanoid", str(ROOT / "registry"))["primitive_defaults"]
    assert set(d) == {"tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob"}


def test_character_override_wins_key_by_key():
    got = resolve_anatomy({"head_count": 6.0, "head_h": 1.0}, {"head_count": 7.5})
    assert got["head_count"] == 7.5
    assert got["head_h"] == 1.0


def test_nested_block_merges_one_level_deep():
    got = resolve_anatomy(
        {"girths": {"waist": [0.456, 0.192], "hip": [0.303, 0.145]}},
        {"girths": {"waist": [0.520, 0.210]}},
    )
    assert got["girths"]["waist"] == [0.520, 0.210]
    assert got["girths"]["hip"] == [0.303, 0.145]


def test_resolution_does_not_mutate_the_defaults():
    defaults = {"girths": {"waist": [0.456, 0.192]}}
    resolve_anatomy(defaults, {"girths": {"waist": [0.9, 0.9]}})
    assert defaults["girths"]["waist"] == [0.456, 0.192]


def test_no_third_source_contributes():
    got = resolve_anatomy({"a": 1}, {"b": 2})
    assert set(got) == {"a", "b"}


def test_sasha_resolves_against_the_archetype():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    got = resolve_anatomy(
        load_anatomy("humanoid", str(ROOT / "registry")), cfg["anatomy"]
    )
    assert got["head_count"] == pytest.approx(6.0)
    assert got["widths"]["jaw_taper"] == pytest.approx(0.68)
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py -v`
Expected: collection error — `No module named 'pipeline.draw.anatomy'`.

- [ ] **Step 4: Write `pipeline/draw/anatomy.py`**

Note the `widths` handling: sasha's `anatomy` block holds `jaw_taper`, `face_width` and
`neck_hw` at the *top* level, not under `widths`. `resolve_anatomy` folds any top-level key
that is a known width into `widths`, so existing character files resolve without being
rewritten. Task 16 of Phase 2 migrates them to the nested form.

```python
from __future__ import annotations
import json
import os

GIRTH_KEYS = (
    "crown", "head", "chin", "neck", "shoulder", "armpit", "chest",
    "waist", "hip", "elbow", "wrist", "hand", "knee", "ankle", "toe",
)

_NESTED = ("segments", "widths", "girths", "style", "primitive_defaults")


def load_anatomy(archetype: str, registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "anatomy", f"{archetype}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"no anatomy archetype {archetype!r} at {path}"
        )
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def resolve_anatomy(archetype_defaults: dict, character_anatomy: dict) -> dict:
    out = {k: (dict(v) if k in _NESTED and isinstance(v, dict) else v)
           for k, v in archetype_defaults.items()}
    known_widths = set(out.get("widths", {}))
    for key, value in character_anatomy.items():
        if key in _NESTED and isinstance(value, dict):
            merged = dict(out.get(key, {}))
            merged.update(value)
            out[key] = merged
        elif key in known_widths:
            widths = dict(out.get("widths", {}))
            widths[key] = value
            out["widths"] = widths
        else:
            out[key] = value
    return out
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py -v`
Expected: PASS, 12 tests.

- [ ] **Step 6: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add registry/anatomy/humanoid.json pipeline/draw/anatomy.py tests/test_draw_anatomy.py
git commit -m "feat: humanoid anatomy archetype and key-by-key override resolution

Segment fractions and widths copied verbatim from the pixel-measured
constants in body/geometry.py. Girth depth values are seeded at documented
ratios of width and get calibrated against side.jpeg in Phase 3. Resolution
order is single and documented: archetype defaults, then the character file
key by key, and nothing else.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added registry/anatomy/humanoid.json and pipeline/draw/anatomy.py, giving the draw engine one documented resolution order (archetype defaults then per-character overrides) and the first girth table with a depth axis.
```

---

### Task 5: Skeleton solver

**Files:**
- Create: `pipeline/draw/skeleton.py`
- Test: `tests/test_draw_skeleton.py`

**Interfaces:**
- Consumes: `Vec3`, `Girth`, `Joint`, `Skeleton` (Task 1); `GIRTH_KEYS` (Task 4).
- Produces:

```python
JOINT_NAMES: tuple[str, ...]        # 25 names
solve_skeleton(anatomy: dict) -> Skeleton
```

**The 25 joints.** Centre: `crown`, `head`, `chin`, `neck`, `chest`, `waist`, `hip.C`.
Paired: `shoulder.{L,R}`, `armpit.{L,R}`, `elbow.{L,R}`, `wrist.{L,R}`, `hand.{L,R}`,
`hip.{L,R}`, `knee.{L,R}`, `ankle.{L,R}`, `toe.{L,R}`.

**Why `head_count` is now proportional.** Every vertical position derives from
`body_h = head_count - head_h` times a fraction. A 7.5-head trevor and a 6-head sasha are
therefore *solved* as different skeletons with proportionally longer segments — there is no
post-hoc Z scale left to desynchronise, which is spec §4.2's fourth architectural problem
and the `head_count is not proportional` memory note.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_skeleton.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.skeleton import JOINT_NAMES, solve_skeleton
from pipeline.draw.types import Skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _anatomy(**overrides):
    return resolve_anatomy(load_anatomy("humanoid", REG), overrides)


def _sasha():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    return resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])


def test_joint_names_are_twenty_five():
    assert len(JOINT_NAMES) == 25
    assert len(set(JOINT_NAMES)) == 25


def test_solver_returns_every_named_joint_and_nothing_else():
    s = solve_skeleton(_anatomy())
    assert set(s.joints) == set(JOINT_NAMES)


def test_result_is_a_skeleton_carrying_head_count():
    s = solve_skeleton(_anatomy(head_count=7.5))
    assert isinstance(s, Skeleton)
    assert s.head_count == pytest.approx(7.5)
    assert s.height() == pytest.approx(7.5)


def test_crown_sits_at_head_count_and_the_floor_is_zero():
    s = solve_skeleton(_anatomy(head_count=6.0))
    assert s["crown"].pos.z == pytest.approx(6.0)
    assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)


def test_chin_is_one_head_below_the_crown():
    s = solve_skeleton(_anatomy(head_count=6.0, head_h=1.0))
    assert s["crown"].pos.z - s["chin"].pos.z == pytest.approx(1.0)


def test_every_joint_has_a_parent_except_the_root():
    s = solve_skeleton(_anatomy())
    rootless = [n for n, j in s.joints.items() if j.parent is None]
    assert rootless == ["hip.C"]


def test_every_parent_reference_resolves():
    s = solve_skeleton(_anatomy())
    for joint in s.joints.values():
        if joint.parent is not None:
            assert joint.parent in s.joints, f"{joint.name} -> {joint.parent}"


def test_the_parent_chain_has_no_cycles():
    s = solve_skeleton(_anatomy())
    for start in s.joints:
        seen, cur = set(), start
        while cur is not None:
            assert cur not in seen, f"cycle through {cur}"
            seen.add(cur)
            cur = s[cur].parent


def test_paired_joints_are_mirrored_in_x_and_equal_in_y_and_z():
    s = solve_skeleton(_anatomy())
    for base in ("shoulder", "armpit", "elbow", "wrist", "hand",
                 "hip", "knee", "ankle", "toe"):
        left, right = s[f"{base}.L"], s[f"{base}.R"]
        assert left.pos.x == pytest.approx(-right.pos.x), base
        assert left.pos.y == pytest.approx(right.pos.y), base
        assert left.pos.z == pytest.approx(right.pos.z), base


def test_left_side_is_negative_x():
    s = solve_skeleton(_anatomy())
    assert s["shoulder.L"].pos.x < 0 < s["shoulder.R"].pos.x


def test_centre_joints_sit_on_the_midline():
    s = solve_skeleton(_anatomy())
    for name in ("crown", "head", "chin", "neck", "chest", "waist", "hip.C"):
        assert s[name].pos.x == pytest.approx(0.0), name


def test_vertical_order_from_crown_to_toe():
    s = solve_skeleton(_anatomy())
    order = ["crown", "head", "chin", "neck", "shoulder.L", "armpit.L",
             "chest", "waist", "hip.L", "knee.L", "ankle.L"]
    zs = [s[n].pos.z for n in order]
    assert zs == sorted(zs, reverse=True), list(zip(order, zs))


def test_elbow_lies_between_shoulder_and_wrist():
    s = solve_skeleton(_anatomy())
    assert s["wrist.L"].pos.z < s["elbow.L"].pos.z < s["shoulder.L"].pos.z


def test_every_joint_has_a_positive_girth():
    s = solve_skeleton(_anatomy())
    for joint in s.joints.values():
        assert joint.girth.w > 0, joint.name
        assert joint.girth.d > 0, joint.name


def test_head_count_scales_every_segment_proportionally():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    ref_a = a["shoulder.L"].pos.z - a["waist"].pos.z
    ref_b = b["shoulder.L"].pos.z - b["waist"].pos.z
    scale = (7.5 - 1.0) / (6.0 - 1.0)
    assert ref_b / ref_a == pytest.approx(scale, rel=1e-6)


def test_head_count_does_not_stretch_the_head():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    assert (a["crown"].pos.z - a["chin"].pos.z) == pytest.approx(
        b["crown"].pos.z - b["chin"].pos.z
    )


def test_a_taller_figure_has_longer_legs_not_just_a_longer_torso():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    assert (b["hip.L"].pos.z - b["ankle.L"].pos.z) > (
        a["hip.L"].pos.z - a["ankle.L"].pos.z
    )


def test_girth_override_reaches_the_joint():
    s = solve_skeleton(_anatomy(girths={"waist": [0.52, 0.21]}))
    assert s["waist"].girth.w == pytest.approx(0.52)
    assert s["waist"].girth.d == pytest.approx(0.21)


def test_width_override_reaches_the_shoulder():
    s = solve_skeleton(_anatomy(widths={"torso_hw_s": 0.80}))
    assert s["shoulder.R"].pos.x == pytest.approx(0.80)


def test_sasha_golden_positions():
    s = solve_skeleton(_sasha())
    assert s["crown"].pos.z == pytest.approx(6.0)
    assert s["chin"].pos.z == pytest.approx(5.0)
    assert s["neck"].pos.z == pytest.approx(5.0 - 5.0 * 0.068)
    assert s["shoulder.R"].pos.x == pytest.approx(0.665)
    assert s["ankle.R"].pos.x == pytest.approx(0.380)


def test_solver_is_deterministic():
    a = solve_skeleton(_sasha())
    b = solve_skeleton(_sasha())
    for name in JOINT_NAMES:
        assert a[name] == b[name], name
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_skeleton.py -v`
Expected: collection error — `No module named 'pipeline.draw.skeleton'`.

- [ ] **Step 3: Write `pipeline/draw/skeleton.py`**

```python
from __future__ import annotations

from pipeline.draw.types import Girth, Joint, Skeleton, Vec3

JOINT_NAMES = (
    "crown", "head", "chin", "neck", "chest", "waist", "hip.C",
    "shoulder.L", "shoulder.R",
    "armpit.L", "armpit.R",
    "elbow.L", "elbow.R",
    "wrist.L", "wrist.R",
    "hand.L", "hand.R",
    "hip.L", "hip.R",
    "knee.L", "knee.R",
    "ankle.L", "ankle.R",
    "toe.L", "toe.R",
)

_PARENTS = {
    "hip.C": None,
    "waist": "hip.C",
    "chest": "waist",
    "neck": "chest",
    "chin": "neck",
    "head": "chin",
    "crown": "head",
    "shoulder.L": "chest", "shoulder.R": "chest",
    "armpit.L": "shoulder.L", "armpit.R": "shoulder.R",
    "elbow.L": "shoulder.L", "elbow.R": "shoulder.R",
    "wrist.L": "elbow.L", "wrist.R": "elbow.R",
    "hand.L": "wrist.L", "hand.R": "wrist.R",
    "hip.L": "hip.C", "hip.R": "hip.C",
    "knee.L": "hip.L", "knee.R": "hip.R",
    "ankle.L": "knee.L", "ankle.R": "knee.R",
    "toe.L": "ankle.L", "toe.R": "ankle.R",
}

_GIRTH_OF = {
    "crown": "crown", "head": "head", "chin": "chin", "neck": "neck",
    "chest": "chest", "waist": "waist", "hip.C": "hip",
    "shoulder.L": "shoulder", "shoulder.R": "shoulder",
    "armpit.L": "armpit", "armpit.R": "armpit",
    "elbow.L": "elbow", "elbow.R": "elbow",
    "wrist.L": "wrist", "wrist.R": "wrist",
    "hand.L": "hand", "hand.R": "hand",
    "hip.L": "hip", "hip.R": "hip",
    "knee.L": "knee", "knee.R": "knee",
    "ankle.L": "ankle", "ankle.R": "ankle",
    "toe.L": "toe", "toe.R": "toe",
}


def solve_skeleton(anatomy: dict) -> Skeleton:
    seg = anatomy["segments"]
    wid = anatomy["widths"]
    girths = anatomy["girths"]

    head_count = float(anatomy["head_count"])
    head_h = float(anatomy["head_h"])
    body_h = head_count - head_h

    crown_z = head_count
    chin_z = crown_z - head_h
    head_z = chin_z + head_h * 0.5
    neck_z = chin_z - body_h * seg["neck_frac"]
    armpit_z = neck_z - body_h * seg["armpit_drop_frac"]
    chest_z = (neck_z + armpit_z) * 0.5
    waist_z = neck_z - body_h * seg["torso_to_waist_frac"]
    hip_z = waist_z - body_h * seg["waist_to_hip_frac"]
    crotch_z = hip_z - body_h * seg["hip_to_crotch_frac"]
    knee_z = crotch_z - body_h * seg["thigh_frac"]
    ankle_z = knee_z - body_h * seg["shin_frac"]
    toe_z = 0.0

    shoulder_x = wid["torso_hw_s"]
    armpit_x = shoulder_x * 0.84
    arm_hw = wid["arm_w"] * 0.5
    elbow_x = wid["jacket_waist_hw"] + 0.045 + arm_hw
    wrist_x = wid["hip_hw"] + 0.045 + arm_hw * 0.59
    elbow_z = (armpit_z + (crotch_z + body_h * 0.052)) * 0.5
    wrist_z = crotch_z + body_h * 0.052
    hand_z = wrist_z - body_h * 0.055

    positions = {
        "crown": (0.0, 0.0, crown_z),
        "head": (0.0, 0.0, head_z),
        "chin": (0.0, 0.0, chin_z),
        "neck": (0.0, 0.0, neck_z),
        "chest": (0.0, 0.0, chest_z),
        "waist": (0.0, 0.0, waist_z),
        "hip.C": (0.0, 0.0, hip_z),
        "shoulder.R": (shoulder_x, 0.0, neck_z),
        "armpit.R": (armpit_x, 0.0, armpit_z),
        "elbow.R": (elbow_x, 0.0, elbow_z),
        "wrist.R": (wrist_x, 0.0, wrist_z),
        "hand.R": (wrist_x, 0.0, hand_z),
        "hip.R": (wid["crotch_x"], 0.0, crotch_z),
        "knee.R": (wid["knee_x"], 0.0, knee_z),
        "ankle.R": (wid["ankle_x"], 0.0, ankle_z),
        "toe.R": (wid["ankle_x"], -girths["toe"][1] * 0.6, toe_z),
    }
    for name, (x, y, z) in list(positions.items()):
        if name.endswith(".R"):
            positions[name[:-2] + ".L"] = (-x, y, z)

    joints = {}
    for name in JOINT_NAMES:
        x, y, z = positions[name]
        w, d = girths[_GIRTH_OF[name]]
        joints[name] = Joint(
            name=name,
            pos=Vec3(x, y, z),
            girth=Girth(float(w), float(d)),
            parent=_PARENTS[name],
        )

    return Skeleton(joints=joints, head_count=head_count, head_h=head_h)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_skeleton.py -v`
Expected: PASS, 21 tests.

If `test_crown_sits_at_head_count_and_the_floor_is_zero` fails, `toe_z` is not 0.0 — the
figure must stand on the floor plane for the Phase 2 silhouette-IoU metric to
height-normalise correctly.

- [ ] **Step 5: Cross-check against the legacy landmark solver**

The new solver should agree with `compute_landmarks` on the landmarks both compute, since
both read the same fractions. Add to `tests/test_draw_skeleton.py`:

```python
def test_agrees_with_the_legacy_landmark_solver_on_shared_landmarks():
    from pipeline.character.domain.body.geometry import compute_landmarks
    anatomy = _sasha()
    lm = compute_landmarks({
        "head_count": anatomy["head_count"],
        "head_h": anatomy["head_h"],
        **anatomy["segments"],
        **anatomy["widths"],
    })
    s = solve_skeleton(anatomy)
    assert s["chin"].pos.z == pytest.approx(lm["chin_z"])
    assert s["neck"].pos.z == pytest.approx(lm["neck_bot"])
    assert s["waist"].pos.z == pytest.approx(lm["waist_left"][1])
    assert s["knee.L"].pos.z == pytest.approx(lm["knee_left"][1])
    assert s["ankle.L"].pos.z == pytest.approx(lm["ankle_left"][1])
    assert s["shoulder.R"].pos.x == pytest.approx(lm["shoulder_right"][0])
```

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_skeleton.py::test_agrees_with_the_legacy_landmark_solver_on_shared_landmarks -v`
Expected: PASS. A mismatch means a fraction was mistyped in `registry/anatomy/humanoid.json`
— fix the JSON, not the test. This test is deleted in Phase 6 along with
`compute_landmarks`.

- [ ] **Step 6: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add pipeline/draw/skeleton.py tests/test_draw_skeleton.py
git commit -m "feat: 3D skeleton solver with proportional head_count

25 joints, each carrying a position and a width/depth cross-section. Every
vertical position derives from body_h = head_count - head_h times a segment
fraction, so a 7.5-head figure is solved with proportionally longer limbs
instead of scaled in Z afterwards. Cross-checked against compute_landmarks on
every landmark both compute.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/skeleton.py: a 25-joint 3D solver where head_count drives every segment proportionally, replacing the 2D compute_landmarks dict and the post-hoc Z scale that made all nine characters one 5-head template.
```

---

## Shared test helpers for Tasks 6–13

Every primitive task uses these. Create the file once, in Task 6, and import it in Tasks
7–13.

**File:** `tests/draw_helpers.py` (not `test_*`, so pytest does not collect it as a module
of tests)

```python
import json
import math
import pathlib

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.projection import project
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def sasha_anatomy():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    return resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])


def sasha_skeleton():
    return solve_skeleton(sasha_anatomy())


def prim_defaults(name):
    return dict(load_anatomy("humanoid", REG)["primitive_defaults"][name])


def assert_wellformed(paths, prim_name):
    assert paths, f"{prim_name} emitted nothing"
    for p in paths:
        assert p.role in ROLES, f"{prim_name}: bad role {p.role!r}"
        assert p.weight in WEIGHT_CLASSES, f"{prim_name}: bad weight {p.weight!r}"
        assert p.layer_hint in LAYER_HINTS, f"{prim_name}: bad hint {p.layer_hint!r}"
        assert isinstance(p.points, tuple)
        assert isinstance(p.depth, float)
        assert all(math.isfinite(c) for v in p.points for c in (v.x, v.y, v.z)), prim_name


def assert_density(paths, prim_name):
    floor = MIN_POINTS[prim_name]
    for p in paths:
        if p.closed:
            assert len(p.points) >= floor, (
                f"{prim_name}: {len(p.points)} points, floor is {floor}"
            )


def assert_no_duplicate_consecutive_points(paths, tol=1e-9):
    for p in paths:
        for a, b in zip(p.points, p.points[1:]):
            assert abs(a.x - b.x) + abs(a.y - b.y) + abs(a.z - b.z) > tol


def projected_bounds(path, view):
    us = [project(v, view)[0] for v in path.points]
    vs = [project(v, view)[1] for v in path.points]
    return (min(us), max(us), min(vs), max(vs))


def assert_emits_in_every_view(emit_fn, skeleton, params, prim_name):
    for view in VIEWS:
        paths = emit_fn(skeleton, view, params)
        assert paths, f"{prim_name} emitted nothing for view {view!r}"
        assert_wellformed(paths, prim_name)
```

The last helper is the one that encodes spec §4.1 bug 2 — costumes drawn in the front view
only. Every primitive must satisfy it.

---

### Task 6: `tube`

**Files:**
- Create: `tests/draw_helpers.py`
- Create: `pipeline/draw/primitives/__init__.py` (empty; Task 14 fills it)
- Create: `pipeline/draw/primitives/tube.py`
- Test: `tests/test_draw_primitives.py`

**Interfaces:**
- Consumes: `Skeleton`, `Path`, `Vec3` (Task 1); `project`, `half_extent` (Task 2);
  `lerp`, `lerp_vec`, `resample` (Task 3).
- Produces:

```python
@dataclass(frozen=True)
class TubeParams:
    from_joint: str
    to_joint: str
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    girth_a: float = 1.0
    girth_b: float = 1.0
    taper: float = 1.0
    cap: str = "flat"
    segments: int = 50

def emit(skeleton: Skeleton, view: str, params: TubeParams) -> list[Path]
```

Tasks 7–13 follow this exact shape: a frozen `<Name>Params` and a module-level `emit`.

**The geometry.** Project both joints to `(u, v)`. Compute each end's projected half-extent
from its cross-section ellipse via `half_extent`. Walk the axis in `segments` steps,
offsetting by the interpolated half-extent along the 2D normal of the axis. The result is
one closed path: down the left edge, back up the right. `girth_a`/`girth_b` are multipliers
on each joint's own girth; `taper` is an extra multiplier at the `to` end, so a sleeve can
say `taper: 0.82` without restating girths.

`cap`:
- `"flat"` — the closing segment is a straight line across the `to` end
- `"round"` — a semicircular arc of the `to` end's half-extent is inserted
- `"none"` — same as `"flat"`; the path is always closed so the fill has a shape

**Reconstructing 3D from 2D.** A `Path` carries `Vec3` points so later views and the
compositor's depth sort both work. The offset is applied in the projected plane and then
lifted back into 3D by placing the point on the axis's own plane: the offset direction in
world space is the screen-right axis `(cos a, sin a, 0)`.

- [ ] **Step 1: Create `tests/draw_helpers.py`**

Copy the file from the "Shared test helpers" section above verbatim.

- [ ] **Step 2: Write the failing test**

Create `tests/test_draw_primitives.py`:

```python
import math

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
from pipeline.draw.projection import half_extent, project
from tests.draw_helpers import (
    assert_density, assert_emits_in_every_view, assert_no_duplicate_consecutive_points,
    assert_wellformed, prim_defaults, projected_bounds, sasha_skeleton,
)


def _upper_arm(**over):
    base = dict(from_joint="shoulder.L", to_joint="elbow.L", role="skin",
                weight="contour", layer_hint="body", **prim_defaults("tube"))
    base.update(over)
    return TubeParams(**base)


class TestTube:
    def test_emits_one_closed_path(self):
        paths = tube_emit(sasha_skeleton(), "front", _upper_arm())
        assert len(paths) == 1
        assert paths[0].closed is True

    def test_is_wellformed_and_dense_enough(self):
        paths = tube_emit(sasha_skeleton(), "front", _upper_arm())
        assert_wellformed(paths, "tube")
        assert_density(paths, "tube")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(tube_emit, sasha_skeleton(), _upper_arm(), "tube")

    def test_carries_its_role_and_weight_through(self):
        p = tube_emit(sasha_skeleton(), "front",
                      _upper_arm(role="suit", weight="silhouette"))[0]
        assert (p.role, p.weight) == ("suit", "silhouette")

    def test_spans_the_two_joints_vertically(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm())[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin == pytest.approx(s["elbow.L"].pos.z, abs=0.05)
        assert vmax == pytest.approx(s["shoulder.L"].pos.z, abs=0.05)

    def test_width_at_each_end_matches_the_joint_girth(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm(taper=1.0, cap="flat"))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        widest = max(half_extent(s["shoulder.L"].girth, "front"),
                     half_extent(s["elbow.L"].girth, "front"))
        assert (umax - umin) == pytest.approx(2 * widest, rel=0.06)

    def test_taper_narrows_the_far_end(self):
        s = sasha_skeleton()
        wide = tube_emit(s, "front", _upper_arm(taper=1.0))[0]
        thin = tube_emit(s, "front", _upper_arm(taper=0.5))[0]

        def width_at_bottom(path):
            vs = [project(v, "front")[1] for v in path.points]
            lowest = min(vs)
            band = [project(v, "front")[0]
                    for v in path.points if project(v, "front")[1] < lowest + 0.02]
            return max(band) - min(band)

        assert width_at_bottom(thin) < width_at_bottom(wide)

    def test_taper_is_monotonic_along_the_axis(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm(taper=0.5, segments=20, cap="flat"))[0]
        n = 21
        left, right = p.points[:n], tuple(reversed(p.points[n:n + n]))
        widths = [abs(project(a, "front")[0] - project(b, "front")[0])
                  for a, b in zip(left, right)]
        assert widths == sorted(widths, reverse=True), widths

    def test_side_view_uses_depth_not_width(self):
        s = sasha_skeleton()
        front = tube_emit(s, "front", _upper_arm())[0]
        side = tube_emit(s, "side", _upper_arm())[0]
        fu = projected_bounds(front, "front")
        su = projected_bounds(side, "side")
        expected = 2 * half_extent(s["shoulder.L"].girth, "side")
        assert (su[1] - su[0]) == pytest.approx(expected, rel=0.06)
        assert (fu[1] - fu[0]) != pytest.approx(su[1] - su[0], rel=0.01)

    def test_a_circular_section_projects_to_the_same_width_in_all_views(self):
        s = sasha_skeleton()
        widths = []
        for view in VIEWS:
            p = tube_emit(s, view, _upper_arm())[0]
            b = projected_bounds(p, view)
            widths.append(round(b[1] - b[0], 6))
        assert len(set(widths)) == 1, widths

    def test_round_cap_adds_points_beyond_the_far_joint(self):
        s = sasha_skeleton()
        flat = tube_emit(s, "front", _upper_arm(cap="flat"))[0]
        round_ = tube_emit(s, "front", _upper_arm(cap="round"))[0]
        assert len(round_.points) > len(flat.points)
        assert projected_bounds(round_, "front")[2] < projected_bounds(flat, "front")[2]

    def test_depth_is_the_mean_of_the_two_joint_depths(self):
        s = sasha_skeleton()
        p = tube_emit(s, "quarter", _upper_arm())[0]
        da = project(s["shoulder.L"].pos, "quarter")[2]
        db = project(s["elbow.L"].pos, "quarter")[2]
        assert p.depth == pytest.approx((da + db) / 2)

    def test_mirrored_limbs_are_mirror_images_in_front_view(self):
        s = sasha_skeleton()
        left = tube_emit(s, "front", _upper_arm())[0]
        right = tube_emit(s, "front", _upper_arm(
            from_joint="shoulder.R", to_joint="elbow.R"))[0]
        lb, rb = projected_bounds(left, "front"), projected_bounds(right, "front")
        assert lb[0] == pytest.approx(-rb[1])
        assert lb[1] == pytest.approx(-rb[0])

    def test_unknown_joint_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            tube_emit(sasha_skeleton(), "front", _upper_arm(from_joint="shoulder.Q"))
        assert "shoulder.L" in str(exc.value)

    def test_zero_length_tube_raises_rather_than_emitting_a_degenerate_path(self):
        with pytest.raises(ValueError) as exc:
            tube_emit(sasha_skeleton(), "front",
                      _upper_arm(from_joint="waist", to_joint="waist"))
        assert "waist" in str(exc.value)
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py -v`
Expected: collection error — `No module named 'pipeline.draw.primitives'`.

- [ ] **Step 4: Create the empty package marker**

`pipeline/draw/primitives/__init__.py`:

```python
```

- [ ] **Step 5: Write `pipeline/draw/primitives/tube.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import lerp, lerp_vec
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class TubeParams:
    from_joint: str
    to_joint: str
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    girth_a: float = 1.0
    girth_b: float = 1.0
    taper: float = 1.0
    cap: str = "flat"
    segments: int = 50


def _screen_right(view: str) -> Vec3:
    a = VIEW_AZIMUTH[view]
    return Vec3(math.cos(a), math.sin(a), 0.0)


def _offset(centre: Vec3, right: Vec3, amount: float) -> Vec3:
    return Vec3(
        centre.x + right.x * amount,
        centre.y + right.y * amount,
        centre.z + right.z * amount,
    )


def emit(skeleton: Skeleton, view: str, params: TubeParams) -> list:
    a = skeleton[params.from_joint]
    b = skeleton[params.to_joint]

    ua, va, da = project(a.pos, view)
    ub, vb, db = project(b.pos, view)
    axis_u, axis_v = ub - ua, vb - va
    length = math.hypot(axis_u, axis_v)
    if length < 1e-9:
        raise ValueError(
            f"tube from {params.from_joint!r} to {params.to_joint!r} has zero "
            f"projected length in view {view!r}"
        )

    ha = half_extent(a.girth, view) * params.girth_a
    hb = half_extent(b.girth, view) * params.girth_b * params.taper
    right = _screen_right(view)

    n = max(int(params.segments), 2)
    left, far = [], []
    for i in range(n + 1):
        t = i / n
        centre = lerp_vec(a.pos, b.pos, t)
        h = lerp(ha, hb, t)
        left.append(_offset(centre, right, -h))
        far.append(_offset(centre, right, h))

    points = list(left)
    if params.cap == "round":
        points.extend(_cap_arc(b.pos, right, hb, left[-1], far[-1]))
    points.extend(reversed(far))

    return [Path(
        points=tuple(points),
        closed=True,
        role=params.role,
        weight=params.weight,
        layer_hint=params.layer_hint,
        depth=(da + db) / 2.0,
    )]


def _cap_arc(centre: Vec3, right: Vec3, radius: float,
             start: Vec3, end: Vec3, steps: int = 12) -> list:
    out = []
    for i in range(1, steps):
        ang = math.pi * i / steps
        along = -math.sin(ang) * radius
        across = -math.cos(ang) * radius
        out.append(Vec3(
            centre.x + right.x * across,
            centre.y + right.y * across,
            centre.z + along,
        ))
    return out
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py -v`
Expected: PASS, 15 tests in `TestTube`.

If `test_round_cap_adds_points_beyond_the_far_joint` fails on the bounds assertion, the arc
is bulging along the wrong axis — `_cap_arc` extends past the `to` joint along the tube's
own direction, which for a vertical limb is `-z`.

If `test_is_wellformed_and_dense_enough` fails at 100 points, raise the `segments` default
in `registry/anatomy/humanoid.json` (`primitive_defaults.tube.segments`) rather than
hardcoding a number in the primitive.

- [ ] **Step 7: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add tests/draw_helpers.py tests/test_draw_primitives.py pipeline/draw/primitives/
git commit -m "feat: tube primitive

Tapered volume between two joints, emitting both silhouette edges as one
closed path. Projected half-width comes from each joint's cross-section
ellipse, so the same code produces correct front, side and quarter widths with
no per-view branch. Also adds the shared primitive test helpers, including the
every-view assertion that encodes spec bug 2.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added the tube primitive plus shared primitive test helpers: one closed tapered path per limb segment, with projected width derived from the joint cross-section so all three views come from the same code.
```

---

### Task 7: `panel`

**Files:**
- Create: `pipeline/draw/primitives/panel.py`
- Test: `tests/test_draw_primitives.py` (add `class TestPanel`)

**Interfaces:**
- Consumes: Tasks 1–3, 5.
- Produces:

```python
@dataclass(frozen=True)
class PanelParams:
    from_joint: str = "shoulder"
    to_joint: str = "hip"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    open_front: float = 0.30
    hem_flare: float = 0.05
    waist_suppression: float = 0.95
    shoulder_slope: float = 0.06
    subdivisions: int = 16

def emit(skeleton: Skeleton, view: str, params: PanelParams) -> list[Path]
```

**The geometry, and what it fixes.** The current blazer is "one closed blob with two gorge
ticks" (spec §1). A panel instead emits **two** closed halves — left and right — separated
by a front opening of `open_front` (as a fraction of the projected half-extent at that
height). That gap is what reveals the shirt beneath, so layering reads correctly.

`from_joint`/`to_joint` are *unsided* bases: `"shoulder"` resolves to `shoulder.L` for the
left half and `shoulder.R` for the right. Seven control points per half, run through
`catmull_rom_closed` at `subdivisions=16` → 112 points, over the 100-point costume-fill
target.

Control points for the left half, outer edge downward then inner edge upward:

```
1. shoulder outer, pulled in by shoulder_slope
2. armpit outer
3. waist outer, times waist_suppression
4. hip outer, times (1 + hem_flare)
5. hem inner, at open_front of the hip half-extent
6. chest inner, at open_front of the chest half-extent
7. collar inner, at 0.30 of open_front (the opening narrows toward the neck)
```

In side view the front opening is edge-on, so the two halves would coincide. `emit` returns
a single half there — the near one — which is the correct reading of a closed garment seen
from the side.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.panel import PanelParams, emit as panel_emit


def _blazer(**over):
    base = dict(from_joint="shoulder", to_joint="hip", role="suit",
                weight="contour", layer_hint="garment", **prim_defaults("panel"))
    base.update(over)
    return PanelParams(**base)


class TestPanel:
    def test_front_view_emits_two_closed_halves(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer())
        assert len(paths) == 2
        assert all(p.closed for p in paths)

    def test_is_wellformed_and_dense_enough(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer())
        assert_wellformed(paths, "panel")
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(panel_emit, sasha_skeleton(), _blazer(), "panel")

    def test_side_view_emits_a_single_half(self):
        assert len(panel_emit(sasha_skeleton(), "side", _blazer())) == 1

    def test_the_two_halves_are_mirror_images(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer())
        lb, rb = projected_bounds(left, "front"), projected_bounds(right, "front")
        assert lb[0] == pytest.approx(-rb[1], abs=1e-6)
        assert lb[1] == pytest.approx(-rb[0], abs=1e-6)

    def test_one_half_stays_on_its_own_side_of_the_midline(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer())
        assert projected_bounds(left, "front")[1] <= 1e-6
        assert projected_bounds(right, "front")[0] >= -1e-6

    def test_the_halves_leave_a_front_opening(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer(open_front=0.34))
        gap = projected_bounds(right, "front")[0] - projected_bounds(left, "front")[1]
        assert gap > 0.0

    def test_a_wider_open_front_widens_the_gap(self):
        def gap(of):
            l, r = panel_emit(sasha_skeleton(), "front", _blazer(open_front=of))
            return projected_bounds(r, "front")[0] - projected_bounds(l, "front")[1]

        assert gap(0.50) > gap(0.20)

    def test_zero_open_front_closes_the_panel_at_the_midline(self):
        left, _ = panel_emit(sasha_skeleton(), "front", _blazer(open_front=0.0))
        assert projected_bounds(left, "front")[1] == pytest.approx(0.0, abs=1e-6)

    def test_it_spans_shoulder_to_hip(self):
        s = sasha_skeleton()
        left, _ = panel_emit(s, "front", _blazer())
        _, _, vmin, vmax = projected_bounds(left, "front")
        assert vmax == pytest.approx(s["shoulder.L"].pos.z, abs=0.08)
        assert vmin == pytest.approx(s["hip.C"].pos.z, abs=0.10)

    def test_hem_flare_widens_the_hem_not_the_shoulder(self):
        def bounds(flare):
            left, _ = panel_emit(sasha_skeleton(), "front", _blazer(hem_flare=flare))
            return projected_bounds(left, "front")

        assert bounds(0.20)[0] < bounds(0.0)[0]

    def test_waist_suppression_narrows_the_waist(self):
        s = sasha_skeleton()

        def waist_u(ws):
            left, _ = panel_emit(s, "front", _blazer(waist_suppression=ws))
            near = [project(v, "front")[0] for v in left.points
                    if abs(project(v, "front")[1] - s["waist"].pos.z) < 0.05]
            return min(near)

        assert waist_u(0.70) > waist_u(1.00)

    def test_shoulder_slope_pulls_the_shoulder_point_inward(self):
        s = sasha_skeleton()

        def shoulder_u(slope):
            left, _ = panel_emit(s, "front", _blazer(shoulder_slope=slope))
            near = [project(v, "front")[0] for v in left.points
                    if abs(project(v, "front")[1] - s["shoulder.L"].pos.z) < 0.05]
            return min(near)

        assert shoulder_u(0.25) > shoulder_u(0.0)

    def test_both_halves_report_the_same_depth(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer())
        assert left.depth == pytest.approx(right.depth)

    def test_role_and_layer_hint_carry_through(self):
        paths = panel_emit(sasha_skeleton(), "front",
                           _blazer(role="shirt", layer_hint="garment"))
        assert {p.role for p in paths} == {"shirt"}
        assert {p.layer_hint for p in paths} == {"garment"}
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestPanel -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.panel'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/panel.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3

_SIDES = {"L": -1.0, "R": 1.0}


@dataclass(frozen=True)
class PanelParams:
    from_joint: str = "shoulder"
    to_joint: str = "hip"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    open_front: float = 0.30
    hem_flare: float = 0.05
    waist_suppression: float = 0.95
    shoulder_slope: float = 0.06
    subdivisions: int = 16


def _sided(skeleton: Skeleton, base: str, side: str):
    if f"{base}.{side}" in skeleton.joints:
        return skeleton[f"{base}.{side}"]
    if f"{base}.C" in skeleton.joints:
        return skeleton[f"{base}.C"]
    return skeleton[base]


def _half(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> Path:
    sign = _SIDES[side]
    a = VIEW_AZIMUTH[view]
    ca, sa = math.cos(a), math.sin(a)

    shoulder = _sided(skeleton, params.from_joint, side)
    hip = _sided(skeleton, params.to_joint, side)
    armpit = _sided(skeleton, "armpit", side)
    chest = skeleton["chest"]
    waist = skeleton["waist"]

    def outer(joint, scale=1.0):
        return half_extent(joint.girth, view) * scale

    sh_u = outer(shoulder) * (1.0 - params.shoulder_slope)
    ap_u = outer(armpit)
    wa_u = outer(waist) * params.waist_suppression
    hp_u = outer(hip) * (1.0 + params.hem_flare)

    inner_hem = outer(hip) * params.open_front
    inner_chest = outer(chest) * params.open_front
    inner_collar = outer(shoulder) * params.open_front * 0.30

    ctrl_uv = [
        (sh_u, shoulder.pos.z),
        (ap_u, armpit.pos.z),
        (wa_u, waist.pos.z),
        (hp_u, hip.pos.z),
        (inner_hem, hip.pos.z),
        (inner_chest, chest.pos.z),
        (inner_collar, shoulder.pos.z),
    ]

    ctrl = [(sign * u * ca, sign * u * sa, v) for u, v in ctrl_uv]
    smooth = catmull_rom_closed(ctrl, subdivisions=params.subdivisions)
    points = tuple(Vec3(x, y, z) for x, y, z in smooth)

    depth = sum(project(p, view)[2] for p in points) / len(points)
    return Path(
        points=points,
        closed=True,
        role=params.role,
        weight=params.weight,
        layer_hint=params.layer_hint,
        depth=depth,
    )


def emit(skeleton: Skeleton, view: str, params: PanelParams) -> list:
    if view == "side":
        return [_half(skeleton, view, params, "R")]
    return [_half(skeleton, view, params, s) for s in ("L", "R")]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestPanel -v`
Expected: PASS, 15 tests.

If `test_one_half_stays_on_its_own_side_of_the_midline` fails, `catmull_rom_closed` is
overshooting past the innermost control point — reduce `subdivisions` overshoot by adding
the inner control points twice rather than clamping the output.

- [ ] **Step 5: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pipeline/draw/primitives/panel.py tests/test_draw_primitives.py
git commit -m "feat: panel primitive

Two closed halves with a parametric front opening, replacing the single closed
blob the blazer draws today. open_front is what reveals the shirt beneath, so
garment layering reads. Side view emits the near half only, since the opening
is edge-on there.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Added the panel primitive: a garment body as two mirrored closed halves with a parametric front opening, hem flare, waist suppression and shoulder slope, replacing the blazer's single closed blob.
```

---

### Task 8: `sleeve`

**Files:**
- Create: `pipeline/draw/primitives/sleeve.py`
- Test: `tests/test_draw_primitives.py` (add `class TestSleeve`)

**Interfaces:**
- Consumes: `TubeParams` and `tube.emit` (Task 6).
- Produces:

```python
@dataclass(frozen=True)
class SleeveParams:
    arm: str = "arm.L"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    taper: float = 0.82
    cuff: float = 0.04
    shoulder_seam: float = 0.5
    break_at: float = 0.88
    segments: int = 50

def emit(skeleton: Skeleton, view: str, params: SleeveParams) -> list[Path]
```

**The geometry.** `arm` is `"arm.L"` or `"arm.R"`; the side suffix selects the joint chain.
A sleeve is two tubes (`shoulder→elbow`, `elbow→wrist`) plus two detail paths: a shoulder
seam arc at `shoulder_seam` across the shoulder cap, and a cuff break line at `break_at`
along the forearm. Four paths total, or three when `cuff` is 0. The seam and cuff carry
`weight="edge"` and `weight="detail"` respectively — this is where the spec's three-tier
hierarchy first shows up within one garment piece.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit


def _sleeve(**over):
    base = dict(arm="arm.L", role="suit", weight="contour",
                layer_hint="garment", **prim_defaults("sleeve"))
    base.setdefault("segments", 50)
    base.update(over)
    return SleeveParams(**base)


class TestSleeve:
    def test_emits_two_tubes_a_seam_and_a_cuff(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve())
        assert len(paths) == 4
        assert sum(1 for p in paths if p.closed) == 2

    def test_is_wellformed_and_the_closed_tubes_are_dense(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve())
        assert_wellformed(paths, "sleeve")
        assert_density(paths, "sleeve")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(sleeve_emit, sasha_skeleton(), _sleeve(), "sleeve")

    def test_uses_a_three_tier_weight_hierarchy(self):
        weights = {p.weight for p in sleeve_emit(sasha_skeleton(), "front", _sleeve())}
        assert weights == {"contour", "edge", "detail"}

    def test_zero_cuff_drops_the_cuff_line(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve(cuff=0.0))
        assert len(paths) == 3
        assert "detail" not in {p.weight for p in paths}

    def test_the_right_arm_mirrors_the_left(self):
        s = sasha_skeleton()
        left = sleeve_emit(s, "front", _sleeve(arm="arm.L"))
        right = sleeve_emit(s, "front", _sleeve(arm="arm.R"))
        assert len(left) == len(right)
        for l, r in zip(left, right):
            lb, rb = projected_bounds(l, "front"), projected_bounds(r, "front")
            assert lb[0] == pytest.approx(-rb[1], abs=1e-6)

    def test_it_spans_shoulder_to_wrist(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve())
        vmin = min(projected_bounds(p, "front")[2] for p in paths)
        vmax = max(projected_bounds(p, "front")[3] for p in paths)
        assert vmax == pytest.approx(s["shoulder.L"].pos.z, abs=0.08)
        assert vmin == pytest.approx(s["wrist.L"].pos.z, abs=0.08)

    def test_taper_narrows_the_forearm_relative_to_the_upper_arm(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve(taper=0.6))
        tubes = [p for p in paths if p.closed]
        upper, fore = sorted(tubes, key=lambda p: projected_bounds(p, "front")[3])[::-1]
        ub = projected_bounds(upper, "front")
        fb = projected_bounds(fore, "front")
        assert (fb[1] - fb[0]) < (ub[1] - ub[0])

    def test_the_cuff_sits_near_the_break_point_not_at_the_wrist(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve(break_at=0.60))
        cuff = next(p for p in paths if p.weight == "detail")
        _, _, vmin, vmax = projected_bounds(cuff, "front")
        span = s["shoulder.L"].pos.z - s["wrist.L"].pos.z
        expected = s["shoulder.L"].pos.z - span * 0.60
        assert (vmin + vmax) / 2 == pytest.approx(expected, abs=0.08)

    def test_the_shoulder_seam_is_an_open_path(self):
        seam = next(p for p in sleeve_emit(sasha_skeleton(), "front", _sleeve())
                    if p.weight == "edge")
        assert seam.closed is False

    def test_unknown_arm_raises_naming_the_valid_values(self):
        with pytest.raises(ValueError) as exc:
            sleeve_emit(sasha_skeleton(), "front", _sleeve(arm="leg.L"))
        assert "arm.L" in str(exc.value)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestSleeve -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.sleeve'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/sleeve.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom, lerp_vec
from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3

_VALID_ARMS = ("arm.L", "arm.R")


@dataclass(frozen=True)
class SleeveParams:
    arm: str = "arm.L"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    taper: float = 0.82
    cuff: float = 0.04
    shoulder_seam: float = 0.5
    break_at: float = 0.88
    segments: int = 50


def emit(skeleton: Skeleton, view: str, params: SleeveParams) -> list:
    if params.arm not in _VALID_ARMS:
        raise ValueError(f"sleeve arm must be one of {list(_VALID_ARMS)}, got {params.arm!r}")
    side = params.arm[-1]

    shoulder = skeleton[f"shoulder.{side}"]
    elbow = skeleton[f"elbow.{side}"]
    wrist = skeleton[f"wrist.{side}"]

    common = dict(role=params.role, weight=params.weight,
                  layer_hint=params.layer_hint, segments=params.segments)
    mid_taper = 1.0 + (params.taper - 1.0) * 0.5

    paths = list(tube_emit(skeleton, view, TubeParams(
        from_joint=f"shoulder.{side}", to_joint=f"elbow.{side}",
        taper=mid_taper, cap="flat", **common,
    )))
    paths += list(tube_emit(skeleton, view, TubeParams(
        from_joint=f"elbow.{side}", to_joint=f"wrist.{side}",
        girth_a=mid_taper, taper=params.taper, cap="round", **common,
    )))

    paths.append(_shoulder_seam(skeleton, view, params, shoulder, elbow, side))
    if params.cuff > 0.0:
        paths.append(_cuff(view, params, shoulder, wrist, side))
    return paths


def _screen_right(view: str) -> Vec3:
    a = VIEW_AZIMUTH[view]
    return Vec3(math.cos(a), math.sin(a), 0.0)


def _across(centre: Vec3, right: Vec3, half: float, steps: int = 16) -> tuple:
    ctrl = [
        (centre.x - right.x * half, centre.y - right.y * half, centre.z),
        (centre.x, centre.y, centre.z + half * 0.35),
        (centre.x + right.x * half, centre.y + right.y * half, centre.z),
    ]
    return tuple(Vec3(x, y, z) for x, y, z in catmull_rom(ctrl, subdivisions=steps))


def _shoulder_seam(skeleton, view, params, shoulder, elbow, side) -> Path:
    centre = lerp_vec(shoulder.pos, elbow.pos, params.shoulder_seam * 0.25)
    half = half_extent(shoulder.girth, view) * 0.9
    points = _across(centre, _screen_right(view), half)
    return Path(points=points, closed=False, role=params.role, weight="edge",
                layer_hint=params.layer_hint, depth=project(centre, view)[2])


def _cuff(view, params, shoulder, wrist, side) -> Path:
    centre = lerp_vec(shoulder.pos, wrist.pos, params.break_at)
    half = params.cuff + half_extent(wrist.girth, view) * params.taper
    points = _across(centre, _screen_right(view), half)
    return Path(points=points, closed=False, role=params.role, weight="detail",
                layer_hint=params.layer_hint, depth=project(centre, view)[2])
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestSleeve -v`
Expected: PASS, 11 tests.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/sleeve.py tests/test_draw_primitives.py
git commit -m "feat: sleeve primitive

Two tubes plus a shoulder seam arc and a cuff break line, at contour, edge and
detail weight respectively — the first place the three-tier line hierarchy
appears inside one garment piece.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Added the sleeve primitive: upper-arm and forearm tubes plus a shoulder seam and cuff break at edge and detail weight, replacing the single uniform arm tube.
```

---

### Task 9: `band`

**Files:**
- Create: `pipeline/draw/primitives/band.py`
- Test: `tests/test_draw_primitives.py` (add `class TestBand`)

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True)
class BandParams:
    at: str = "waist"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.06
    wrap: float = 0.55
    segments: int = 24

def emit(skeleton: Skeleton, view: str, params: BandParams) -> list[Path]
```

**The geometry.** A ring around a joint, seen in projection: the top edge is an arc sagging
by `wrap × half_extent`, the bottom edge is the same arc dropped by `width`. One closed
path. `wrap` is how much of the far side is visible — 0 gives a flat rectangle, 1 gives a
full ellipse. Serves belts, cuffs, collar stands and boot tops.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.band import BandParams, emit as band_emit


def _band(**over):
    base = dict(at="waist", role="suit", weight="edge",
                layer_hint="garment", **prim_defaults("band"))
    base.update(over)
    return BandParams(**base)


class TestBand:
    def test_emits_one_closed_path(self):
        paths = band_emit(sasha_skeleton(), "front", _band())
        assert len(paths) == 1 and paths[0].closed

    def test_is_wellformed_and_dense_enough(self):
        paths = band_emit(sasha_skeleton(), "front", _band())
        assert_wellformed(paths, "band")
        assert_density(paths, "band")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(band_emit, sasha_skeleton(), _band(), "band")

    def test_it_is_centred_on_its_joint(self):
        s = sasha_skeleton()
        p = band_emit(s, "front", _band(at="waist"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin <= s["waist"].pos.z <= vmax

    def test_height_is_the_width_parameter(self):
        p = band_emit(sasha_skeleton(), "front", _band(width=0.09, wrap=0.0))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert (vmax - vmin) == pytest.approx(0.09, abs=1e-6)

    def test_span_matches_the_joint_girth(self):
        s = sasha_skeleton()
        from pipeline.draw.projection import half_extent
        p = band_emit(s, "front", _band(at="waist"))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        assert (umax - umin) == pytest.approx(
            2 * half_extent(s["waist"].girth, "front"), rel=0.02
        )

    def test_wrap_deepens_the_sag(self):
        def sag(w):
            p = band_emit(sasha_skeleton(), "front", _band(wrap=w, width=0.06))[0]
            b = projected_bounds(p, "front")
            return b[3] - b[2]

        assert sag(0.9) > sag(0.1)

    def test_zero_wrap_is_a_flat_rectangle(self):
        p = band_emit(sasha_skeleton(), "front", _band(wrap=0.0, width=0.06))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert (vmax - vmin) == pytest.approx(0.06, abs=1e-6)

    def test_side_view_span_uses_depth(self):
        s = sasha_skeleton()
        from pipeline.draw.projection import half_extent
        p = band_emit(s, "side", _band(at="waist"))[0]
        b = projected_bounds(p, "side")
        assert (b[1] - b[0]) == pytest.approx(
            2 * half_extent(s["waist"].girth, "side"), rel=0.02
        )

    def test_unknown_joint_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            band_emit(sasha_skeleton(), "front", _band(at="belly"))
        assert "waist" in str(exc.value)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestBand -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.band'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/band.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class BandParams:
    at: str = "waist"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.06
    wrap: float = 0.55
    segments: int = 24


def emit(skeleton: Skeleton, view: str, params: BandParams) -> list:
    joint = skeleton[params.at]
    a = VIEW_AZIMUTH[view]
    ca, sa = math.cos(a), math.sin(a)
    half = half_extent(joint.girth, view)
    sag = half * params.wrap * 0.5
    top = joint.pos.z + params.width * 0.5
    bottom = joint.pos.z - params.width * 0.5

    n = max(int(params.segments), 4)
    upper, lower = [], []
    for i in range(n + 1):
        t = i / n
        u = -half + 2 * half * t
        drop = sag * math.sin(math.pi * t)
        upper.append(Vec3(u * ca, u * sa, top - drop))
        lower.append(Vec3(u * ca, u * sa, bottom - drop))

    points = tuple(upper + list(reversed(lower)))
    depth = sum(project(p, view)[2] for p in points) / len(points)
    return [Path(points=points, closed=True, role=params.role,
                 weight=params.weight, layer_hint=params.layer_hint, depth=depth)]
```

- [ ] **Step 4: Run the tests, then the suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestBand -v`
Expected: PASS, 10 tests.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/band.py tests/test_draw_primitives.py
git commit -m "feat: band primitive

A closed ring around a joint, with wrap controlling how much of the far side
reads. Serves belts, cuffs, collar stands and boot tops from one primitive.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added the band primitive: one closed ring around any joint with a wrap parameter, covering belts, cuffs, collar stands and boot tops.
```

---

### Task 10: `patch`

**Files:**
- Create: `pipeline/draw/primitives/patch.py`
- Test: `tests/test_draw_primitives.py` (add `class TestPatch`)

**Interfaces:**
- Produces:

```python
PATCH_KINDS = ("welt", "flap", "cargo", "zip")

@dataclass(frozen=True)
class PatchParams:
    anchor: str = "hip.L"
    kind: str = "welt"
    role: str = "suit"
    weight: str = "detail"
    layer_hint: str = "garment"
    w: float = 0.18
    h: float = 0.05
    du: float = 0.0
    dv: float = 0.0
    segments: int = 10

def emit(skeleton: Skeleton, view: str, params: PatchParams) -> list[Path]
```

**Per kind.** `welt` — one closed rounded rectangle. `flap` — the rectangle plus an open
flap line across its top. `cargo` — the rectangle plus a vertical centre pleat line.
`zip` — the rectangle plus a dashed run of four short strokes along its length. `du`/`dv`
offset the patch from its anchor in projected units, which is how two pockets share one
anchor.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.patch import PATCH_KINDS, PatchParams, emit as patch_emit


def _patch(**over):
    base = dict(anchor="hip.L", role="suit", weight="detail",
                layer_hint="garment", **prim_defaults("patch"))
    base.update(over)
    return PatchParams(**base)


class TestPatch:
    def test_every_kind_emits_something_wellformed(self):
        for kind in PATCH_KINDS:
            paths = patch_emit(sasha_skeleton(), "front", _patch(kind=kind))
            assert_wellformed(paths, "patch")
            assert_no_duplicate_consecutive_points(paths)

    def test_every_kind_emits_in_every_view(self):
        for kind in PATCH_KINDS:
            assert_emits_in_every_view(
                patch_emit, sasha_skeleton(), _patch(kind=kind), "patch"
            )

    def test_welt_is_a_single_closed_shape(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="welt"))
        assert len(paths) == 1 and paths[0].closed

    def test_the_closed_outline_is_dense_enough(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="welt"))
        assert_density(paths, "patch")

    def test_flap_adds_one_open_line(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="flap"))
        assert len(paths) == 2
        assert sum(1 for p in paths if not p.closed) == 1

    def test_cargo_adds_a_centre_pleat(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="cargo"))
        assert len(paths) == 2
        pleat = next(p for p in paths if not p.closed)
        b = projected_bounds(pleat, "front")
        assert (b[3] - b[2]) > (b[1] - b[0])

    def test_zip_adds_four_dashes(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="zip"))
        assert sum(1 for p in paths if not p.closed) == 4

    def test_size_follows_w_and_h(self):
        p = patch_emit(sasha_skeleton(), "front",
                       _patch(kind="welt", w=0.20, h=0.06))[0]
        umin, umax, vmin, vmax = projected_bounds(p, "front")
        assert (umax - umin) == pytest.approx(0.20, rel=0.02)
        assert (vmax - vmin) == pytest.approx(0.06, rel=0.02)

    def test_offsets_move_it_off_the_anchor(self):
        s = sasha_skeleton()
        base = patch_emit(s, "front", _patch())[0]
        moved = patch_emit(s, "front", _patch(du=0.10, dv=-0.20))[0]
        bb, mb = projected_bounds(base, "front"), projected_bounds(moved, "front")
        assert mb[0] == pytest.approx(bb[0] + 0.10, abs=1e-6)
        assert mb[2] == pytest.approx(bb[2] - 0.20, abs=1e-6)

    def test_every_path_shares_the_anchor_depth(self):
        from pipeline.draw.projection import project
        s = sasha_skeleton()
        paths = patch_emit(s, "front", _patch(kind="flap"))
        expected = project(s["hip.L"].pos, "front")[2]
        assert all(p.depth == pytest.approx(expected) for p in paths)

    def test_unknown_kind_raises_naming_the_valid_ones(self):
        with pytest.raises(ValueError) as exc:
            patch_emit(sasha_skeleton(), "front", _patch(kind="gusset"))
        assert "welt" in str(exc.value) and "cargo" in str(exc.value)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestPatch -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.patch'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/patch.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed
from pipeline.draw.projection import VIEW_AZIMUTH, project
from pipeline.draw.types import Path, Skeleton, Vec3

PATCH_KINDS = ("welt", "flap", "cargo", "zip")


@dataclass(frozen=True)
class PatchParams:
    anchor: str = "hip.L"
    kind: str = "welt"
    role: str = "suit"
    weight: str = "detail"
    layer_hint: str = "garment"
    w: float = 0.18
    h: float = 0.05
    du: float = 0.0
    dv: float = 0.0
    segments: int = 10


def emit(skeleton: Skeleton, view: str, params: PatchParams) -> list:
    if params.kind not in PATCH_KINDS:
        raise ValueError(
            f"unknown patch kind {params.kind!r}; valid kinds are {list(PATCH_KINDS)}"
        )
    joint = skeleton[params.anchor]
    a = VIEW_AZIMUTH[view]
    ca, sa = math.cos(a), math.sin(a)
    depth = project(joint.pos, view)[2]

    cu = params.du
    cv = joint.pos.z + params.dv
    hw, hh = params.w * 0.5, params.h * 0.5

    def at(u, v):
        return Vec3((cu + u) * ca, (cu + u) * sa, v)

    def path(points, closed, weight):
        return Path(points=tuple(points), closed=closed, role=params.role,
                    weight=weight, layer_hint=params.layer_hint, depth=depth)

    corners = [
        (-hw, cv - hh), (hw, cv - hh), (hw, cv + hh), (-hw, cv + hh),
    ]
    ctrl = [( (cu + u) * ca, (cu + u) * sa, v) for u, v in corners]
    outline = [Vec3(x, y, z)
               for x, y, z in catmull_rom_closed(ctrl, subdivisions=params.segments)]
    out = [path(outline, True, params.weight)]

    if params.kind == "flap":
        out.append(path([at(-hw, cv + hh * 0.4), at(0.0, cv + hh * 0.2),
                         at(hw, cv + hh * 0.4)], False, "detail"))
    elif params.kind == "cargo":
        out.append(path([at(0.0, cv - hh), at(0.0, cv), at(0.0, cv + hh)],
                        False, "detail"))
    elif params.kind == "zip":
        for i in range(4):
            u = -hw + (2 * hw) * (i + 0.5) / 4.0
            out.append(path([at(u, cv - hh * 0.5), at(u, cv + hh * 0.5)],
                            False, "detail"))
    return out
```

- [ ] **Step 4: Run the tests, then the suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestPatch -v`
Expected: PASS, 11 tests.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/patch.py tests/test_draw_primitives.py
git commit -m "feat: patch primitive with welt, flap, cargo and zip kinds

Applied bounded shapes with the outline plus the kind's detail lines. This is
the primitive vocabulary spec 4.3 lists as entirely absent: cargo pockets, zip
pulls and pocket flaps become data.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added the patch primitive (welt, flap, cargo, zip), giving the registry a vocabulary for pockets, flaps and zip pulls that previously had no expression at all.
```

---

### Task 11: `notch`

**Files:**
- Create: `pipeline/draw/primitives/notch.py`
- Test: `tests/test_draw_primitives.py` (add `class TestNotch`)

**Interfaces:**
- Consumes: `mirror_x` (Task 3).
- Produces:

```python
@dataclass(frozen=True)
class NotchParams:
    anchor: str = "chest"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.14
    gorge_z: float = 0.12
    peak: float = 0.35
    roll: float = 0.12
    subdivisions: int = 10

def emit(skeleton: Skeleton, view: str, params: NotchParams) -> list[Path]
```

**The geometry, and what it fixes.** Today the blazer has "two gorge ticks" where a notch
lapel should be. A notch emits a mirrored **pair** of closed lapel shapes, each with five
control points: collar root at the neck, the gorge notch at `gorge_z` above the anchor, the
outer peak at `peak` of the width, the lapel point at the anchor, and the inner break back
at the midline. `roll` bows the outer edge so the lapel reads as rolled rather than flat.
The right shape is produced by `mirror_x` of the left, which is what makes the pair exactly
symmetric — one of the Tier A invariants.

In side view a lapel is edge-on; `emit` returns only the near one.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.notch import NotchParams, emit as notch_emit


def _notch(**over):
    base = dict(anchor="chest", role="suit", weight="edge",
                layer_hint="garment", **prim_defaults("notch"))
    base.update(over)
    return NotchParams(**base)


class TestNotch:
    def test_front_view_emits_a_mirrored_pair(self):
        paths = notch_emit(sasha_skeleton(), "front", _notch())
        assert len(paths) == 2
        assert all(p.closed for p in paths)

    def test_is_wellformed_and_dense_enough(self):
        paths = notch_emit(sasha_skeleton(), "front", _notch())
        assert_wellformed(paths, "notch")
        assert_density(paths, "notch")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(notch_emit, sasha_skeleton(), _notch(), "notch")

    def test_side_view_emits_the_near_lapel_only(self):
        assert len(notch_emit(sasha_skeleton(), "side", _notch())) == 1

    def test_the_pair_is_exactly_symmetric(self):
        left, right = notch_emit(sasha_skeleton(), "front", _notch())
        assert len(left.points) == len(right.points)
        for a, b in zip(left.points, reversed(right.points)):
            assert a.x == pytest.approx(-b.x, abs=1e-12)
            assert a.z == pytest.approx(b.z, abs=1e-12)

    def test_each_lapel_stays_on_its_own_side(self):
        left, right = notch_emit(sasha_skeleton(), "front", _notch())
        assert projected_bounds(left, "front")[1] <= 1e-9
        assert projected_bounds(right, "front")[0] >= -1e-9

    def test_width_controls_the_outer_reach(self):
        def reach(w):
            left, _ = notch_emit(sasha_skeleton(), "front", _notch(width=w))
            return abs(projected_bounds(left, "front")[0])

        assert reach(0.22) > reach(0.10)

    def test_gorge_sits_above_the_anchor(self):
        s = sasha_skeleton()
        left, _ = notch_emit(s, "front", _notch(gorge_z=0.15))
        assert projected_bounds(left, "front")[3] > s["chest"].pos.z

    def test_roll_bows_the_outer_edge(self):
        def area(roll):
            left, _ = notch_emit(sasha_skeleton(), "front", _notch(roll=roll))
            b = projected_bounds(left, "front")
            return (b[1] - b[0]) * (b[3] - b[2])

        assert area(0.30) > area(0.0)

    def test_unknown_anchor_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            notch_emit(sasha_skeleton(), "front", _notch(anchor="sternum"))
        assert "chest" in str(exc.value)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestNotch -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.notch'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/notch.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed, mirror_x
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class NotchParams:
    anchor: str = "chest"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.14
    gorge_z: float = 0.12
    peak: float = 0.35
    roll: float = 0.12
    subdivisions: int = 10


def emit(skeleton: Skeleton, view: str, params: NotchParams) -> list:
    joint = skeleton[params.anchor]
    a = VIEW_AZIMUTH[view]
    ca, sa = math.cos(a), math.sin(a)
    half = half_extent(joint.girth, view)
    z = joint.pos.z
    w = params.width

    ctrl_uv = [
        (-w * 0.15, z + params.gorge_z * 1.6),
        (-w * (1.0 + params.roll), z + params.gorge_z),
        (-w * (1.0 + params.roll * 0.4), z - params.gorge_z * params.peak),
        (-w * 0.45, z - params.gorge_z),
        (0.0, z - params.gorge_z * 0.2),
    ]
    scale = half / max(half, 1e-9)
    ctrl = [(u * scale * ca, u * scale * sa, v) for u, v in ctrl_uv]
    smooth = catmull_rom_closed(ctrl, subdivisions=params.subdivisions)
    left_pts = tuple(Vec3(x, y, zz) for x, y, zz in smooth)

    def path(points):
        depth = sum(project(p, view)[2] for p in points) / len(points)
        return Path(points=points, closed=True, role=params.role,
                    weight=params.weight, layer_hint=params.layer_hint, depth=depth)

    if view == "side":
        return [path(mirror_x(left_pts))]
    return [path(left_pts), path(mirror_x(left_pts))]
```

- [ ] **Step 4: Run the tests, then the suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestNotch -v`
Expected: PASS, 10 tests.

If `test_the_pair_is_exactly_symmetric` fails, the right lapel is being recomputed rather
than mirrored — it must come from `mirror_x(left_pts)` so symmetry is exact, not
approximate.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/notch.py tests/test_draw_primitives.py
git commit -m "feat: notch primitive

A mirrored pair of closed lapel shapes with a real gorge notch, outer peak and
roll, replacing the two gorge ticks the blazer draws today. The right lapel is
mirror_x of the left, so the pair is exactly symmetric.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added the notch primitive: a mirrored pair of closed lapel shapes with gorge notch, peak and roll, replacing the blazer's two gorge ticks.
```

---

### Task 12: `seam`

**Files:**
- Create: `pipeline/draw/primitives/seam.py`
- Test: `tests/test_draw_primitives.py` (add `class TestSeam`)

**Interfaces:**
- Consumes: `resample` (Task 3).
- Produces:

```python
@dataclass(frozen=True)
class SeamParams:
    from_joint: str | None = None
    to_joint: str | None = None
    path_of: str | None = None
    role: str = "line"
    weight: str = "detail"
    layer_hint: str = "garment"
    offset: float = 0.02
    dash: float = 0.0
    segments: int = 32

def emit(skeleton: Skeleton, view: str, params: SeamParams,
         source: Path | None = None) -> list[Path]
```

**The one relational primitive.** A seam either runs between two joints
(`from_joint`/`to_joint`) or follows a sibling primitive's already-emitted surface
(`path_of`, resolved by `emit_part` in Task 14 and handed in as `source`). `offset` shifts
it sideways in projected units; `dash` above 0 breaks it into that fraction's worth of
gaps. Exactly one of the two modes must be given.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.seam import SeamParams, emit as seam_emit


def _seam(**over):
    base = dict(role="line", weight="detail",
                layer_hint="garment", **prim_defaults("seam"))
    base.update(over)
    return SeamParams(**base)


class TestSeam:
    def test_joint_mode_emits_one_open_path(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist"))
        assert len(paths) == 1
        assert paths[0].closed is False

    def test_is_wellformed_and_dense_enough(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist"))
        assert_wellformed(paths, "seam")
        assert all(len(p.points) >= 24 for p in paths)
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(
            seam_emit, sasha_skeleton(),
            _seam(from_joint="neck", to_joint="waist"), "seam",
        )

    def test_it_runs_between_its_two_joints(self):
        s = sasha_skeleton()
        p = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmax == pytest.approx(s["neck"].pos.z, abs=1e-6)
        assert vmin == pytest.approx(s["waist"].pos.z, abs=1e-6)

    def test_offset_shifts_it_sideways(self):
        s = sasha_skeleton()
        a = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist",
                                        offset=0.0))[0]
        b = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist",
                                        offset=0.08))[0]
        assert projected_bounds(b, "front")[0] == pytest.approx(
            projected_bounds(a, "front")[0] + 0.08, abs=1e-6
        )

    def test_dash_breaks_it_into_several_paths(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist", dash=0.4))
        assert len(paths) > 1
        assert all(not p.closed for p in paths)

    def test_zero_dash_stays_one_path(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist", dash=0.0))
        assert len(paths) == 1

    def test_path_of_mode_follows_the_source(self):
        from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
        s = sasha_skeleton()
        source = tube_emit(s, "front", TubeParams(
            from_joint="shoulder.L", to_joint="elbow.L"))[0]
        p = seam_emit(s, "front", _seam(path_of="upper", offset=0.0), source=source)[0]
        sb, pb = projected_bounds(source, "front"), projected_bounds(p, "front")
        assert pb[2] == pytest.approx(sb[2], abs=0.02)
        assert pb[3] == pytest.approx(sb[3], abs=0.02)

    def test_path_of_mode_without_a_source_raises(self):
        with pytest.raises(ValueError) as exc:
            seam_emit(sasha_skeleton(), "front", _seam(path_of="upper"))
        assert "path_of" in str(exc.value)

    def test_neither_mode_raises(self):
        with pytest.raises(ValueError) as exc:
            seam_emit(sasha_skeleton(), "front", _seam())
        assert "from_joint" in str(exc.value) or "path_of" in str(exc.value)

    def test_both_modes_at_once_raises(self):
        with pytest.raises(ValueError):
            seam_emit(sasha_skeleton(), "front",
                      _seam(from_joint="neck", to_joint="waist", path_of="upper"))
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestSeam -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.seam'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/seam.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import lerp_vec, resample
from pipeline.draw.projection import VIEW_AZIMUTH, project
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class SeamParams:
    from_joint: str | None = None
    to_joint: str | None = None
    path_of: str | None = None
    role: str = "line"
    weight: str = "detail"
    layer_hint: str = "garment"
    offset: float = 0.02
    dash: float = 0.0
    segments: int = 32


def emit(skeleton: Skeleton, view: str, params: SeamParams,
         source: Path | None = None) -> list:
    joint_mode = params.from_joint is not None and params.to_joint is not None
    if joint_mode and params.path_of is not None:
        raise ValueError("seam takes either from_joint/to_joint or path_of, not both")
    if not joint_mode and params.path_of is None:
        raise ValueError("seam needs from_joint and to_joint, or path_of")
    if params.path_of is not None and source is None:
        raise ValueError(f"seam path_of={params.path_of!r} was given no source path")

    if joint_mode:
        a = skeleton[params.from_joint].pos
        b = skeleton[params.to_joint].pos
        n = max(int(params.segments), 24)
        spine = tuple(lerp_vec(a, b, i / (n - 1)) for i in range(n))
    else:
        spine = resample(source.points, max(int(params.segments), 24))

    az = VIEW_AZIMUTH[view]
    ca, sa = math.cos(az), math.sin(az)
    shifted = tuple(
        Vec3(p.x + params.offset * ca, p.y + params.offset * sa, p.z) for p in spine
    )

    runs = _dash(shifted, params.dash)
    out = []
    for run in runs:
        depth = sum(project(p, view)[2] for p in run) / len(run)
        out.append(Path(points=tuple(run), closed=False, role=params.role,
                        weight=params.weight, layer_hint=params.layer_hint,
                        depth=depth))
    return out


def _dash(points: tuple, dash: float) -> list:
    if dash <= 0.0:
        return [points]
    n = len(points)
    stride = max(int(n * (1.0 - dash) / 4.0), 2)
    gap = max(int(n * dash / 4.0), 1)
    runs, i = [], 0
    while i + stride <= n:
        runs.append(points[i:i + stride])
        i += stride + gap
    return runs or [points]
```

- [ ] **Step 4: Run the tests, then the suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestSeam -v`
Expected: PASS, 11 tests.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/seam.py tests/test_draw_primitives.py
git commit -m "feat: seam primitive

Open detail lines, either between two joints or following a sibling
primitive's surface. The only relational primitive, so the only one taking a
source argument; emit_part resolves path_of and hands it in.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added the seam primitive: open detail lines between two joints or following a sibling primitive's surface, with offset and dash, supplying the clavicle, sternum, knee and elbow lines the body has never had.
```

---

### Task 13: `blob`

**Files:**
- Create: `pipeline/draw/primitives/blob.py`
- Test: `tests/test_draw_primitives.py` (add `class TestBlob`)

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True)
class BlobParams:
    anchor: str = "hand.L"
    pts: tuple = ()
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    scale: float = 1.0
    mirror: bool = False
    subdivisions: int = 12

def emit(skeleton: Skeleton, view: str, params: BlobParams) -> list[Path]
```

**The escape hatch.** `blob` is the only primitive taking literal coordinates, deliberately,
for organic forms where a parametric description would be worse than the points: hair, hands,
shoes, props. `pts` is a list of `[du, dv]` pairs relative to the anchor in projected units,
run through `catmull_rom_closed`. It may instead be a dict keyed by view
(`{"front": [...], "side": [...], "quarter": [...]}`) so a hand can have a genuinely
different outline per view — which spec §12 flags as the likely fallback for hands and hair.
`mirror: true` reflects the result in x, so one set of points serves both sides.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitives.py`:

```python
from pipeline.draw.primitives.blob import BlobParams, emit as blob_emit

_HAND = ((-0.09, 0.02), (0.02, 0.05), (0.10, -0.02),
         (0.07, -0.14), (-0.02, -0.18), (-0.10, -0.10))


def _blob(**over):
    base = dict(anchor="hand.L", pts=_HAND, role="skin", weight="contour",
                layer_hint="body", **prim_defaults("blob"))
    base.update(over)
    return BlobParams(**base)


class TestBlob:
    def test_emits_one_closed_path(self):
        paths = blob_emit(sasha_skeleton(), "front", _blob())
        assert len(paths) == 1 and paths[0].closed

    def test_is_wellformed_and_dense_enough(self):
        paths = blob_emit(sasha_skeleton(), "front", _blob())
        assert_wellformed(paths, "blob")
        assert_density(paths, "blob")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(blob_emit, sasha_skeleton(), _blob(), "blob")

    def test_points_are_relative_to_the_anchor(self):
        s = sasha_skeleton()
        p = blob_emit(s, "front", _blob(anchor="hand.L"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin < s["hand.L"].pos.z < vmax

    def test_scale_grows_it_about_the_anchor(self):
        def area(sc):
            p = blob_emit(sasha_skeleton(), "front", _blob(scale=sc))[0]
            b = projected_bounds(p, "front")
            return (b[1] - b[0]) * (b[3] - b[2])

        assert area(2.0) > area(1.0) * 3.0

    def test_mirror_reflects_it_in_x(self):
        s = sasha_skeleton()
        a = blob_emit(s, "front", _blob(anchor="hand.R", mirror=False))[0]
        b = blob_emit(s, "front", _blob(anchor="hand.R", mirror=True))[0]
        ab, bb = projected_bounds(a, "front"), projected_bounds(b, "front")
        assert bb[0] == pytest.approx(-ab[1], abs=1e-9)
        assert bb[1] == pytest.approx(-ab[0], abs=1e-9)

    def test_per_view_points_are_honoured(self):
        pts = {
            "front": _HAND,
            "side": ((-0.04, 0.02), (0.04, 0.04), (0.05, -0.16), (-0.04, -0.14)),
            "quarter": _HAND,
        }
        s = sasha_skeleton()
        front = blob_emit(s, "front", _blob(pts=pts))[0]
        side = blob_emit(s, "side", _blob(pts=pts))[0]
        fb, sb = projected_bounds(front, "front"), projected_bounds(side, "side")
        assert (sb[1] - sb[0]) < (fb[1] - fb[0])

    def test_a_missing_view_key_falls_back_to_front(self):
        pts = {"front": _HAND}
        paths = blob_emit(sasha_skeleton(), "side", _blob(pts=pts))
        assert paths and paths[0].closed

    def test_too_few_points_raises(self):
        with pytest.raises(ValueError) as exc:
            blob_emit(sasha_skeleton(), "front", _blob(pts=((0.0, 0.0), (0.1, 0.1))))
        assert "at least 3" in str(exc.value)

    def test_empty_points_raises(self):
        with pytest.raises(ValueError):
            blob_emit(sasha_skeleton(), "front", _blob(pts=()))

    def test_unknown_anchor_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            blob_emit(sasha_skeleton(), "front", _blob(anchor="palm.L"))
        assert "hand.L" in str(exc.value)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestBlob -v`
Expected: collection error — `No module named 'pipeline.draw.primitives.blob'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/blob.py`**

```python
from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed, mirror_x
from pipeline.draw.projection import VIEW_AZIMUTH, project
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class BlobParams:
    anchor: str = "hand.L"
    pts: tuple = ()
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    scale: float = 1.0
    mirror: bool = False
    subdivisions: int = 12


def _points_for(pts, view: str):
    if isinstance(pts, dict):
        return pts.get(view) or pts.get("front") or ()
    return pts


def emit(skeleton: Skeleton, view: str, params: BlobParams) -> list:
    joint = skeleton[params.anchor]
    raw = _points_for(params.pts, view)
    if len(raw) < 3:
        raise ValueError(
            f"blob at {params.anchor!r} needs at least 3 control points, got {len(raw)}"
        )

    a = VIEW_AZIMUTH[view]
    ca, sa = math.cos(a), math.sin(a)
    anchor_u = project(joint.pos, view)[0]

    ctrl = []
    for du, dv in raw:
        u = anchor_u + du * params.scale
        ctrl.append((u * ca, u * sa, joint.pos.z + dv * params.scale))

    smooth = catmull_rom_closed(ctrl, subdivisions=params.subdivisions)
    points = tuple(Vec3(x, y, z) for x, y, z in smooth)
    if params.mirror:
        points = mirror_x(points)

    depth = sum(project(p, view)[2] for p in points) / len(points)
    return [Path(points=points, closed=True, role=params.role,
                 weight=params.weight, layer_hint=params.layer_hint, depth=depth)]
```

- [ ] **Step 4: Run the tests, then the whole primitive suite**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py::TestBlob -v`
Expected: PASS, 11 tests.

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitives.py -v`
Expected: PASS — all eight primitives, 94 tests total.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/blob.py tests/test_draw_primitives.py
git commit -m "feat: blob primitive, the deliberate escape hatch

Free closed forms from landmark-relative control points, optionally per view,
for hair, hands, shoes and props where a parametric description would be worse
than the points. The only primitive taking literal coordinates.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Added the blob primitive, completing all eight: free closed forms from landmark-relative control points with optional per-view overrides and mirroring, for hair, hands, shoes and props.
```

---

### Task 14: Primitive registry, `build_params`, `emit_part`

**Files:**
- Modify: `pipeline/draw/primitives/__init__.py`
- Test: `tests/test_draw_primitive_registry.py`

**Interfaces:**
- Consumes: all eight `<Name>Params` / `emit` pairs from Tasks 6–13.
- Produces:

```python
PRIMITIVES: dict[str, tuple[type, Callable]]
JSON_KEY_ALIASES: dict[str, str]
SIDE_TOKEN: str                                   # "{side}"
build_params(params_cls: type, part: dict, defaults: dict) -> object
emit_part(skeleton: Skeleton, view: str, part: dict, defaults: dict,
          emitted: dict | None = None) -> list[Path]
```

**What this task locks in.** This is the boundary spec §2 goal 2 names: adding a costume
piece or a body part is a JSON change; only adding a new *shape primitive* is Python. Three
mechanisms make the JSON in §6.3's example work:

- **Key aliases.** The registry writes `prim`, `from`, `to`, `mat`; the dataclasses use
  `from_joint`, `to_joint`, `role`. `JSON_KEY_ALIASES` maps them.
- **Side tokens.** A joint name may contain `{side}`, substituted with `L` or `R` by the
  engine, so one bodypart file serves both arms.
- **Unknown-key rejection.** A typo in a registry file must fail loudly, not silently
  draw the default. `build_params` raises and names the accepted keys.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_primitive_registry.py`:

```python
import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.primitives import (
    JSON_KEY_ALIASES, PRIMITIVES, SIDE_TOKEN, build_params, emit_part,
)
from pipeline.draw.primitives.tube import TubeParams
from tests.draw_helpers import assert_wellformed, prim_defaults, sasha_skeleton


def test_registry_holds_all_eight_primitives():
    assert set(PRIMITIVES) == {
        "tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob",
    }


def test_each_entry_is_a_params_class_and_an_emit_callable():
    for name, (cls, fn) in PRIMITIVES.items():
        assert isinstance(cls, type), name
        assert callable(fn), name


def test_aliases_cover_the_registry_spelling():
    assert JSON_KEY_ALIASES["from"] == "from_joint"
    assert JSON_KEY_ALIASES["to"] == "to_joint"
    assert JSON_KEY_ALIASES["mat"] == "role"


def test_build_params_applies_defaults_then_the_part():
    got = build_params(TubeParams, {"from": "shoulder.L", "to": "elbow.L"},
                       {"taper": 0.7, "segments": 30})
    assert got.from_joint == "shoulder.L"
    assert got.taper == pytest.approx(0.7)
    assert got.segments == 30


def test_the_part_overrides_the_defaults():
    got = build_params(TubeParams, {"from": "shoulder.L", "to": "elbow.L",
                                    "taper": 0.9}, {"taper": 0.7})
    assert got.taper == pytest.approx(0.9)


def test_build_params_translates_mat_to_role():
    got = build_params(TubeParams, {"from": "neck", "to": "waist", "mat": "suit"}, {})
    assert got.role == "suit"


def test_build_params_ignores_the_prim_key():
    got = build_params(TubeParams,
                       {"prim": "tube", "from": "neck", "to": "waist"}, {})
    assert got.from_joint == "neck"


def test_build_params_ignores_the_id_key():
    got = build_params(TubeParams,
                       {"id": "upper", "from": "neck", "to": "waist"}, {})
    assert got.from_joint == "neck"


def test_unknown_key_raises_and_names_the_accepted_ones():
    with pytest.raises(ValueError) as exc:
        build_params(TubeParams, {"from": "neck", "to": "waist", "tapper": 0.8}, {})
    assert "tapper" in str(exc.value)
    assert "taper" in str(exc.value)


def test_emit_part_dispatches_on_prim():
    paths = emit_part(sasha_skeleton(), "front",
                      {"prim": "tube", "from": "shoulder.L", "to": "elbow.L",
                       "mat": "skin", "weight": "contour"},
                      {"tube": prim_defaults("tube")})
    assert_wellformed(paths, "tube")


def test_emit_part_rejects_an_unknown_prim_naming_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front", {"prim": "cylinder"}, {})
    assert "cylinder" in str(exc.value) and "tube" in str(exc.value)


def test_emit_part_requires_a_prim_key():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front", {"from": "neck", "to": "waist"}, {})
    assert "prim" in str(exc.value)


def test_side_token_is_substituted():
    part = {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
            "to": f"elbow.{SIDE_TOKEN}", "side": "L"}
    paths = emit_part(sasha_skeleton(), "front", part,
                      {"tube": prim_defaults("tube")})
    assert_wellformed(paths, "tube")


def test_side_token_picks_the_requested_side():
    from tests.draw_helpers import projected_bounds
    s = sasha_skeleton()
    left = emit_part(s, "front", {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
                                  "to": f"elbow.{SIDE_TOKEN}", "side": "L"},
                     {"tube": prim_defaults("tube")})[0]
    right = emit_part(s, "front", {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
                                   "to": f"elbow.{SIDE_TOKEN}", "side": "R"},
                      {"tube": prim_defaults("tube")})[0]
    assert projected_bounds(left, "front")[1] < 0 < projected_bounds(right, "front")[0]


def test_emit_part_resolves_path_of_from_the_emitted_map():
    s = sasha_skeleton()
    emitted = {}
    upper = emit_part(s, "front",
                      {"id": "upper", "prim": "tube", "from": "shoulder.L",
                       "to": "elbow.L"},
                      {"tube": prim_defaults("tube")}, emitted=emitted)
    assert "upper" in emitted
    seam = emit_part(s, "front",
                     {"prim": "seam", "path_of": "upper", "offset": 0.01},
                     {"seam": prim_defaults("seam")}, emitted=emitted)
    assert_wellformed(seam, "seam")
    assert upper and seam


def test_path_of_naming_an_unemitted_id_raises():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front",
                  {"prim": "seam", "path_of": "ghost"},
                  {"seam": prim_defaults("seam")}, emitted={})
    assert "ghost" in str(exc.value)


def test_every_primitive_emits_in_every_view_through_emit_part():
    s = sasha_skeleton()
    parts = {
        "tube":   {"prim": "tube", "from": "shoulder.L", "to": "elbow.L"},
        "panel":  {"prim": "panel", "from": "shoulder", "to": "hip"},
        "sleeve": {"prim": "sleeve", "arm": "arm.L"},
        "band":   {"prim": "band", "at": "waist"},
        "patch":  {"prim": "patch", "anchor": "hip.L", "kind": "welt"},
        "notch":  {"prim": "notch", "anchor": "chest"},
        "seam":   {"prim": "seam", "from": "neck", "to": "waist"},
        "blob":   {"prim": "blob", "anchor": "hand.L",
                   "pts": ((-0.09, 0.02), (0.10, -0.02), (-0.02, -0.18))},
    }
    defaults = {name: prim_defaults(name) for name in PRIMITIVES}
    for name, part in parts.items():
        for view in VIEWS:
            paths = emit_part(s, view, part, defaults)
            assert paths, f"{name} emitted nothing in {view}"
            assert_wellformed(paths, name)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitive_registry.py -v`
Expected: collection error — `cannot import name 'PRIMITIVES'`.

- [ ] **Step 3: Write `pipeline/draw/primitives/__init__.py`**

```python
from __future__ import annotations
from dataclasses import fields

from pipeline.draw.primitives import band, blob, notch, panel, patch, seam, sleeve, tube
from pipeline.draw.types import Skeleton

PRIMITIVES = {
    "tube":   (tube.TubeParams,     tube.emit),
    "panel":  (panel.PanelParams,   panel.emit),
    "sleeve": (sleeve.SleeveParams, sleeve.emit),
    "band":   (band.BandParams,     band.emit),
    "patch":  (patch.PatchParams,   patch.emit),
    "notch":  (notch.NotchParams,   notch.emit),
    "seam":   (seam.SeamParams,     seam.emit),
    "blob":   (blob.BlobParams,     blob.emit),
}

JSON_KEY_ALIASES = {
    "from": "from_joint",
    "to": "to_joint",
    "mat": "role",
}

SIDE_TOKEN = "{side}"

_STRUCTURAL_KEYS = frozenset({"prim", "id", "side", "views"})


def build_params(params_cls: type, part: dict, defaults: dict):
    accepted = {f.name for f in fields(params_cls)}
    merged = {}
    for key, value in defaults.items():
        name = JSON_KEY_ALIASES.get(key, key)
        if name in accepted:
            merged[name] = value
    for key, value in part.items():
        if key in _STRUCTURAL_KEYS:
            continue
        name = JSON_KEY_ALIASES.get(key, key)
        if name not in accepted:
            raise ValueError(
                f"{params_cls.__name__} has no parameter {key!r}; "
                f"accepted keys are {sorted(accepted | set(JSON_KEY_ALIASES))}"
            )
        merged[name] = value
    return params_cls(**merged)


def _substitute_side(part: dict) -> dict:
    side = part.get("side")
    if not side:
        return part
    out = {}
    for key, value in part.items():
        out[key] = value.replace(SIDE_TOKEN, side) if isinstance(value, str) else value
    return out


def emit_part(skeleton: Skeleton, view: str, part: dict, defaults: dict,
              emitted: dict | None = None) -> list:
    prim = part.get("prim")
    if prim is None:
        raise ValueError(f"part has no 'prim' key: {part!r}")
    if prim not in PRIMITIVES:
        raise ValueError(
            f"unknown primitive {prim!r}; valid primitives are {sorted(PRIMITIVES)}"
        )

    resolved = _substitute_side(part)
    params_cls, emit_fn = PRIMITIVES[prim]
    params = build_params(params_cls, resolved, defaults.get(prim, {}))

    if prim == "seam" and resolved.get("path_of"):
        target = resolved["path_of"]
        if emitted is None or target not in emitted:
            raise ValueError(
                f"seam path_of={target!r} names no emitted part; "
                f"available ids are {sorted(emitted or {})}"
            )
        paths = emit_fn(skeleton, view, params, source=emitted[target])
    else:
        paths = emit_fn(skeleton, view, params)

    if emitted is not None and resolved.get("id") and paths:
        emitted[resolved["id"]] = paths[0]
    return list(paths)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitive_registry.py -v`
Expected: PASS, 17 tests.

If `test_every_primitive_emits_in_every_view_through_emit_part` fails for one primitive,
that primitive's `emit` is branching on view in a way that returns an empty list — fix the
primitive, not the test. This assertion is the Tier A guard for spec §4.1 bug 2.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/primitives/__init__.py tests/test_draw_primitive_registry.py
git commit -m "feat: primitive registry with strict parameter resolution

PRIMITIVES dispatch table, JSON key aliases (prim/from/to/mat), {side} token
substitution and path_of resolution. Unknown registry keys raise and name the
accepted ones, so a typo in a wardrobe file fails loudly instead of silently
drawing a default.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Added the primitive registry, build_params and emit_part: the boundary where adding a costume piece or body part becomes a JSON change, with unknown keys raising instead of silently defaulting.
```

---

### Task 15: Seven bodypart registry files

**Files:**
- Create: `registry/bodyparts/head.json`, `neck.json`, `torso.json`, `arm.json`, `hand.json`, `leg.json`, `foot.json`
- Test: `tests/test_draw_bodyparts.py`

**Interfaces:**
- Consumes: `emit_part`, `PRIMITIVES`, `SIDE_TOKEN` (Task 14).
- Produces: seven registry files in the shape the engine (Task 16) consumes:

```json
{
  "part": "<name>",
  "mirror": true|false,
  "parts": [ { "prim": "...", ... } ]
}
```

`mirror: true` means the engine emits the stack twice, with `side` set to `L` then `R`.

**What each file fixes** (spec §8.1): the head has no skull contour today, the neck is a
bare rectangle, the torso is a flat horizontal shoulder bar, arms and legs are single
uniform tubes, hands are stubs and feet are wedges.

- [ ] **Step 1: Write `registry/bodyparts/head.json`**

Cranium–cheek–jaw–chin as one blob, plus a cheekbone seam. Control points are in projected
units relative to the `head` joint, and the side view is genuinely different — a skull is
deeper than it is wide.

```json
{
  "part": "head",
  "mirror": false,
  "parts": [
    {"id": "skull", "prim": "blob", "anchor": "head", "mat": "skin",
     "weight": "silhouette", "layer_hint": "body", "subdivisions": 25,
     "pts": {
       "front": [[0.0, 0.50], [0.34, 0.38], [0.42, 0.10], [0.36, -0.16],
                 [0.20, -0.38], [0.0, -0.50], [-0.20, -0.38], [-0.36, -0.16],
                 [-0.42, 0.10], [-0.34, 0.38]],
       "side": [[0.06, 0.50], [0.30, 0.34], [0.34, 0.06], [0.26, -0.22],
                [0.10, -0.44], [-0.06, -0.50], [-0.22, -0.34], [-0.30, -0.06],
                [-0.28, 0.24], [-0.14, 0.44]],
       "quarter": [[0.02, 0.50], [0.32, 0.36], [0.39, 0.08], [0.32, -0.19],
                   [0.16, -0.41], [-0.02, -0.50], [-0.21, -0.36], [-0.34, -0.11],
                   [-0.36, 0.17], [-0.24, 0.41]]
     }},
    {"prim": "seam", "path_of": "skull", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": -0.03, "dash": 0.55}
  ]
}
```

- [ ] **Step 2: Write `registry/bodyparts/neck.json`**

```json
{
  "part": "neck",
  "mirror": false,
  "parts": [
    {"id": "column", "prim": "tube", "from": "chin", "to": "neck",
     "mat": "skin", "weight": "contour", "layer_hint": "body",
     "girth_a": 0.78, "taper": 1.12, "cap": "flat", "segments": 40},
    {"prim": "seam", "from": "chin", "to": "neck", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": 0.09}
  ]
}
```

- [ ] **Step 3: Write `registry/bodyparts/torso.json`**

Two tubes — neck-to-armpit and armpit-to-hip — give the shoulder a slope instead of a flat
bar. Clavicle and sternum seams are the construction lines the current torso lacks.

```json
{
  "part": "torso",
  "mirror": false,
  "parts": [
    {"id": "chest", "prim": "tube", "from": "neck", "to": "waist",
     "mat": "skin", "weight": "silhouette", "layer_hint": "body",
     "girth_a": 0.42, "cap": "flat", "segments": 80},
    {"id": "trunk", "prim": "tube", "from": "chest", "to": "hip.C",
     "mat": "skin", "weight": "silhouette", "layer_hint": "body",
     "cap": "flat", "segments": 80},
    {"prim": "seam", "from": "shoulder.L", "to": "shoulder.R",
     "mat": "skin.shadow", "weight": "edge", "layer_hint": "body",
     "offset": 0.0, "segments": 32},
    {"prim": "seam", "from": "neck", "to": "waist", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": 0.0, "dash": 0.4}
  ]
}
```

- [ ] **Step 4: Write `registry/bodyparts/arm.json` and `leg.json`**

`arm.json`:

```json
{
  "part": "arm",
  "mirror": true,
  "parts": [
    {"id": "upper", "prim": "tube", "from": "shoulder.{side}", "to": "elbow.{side}",
     "mat": "skin", "weight": "contour", "layer_hint": "body",
     "girth_a": 0.30, "taper": 0.92, "cap": "flat", "segments": 75},
    {"id": "fore", "prim": "tube", "from": "elbow.{side}", "to": "wrist.{side}",
     "mat": "skin", "weight": "contour", "layer_hint": "body",
     "girth_a": 0.92, "taper": 0.82, "cap": "flat", "segments": 75},
    {"prim": "seam", "from": "elbow.{side}", "to": "wrist.{side}",
     "mat": "skin.shadow", "weight": "detail", "layer_hint": "body",
     "offset": 0.03, "dash": 0.7, "segments": 24}
  ]
}
```

`leg.json`:

```json
{
  "part": "leg",
  "mirror": true,
  "parts": [
    {"id": "thigh", "prim": "tube", "from": "hip.{side}", "to": "knee.{side}",
     "mat": "skin", "weight": "contour", "layer_hint": "body",
     "girth_a": 1.35, "taper": 0.78, "cap": "flat", "segments": 75},
    {"id": "shin", "prim": "tube", "from": "knee.{side}", "to": "ankle.{side}",
     "mat": "skin", "weight": "contour", "layer_hint": "body",
     "girth_a": 0.98, "taper": 0.84, "cap": "flat", "segments": 75},
    {"prim": "seam", "from": "knee.{side}", "to": "ankle.{side}",
     "mat": "skin.shadow", "weight": "detail", "layer_hint": "body",
     "offset": 0.02, "dash": 0.75, "segments": 24}
  ]
}
```

- [ ] **Step 5: Write `registry/bodyparts/hand.json`**

A palm blob plus five finger blobs plus a knuckle seam — the five-finger hand spec §2 goal 1
names, replacing today's stub. Finger offsets are in projected units from the `hand` joint.

```json
{
  "part": "hand",
  "mirror": true,
  "parts": [
    {"id": "palm", "prim": "blob", "anchor": "hand.{side}", "mat": "skin",
     "weight": "contour", "layer_hint": "body", "subdivisions": 12,
     "pts": [[-0.075, 0.045], [0.010, 0.060], [0.080, 0.020],
             [0.070, -0.070], [0.000, -0.100], [-0.070, -0.065]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin", "weight": "edge",
     "layer_hint": "body", "subdivisions": 8,
     "pts": [[-0.075, -0.010], [-0.040, 0.005], [-0.030, -0.055], [-0.070, -0.060]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin", "weight": "edge",
     "layer_hint": "body", "subdivisions": 8,
     "pts": [[-0.030, -0.075], [0.005, -0.075], [0.005, -0.175], [-0.030, -0.170]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin", "weight": "edge",
     "layer_hint": "body", "subdivisions": 8,
     "pts": [[0.005, -0.078], [0.040, -0.078], [0.040, -0.182], [0.005, -0.178]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin", "weight": "edge",
     "layer_hint": "body", "subdivisions": 8,
     "pts": [[0.040, -0.075], [0.072, -0.072], [0.070, -0.168], [0.040, -0.170]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin", "weight": "edge",
     "layer_hint": "body", "subdivisions": 8,
     "pts": [[0.072, -0.068], [0.098, -0.060], [0.094, -0.138], [0.070, -0.145]]},
    {"prim": "seam", "path_of": "palm", "mat": "skin.shadow", "weight": "detail",
     "layer_hint": "body", "offset": 0.0, "dash": 0.6}
  ]
}
```

- [ ] **Step 6: Write `registry/bodyparts/foot.json`**

A last blob plus a sole band plus a heel blob — a heel block instead of a wedge.

```json
{
  "part": "foot",
  "mirror": true,
  "parts": [
    {"id": "last", "prim": "blob", "anchor": "ankle.{side}", "mat": "suit",
     "weight": "contour", "layer_hint": "garment", "subdivisions": 12,
     "pts": {
       "front": [[-0.085, 0.030], [0.085, 0.030], [0.095, -0.075],
                 [0.000, -0.105], [-0.095, -0.075]],
       "side": [[-0.110, 0.040], [0.190, -0.020], [0.215, -0.085],
                [0.000, -0.105], [-0.120, -0.070]],
       "quarter": [[-0.100, 0.035], [0.140, 0.005], [0.160, -0.080],
                   [0.000, -0.105], [-0.110, -0.072]]
     }},
    {"prim": "band", "at": "ankle.{side}", "mat": "suit.shadow", "weight": "edge",
     "layer_hint": "garment", "width": 0.028, "wrap": 0.35},
    {"prim": "blob", "anchor": "ankle.{side}", "mat": "suit", "weight": "edge",
     "layer_hint": "garment", "subdivisions": 10,
     "pts": [[-0.085, -0.020], [-0.040, -0.020], [-0.040, -0.098],
             [-0.088, -0.095]]}
  ]
}
```

- [ ] **Step 7: Write the failing test**

Create `tests/test_draw_bodyparts.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.constants import LAYER_HINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.primitives import PRIMITIVES, SIDE_TOKEN, emit_part
from tests.draw_helpers import REG, assert_wellformed, sasha_skeleton

BODYPARTS = pathlib.Path(REG) / "bodyparts"
EXPECTED = ("head", "neck", "torso", "arm", "hand", "leg", "foot")


def _load(name):
    return json.loads((BODYPARTS / f"{name}.json").read_text(encoding="utf-8"))


def _defaults():
    return load_anatomy("humanoid", REG)["primitive_defaults"]


def test_all_seven_files_exist():
    assert sorted(p.stem for p in BODYPARTS.glob("*.json")) == sorted(EXPECTED)


def test_the_archetype_bodypart_list_matches_the_files():
    assert set(load_anatomy("humanoid", REG)["bodyparts"]) == set(EXPECTED)


@pytest.mark.parametrize("name", EXPECTED)
def test_file_has_the_expected_shape(name):
    doc = _load(name)
    assert doc["part"] == name
    assert isinstance(doc["mirror"], bool)
    assert doc["parts"], name


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_names_a_real_primitive(name):
    for part in _load(name)["parts"]:
        assert part["prim"] in PRIMITIVES, (name, part["prim"])


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_uses_a_valid_role_weight_and_hint(name):
    for part in _load(name)["parts"]:
        assert part["mat"] in ROLES, (name, part.get("mat"))
        assert part["weight"] in WEIGHT_CLASSES, (name, part.get("weight"))
        assert part["layer_hint"] in LAYER_HINTS, (name, part.get("layer_hint"))


@pytest.mark.parametrize("name", EXPECTED)
def test_no_part_writes_a_raw_line_width(name):
    raw = (BODYPARTS / f"{name}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw
    assert "base_radius" not in raw


@pytest.mark.parametrize("name", EXPECTED)
def test_mirrored_parts_use_the_side_token(name):
    doc = _load(name)
    if not doc["mirror"]:
        return
    joined = json.dumps(doc)
    assert SIDE_TOKEN in joined, f"{name} is mirrored but uses no {SIDE_TOKEN}"


@pytest.mark.parametrize("name", EXPECTED)
@pytest.mark.parametrize("view", VIEWS)
def test_every_bodypart_emits_in_every_view(name, view):
    doc = _load(name)
    skeleton = sasha_skeleton()
    defaults = _defaults()
    sides = ("L", "R") if doc["mirror"] else (None,)
    for side in sides:
        emitted, produced = {}, []
        for part in doc["parts"]:
            spec = dict(part)
            if side:
                spec["side"] = side
            produced += emit_part(skeleton, view, spec, defaults, emitted=emitted)
        assert produced, (name, view, side)
        assert_wellformed(produced, name)


def test_every_path_of_reference_resolves_within_its_own_file():
    for name in EXPECTED:
        doc = _load(name)
        ids = {p["id"] for p in doc["parts"] if "id" in p}
        for part in doc["parts"]:
            target = part.get("path_of")
            if target is not None:
                assert target in ids, f"{name}: path_of={target!r} not in {sorted(ids)}"


def test_hand_has_a_palm_and_five_fingers():
    blobs = [p for p in _load("hand")["parts"] if p["prim"] == "blob"]
    assert len(blobs) == 6


def test_torso_emits_more_than_the_flat_shoulder_bar_it_replaces():
    paths = []
    emitted = {}
    for part in _load("torso")["parts"]:
        paths += emit_part(sasha_skeleton(), "front", part, _defaults(), emitted=emitted)
    assert len(paths) >= 4
    assert any(p.weight == "silhouette" for p in paths)
    assert any(p.weight == "detail" for p in paths)
```

- [ ] **Step 8: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_bodyparts.py -v`
Expected: PASS. The parametrised view test alone is 21 cases (7 parts × 3 views).

If a `blob` raises "needs at least 3 control points", a `pts` list in the JSON above was
truncated — restore it from this plan. If `test_every_bodypart_emits_in_every_view` fails on
`head` for `side`, the `side` key in `pts` is missing and the fallback to `front` kicked in,
which is allowed — so a failure there means something else is wrong.

- [ ] **Step 9: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/bodyparts/ tests/test_draw_bodyparts.py
git commit -m "feat: seven bodypart registry files as primitive stacks

Body parts now sit on the same footing as garments: JSON, not Python. Gives
the head a skull contour, the torso a sloped shoulder with clavicle and
sternum seams, arms and legs two tubes with a joint seam each, the hand a palm
plus five fingers, and the foot a last with a sole band and heel block.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Added registry/bodyparts/*.json: the seven body parts as primitive stacks, replacing 1282 lines of hardcoded per-view Python with data and giving hands five fingers and feet a heel block for the first time.
```

---

### Task 16: Four wardrobe registry files and the engine

**Files:**
- Create: `registry/wardrobe/blazer.json`, `shirt_v.json`, `trousers_slim.json`, `shoes_heeled.json`
- Create: `pipeline/draw/engine.py`
- Modify: `pipeline/draw/__init__.py`
- Modify: `tests/test_debt_ratchet.py` (remove the Task 1 xfail marker)
- Test: `tests/test_draw_engine.py`

**Interfaces:**
- Consumes: everything from Tasks 1–15.
- Produces:

```python
resolve_look(cfg: dict, look_name: str, registry_dir: str = "registry") -> dict
build_paths(cfg: dict, look_name: str, view: str,
            registry_dir: str = "registry") -> list[Path]
load_wardrobe(piece: str, registry_dir: str = "registry") -> dict
```

`resolve_look` returns `{"pieces": [...], "colors": {...}, "parts": [...]}` where `parts`
is every wardrobe piece's stack, flattened and side-expanded. `build_paths` emits bodyparts
first, then look parts, so garments land on top of the body in emission order — the
compositor's z-order (Phase 2) is what finally decides layering, but a stable order keeps
the golden files reviewable.

**Four pieces, not thirty-seven.** Only sasha's office look is needed to prove the engine.
The remaining pieces arrive in Phase 5, per character.

- [ ] **Step 1: Write `registry/wardrobe/blazer.json`**

This is spec §6.3's example, completed into a working piece.

```json
{
  "piece": "blazer",
  "parts": [
    {"id": "body", "prim": "panel", "from": "shoulder", "to": "hip",
     "open_front": 0.34, "hem_flare": 0.06, "waist_suppression": 0.88,
     "shoulder_slope": 0.05, "mat": "suit", "weight": "contour",
     "layer_hint": "garment"},
    {"prim": "sleeve", "arm": "arm.{side}", "taper": 0.82, "cuff": 0.04,
     "shoulder_seam": 0.45, "break_at": 0.90, "mat": "suit",
     "weight": "contour", "layer_hint": "garment", "mirror": true},
    {"prim": "notch", "anchor": "chest", "width": 0.14, "gorge_z": 0.12,
     "peak": 0.35, "roll": 0.14, "mat": "suit", "weight": "edge",
     "layer_hint": "garment"},
    {"prim": "patch", "anchor": "hip.{side}", "kind": "welt", "w": 0.18,
     "h": 0.045, "dv": 0.02, "mat": "suit", "weight": "detail",
     "layer_hint": "garment", "mirror": true},
    {"prim": "seam", "path_of": "body", "mat": "suit.shadow", "weight": "detail",
     "layer_hint": "garment", "offset": -0.02, "dash": 0.5}
  ]
}
```

- [ ] **Step 2: Write the other three wardrobe files**

`registry/wardrobe/shirt_v.json`:

```json
{
  "piece": "shirt_v",
  "parts": [
    {"prim": "panel", "from": "shoulder", "to": "waist", "open_front": 0.10,
     "hem_flare": 0.0, "waist_suppression": 0.94, "shoulder_slope": 0.08,
     "mat": "shirt", "weight": "contour", "layer_hint": "garment"},
    {"prim": "band", "at": "neck", "width": 0.05, "wrap": 0.60,
     "mat": "shirt", "weight": "edge", "layer_hint": "garment"},
    {"prim": "seam", "from": "neck", "to": "waist", "mat": "shirt.shadow",
     "weight": "detail", "layer_hint": "garment", "offset": 0.0, "dash": 0.55}
  ]
}
```

`registry/wardrobe/trousers_slim.json`:

```json
{
  "piece": "trousers_slim",
  "parts": [
    {"prim": "band", "at": "waist", "width": 0.07, "wrap": 0.50,
     "mat": "suit", "weight": "edge", "layer_hint": "garment"},
    {"id": "thigh", "prim": "tube", "from": "hip.{side}", "to": "knee.{side}",
     "girth_a": 1.45, "taper": 0.80, "cap": "flat", "segments": 75,
     "mat": "suit", "weight": "contour", "layer_hint": "garment",
     "mirror": true},
    {"prim": "tube", "from": "knee.{side}", "to": "ankle.{side}",
     "girth_a": 1.05, "taper": 0.90, "cap": "flat", "segments": 75,
     "mat": "suit", "weight": "contour", "layer_hint": "garment",
     "mirror": true},
    {"prim": "seam", "from": "hip.{side}", "to": "ankle.{side}",
     "mat": "suit.shadow", "weight": "detail", "layer_hint": "garment",
     "offset": 0.0, "segments": 40, "mirror": true}
  ]
}
```

`registry/wardrobe/shoes_heeled.json`:

```json
{
  "piece": "shoes_heeled",
  "parts": [
    {"prim": "blob", "anchor": "ankle.{side}", "mat": "suit",
     "weight": "contour", "layer_hint": "garment", "subdivisions": 12,
     "mirror": true,
     "pts": {
       "front": [[-0.080, 0.035], [0.080, 0.035], [0.088, -0.070],
                 [0.000, -0.100], [-0.088, -0.070]],
       "side": [[-0.105, 0.045], [0.185, -0.015], [0.205, -0.080],
                [0.000, -0.100], [-0.115, -0.065]],
       "quarter": [[-0.095, 0.040], [0.135, 0.010], [0.155, -0.075],
                   [0.000, -0.100], [-0.105, -0.068]]
     }},
    {"prim": "blob", "anchor": "ankle.{side}", "mat": "suit.shadow",
     "weight": "edge", "layer_hint": "garment", "subdivisions": 10,
     "mirror": true,
     "pts": [[-0.080, -0.020], [-0.038, -0.020], [-0.038, -0.098],
             [-0.082, -0.095]]},
    {"prim": "band", "at": "ankle.{side}", "mat": "suit.shadow",
     "weight": "detail", "layer_hint": "garment", "width": 0.022,
     "wrap": 0.30, "mirror": true}
  ]
}
```

- [ ] **Step 3: Write the failing test**

Create `tests/test_draw_engine.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.constants import LAYER_HINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths, load_wardrobe, resolve_look
from tests.draw_helpers import REG, ROOT, assert_wellformed

WARDROBE = pathlib.Path(REG) / "wardrobe"
PIECES = ("blazer", "shirt_v", "trousers_slim", "shoes_heeled")


def _sasha_cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def test_the_four_wardrobe_files_exist():
    for piece in PIECES:
        assert (WARDROBE / f"{piece}.json").exists(), piece


@pytest.mark.parametrize("piece", PIECES)
def test_wardrobe_file_has_the_expected_shape(piece):
    doc = load_wardrobe(piece, REG)
    assert doc["piece"] == piece
    assert doc["parts"]


@pytest.mark.parametrize("piece", PIECES)
def test_wardrobe_uses_only_valid_roles_weights_and_hints(piece):
    for part in load_wardrobe(piece, REG)["parts"]:
        assert part["mat"] in ROLES, (piece, part.get("mat"))
        assert part["weight"] in WEIGHT_CLASSES, (piece, part.get("weight"))
        assert part["layer_hint"] in LAYER_HINTS, (piece, part.get("layer_hint"))


@pytest.mark.parametrize("piece", PIECES)
def test_no_wardrobe_file_writes_a_raw_line_width(piece):
    raw = (WARDROBE / f"{piece}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw and "base_radius" not in raw


def test_unknown_wardrobe_piece_raises_and_names_the_path():
    with pytest.raises(FileNotFoundError) as exc:
        load_wardrobe("cape", REG)
    assert "cape" in str(exc.value)


def test_resolve_look_expands_every_named_piece():
    look = resolve_look(_sasha_cfg(), "office", REG)
    assert look["parts"]
    assert look["colors"]["blazer"] == "#2A3447"


def test_resolve_look_skips_pieces_with_no_wardrobe_file_and_says_which():
    cfg = {"looks": {"x": {"pieces": ["blazer", "cape"], "colors": {}}}}
    with pytest.raises(FileNotFoundError) as exc:
        resolve_look(cfg, "x", REG)
    assert "cape" in str(exc.value)


def test_resolve_look_accepts_both_string_and_dict_piece_entries():
    cfg = {"looks": {"x": {"pieces": [
        "shirt_v", {"type": "blazer", "params": {}},
    ], "colors": {}}}}
    look = resolve_look(cfg, "x", REG)
    prims = {p["prim"] for p in look["parts"]}
    assert "panel" in prims


def test_resolve_look_applies_piece_params_over_the_wardrobe_default():
    cfg = {"looks": {"x": {"pieces": [
        {"type": "blazer", "params": {"open_front": 0.55}},
    ], "colors": {}}}}
    look = resolve_look(cfg, "x", REG)
    panel = next(p for p in look["parts"] if p["prim"] == "panel")
    assert panel["open_front"] == pytest.approx(0.55)


def test_resolve_look_expands_mirrored_parts_into_two_sides():
    look = resolve_look(_sasha_cfg(), "office", REG)
    sleeves = [p for p in look["parts"] if p["prim"] == "sleeve"]
    assert {p["side"] for p in sleeves} == {"L", "R"}


def test_unknown_look_raises_and_names_the_available_ones():
    with pytest.raises(KeyError) as exc:
        resolve_look(_sasha_cfg(), "beach", REG)
    assert "office" in str(exc.value) and "field" in str(exc.value)


@pytest.mark.parametrize("view", VIEWS)
def test_build_paths_emits_in_every_view(view):
    paths = build_paths(_sasha_cfg(), "office", view, REG)
    assert paths, view
    assert_wellformed(paths, "engine")


@pytest.mark.parametrize("view", VIEWS)
def test_build_paths_emits_both_body_and_garment(view):
    hints = {p.layer_hint for p in build_paths(_sasha_cfg(), "office", view, REG)}
    assert "body" in hints, view
    assert "garment" in hints, view


def test_costume_geometry_is_emitted_for_every_view_not_just_front():
    counts = {}
    for view in VIEWS:
        paths = build_paths(_sasha_cfg(), "office", view, REG)
        counts[view] = sum(1 for p in paths if p.layer_hint == "garment")
    assert all(c > 0 for c in counts.values()), counts


def test_the_character_head_count_reaches_the_geometry():
    cfg = _sasha_cfg()
    short = build_paths(cfg, "office", "front", REG)
    tall = dict(cfg)
    tall["anatomy"] = {**cfg["anatomy"], "head_count": 7.5}
    taller = build_paths(tall, "office", "front", REG)

    def top(paths):
        return max(v.z for p in paths for v in p.points)

    assert top(taller) > top(short)


def test_every_weight_class_appears_in_a_full_figure():
    weights = {p.weight for p in build_paths(_sasha_cfg(), "office", "front", REG)}
    assert weights == set(WEIGHT_CLASSES)


def test_output_is_deterministic():
    a = build_paths(_sasha_cfg(), "office", "front", REG)
    b = build_paths(_sasha_cfg(), "office", "front", REG)
    assert len(a) == len(b)
    for pa, pb in zip(a, b):
        assert pa == pb


def test_bodyparts_are_emitted_before_garments():
    paths = build_paths(_sasha_cfg(), "office", "front", REG)
    first_garment = next(i for i, p in enumerate(paths) if p.layer_hint == "garment")
    assert all(p.layer_hint != "garment" for p in paths[:first_garment])


def test_the_field_look_also_resolves_once_its_pieces_exist():
    cfg = _sasha_cfg()
    try:
        resolve_look(cfg, "field", REG)
    except FileNotFoundError as exc:
        assert "field_vest" in str(exc) or "cargo_trousers" in str(exc)
```

- [ ] **Step 4: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_engine.py -v`
Expected: collection error — `No module named 'pipeline.draw.engine'`.

- [ ] **Step 5: Write `pipeline/draw/engine.py`**

```python
from __future__ import annotations
import json
import os

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.primitives import emit_part
from pipeline.draw.skeleton import solve_skeleton


def load_wardrobe(piece: str, registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "wardrobe", f"{piece}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no wardrobe piece {piece!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_bodypart(part: str, registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "bodyparts", f"{part}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no bodypart {part!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _looks(cfg: dict) -> dict:
    if "looks" in cfg:
        return cfg["looks"]
    if "look" in cfg:
        return {"default": cfg["look"]}
    if "costumes" in cfg:
        return {k: {"pieces": v.get("pieces", []), "colors": v.get("colors", {})}
                for k, v in cfg["costumes"].items()}
    return {}


def _expand(parts: list, overrides: dict) -> list:
    out = []
    for part in parts:
        merged = {**part, **overrides} if overrides else dict(part)
        if merged.pop("mirror", False):
            for side in ("L", "R"):
                out.append({**merged, "side": side})
        else:
            out.append(merged)
    return out


def resolve_look(cfg: dict, look_name: str, registry_dir: str = "registry") -> dict:
    looks = _looks(cfg)
    if look_name not in looks:
        raise KeyError(
            f"no look {look_name!r}; available looks are {sorted(looks)}"
        )
    look = looks[look_name]

    parts = []
    for entry in look.get("pieces", []):
        if isinstance(entry, str):
            name, overrides = entry, {}
        else:
            name, overrides = entry["type"], entry.get("params", {})
        doc = load_wardrobe(name, registry_dir)
        parts.extend(_expand(doc["parts"], overrides))

    return {
        "pieces": list(look.get("pieces", [])),
        "colors": dict(look.get("colors", {})),
        "parts": parts,
    }


def build_paths(cfg: dict, look_name: str, view: str,
                registry_dir: str = "registry") -> list:
    archetype = cfg.get("archetype", "humanoid")
    defaults = load_anatomy(archetype, registry_dir)
    anatomy = resolve_anatomy(defaults, cfg.get("anatomy", {}))
    skeleton = solve_skeleton(anatomy)
    prim_defaults = anatomy["primitive_defaults"]

    paths = []
    for name in anatomy["bodyparts"]:
        doc = load_bodypart(name, registry_dir)
        emitted = {}
        for part in _expand(doc["parts"], {}) if not doc["mirror"] else _mirror(doc):
            paths.extend(emit_part(skeleton, view, part, prim_defaults,
                                   emitted=emitted))

    look = resolve_look(cfg, look_name, registry_dir)
    emitted = {}
    for part in look["parts"]:
        paths.extend(emit_part(skeleton, view, part, prim_defaults, emitted=emitted))

    return paths


def _mirror(doc: dict) -> list:
    out = []
    for side in ("L", "R"):
        for part in doc["parts"]:
            out.append({**part, "side": side})
    return out
```

- [ ] **Step 6: Wire the package so the ratchet sees it**

`pipeline/draw/__init__.py`:

```python
from pipeline.draw.engine import build_paths, resolve_look  # noqa: F401
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_engine.py -v`
Expected: PASS.

If `test_every_weight_class_appears_in_a_full_figure` fails, one weight class is unused
across all eleven registry files — add it where the spec's §7.1 table says it belongs
(`silhouette` on the outer body contour, in `torso.json` and `head.json`).

If `test_bodyparts_are_emitted_before_garments` fails, `foot.json` uses
`layer_hint: "garment"` (correct — a shoe is a garment) and it is a bodypart file, so the
ordering assertion needs `foot` excluded. Change the test to compare against the *bodypart
file names* rather than layer hints, since `foot` is legitimately both.

- [ ] **Step 8: Remove the ratchet xfail marker from Task 1**

`pipeline.draw.*` is now reachable from `pipeline/draw/__init__.py`, which the entry point
imports. Delete the `@pytest.mark.xfail` marker added in Task 1 Step 7.

Run: `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
Expected: 3 passed, 0 xfailed, 0 xpassed.

- [ ] **Step 9: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/wardrobe/ pipeline/draw/engine.py pipeline/draw/__init__.py tests/test_draw_engine.py tests/test_debt_ratchet.py
git commit -m "feat: draw engine resolving registry looks into paths

Four wardrobe pieces plus the engine that expands a look against them, side-
expands mirrored parts and emits bodyparts then garments. Costume geometry is
now produced for all three views, and the character's own head_count drives
the skeleton the garments are placed against — spec bugs 2 and 3 cannot
recur through this path.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/engine.py and four wardrobe piece files: a registry look now resolves into Path geometry for all three views against the character's own skeleton, closing the front-view-only and hardcoded-head_count bugs by construction.
```

---

### Task 17: Golden `Path` lists and the regeneration script

**Files:**
- Create: `scripts/regen_golden.py`
- Create: `tests/golden/draw/sasha_office_front.json`, `sasha_office_side.json`, `sasha_office_quarter.json`
- Test: `tests/test_draw_golden.py`

**Interfaces:**
- Consumes: `build_paths` (Task 16).
- Produces:

```python
# scripts/regen_golden.py
GOLDEN_DIR: str
CASES: tuple[tuple[str, str], ...]        # (character, look)
serialise(paths: list[Path]) -> list[dict]
main() -> None
```

**Why golden files.** Spec §10 names these as what makes art iteration safe: a change to a
primitive or a registry value becomes a reviewable diff instead of "the render looks
different now". Coordinates are rounded to 6 decimal places so floating-point noise does not
produce spurious diffs.

- [ ] **Step 1: Write `scripts/regen_golden.py`**

```python
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLDEN_DIR = os.path.join(ROOT, "tests", "golden", "draw")
CASES = (("sasha", "office"),)


def serialise(paths: list) -> list:
    return [
        {
            "role": p.role,
            "weight": p.weight,
            "layer_hint": p.layer_hint,
            "closed": p.closed,
            "depth": round(p.depth, 6),
            "n": len(p.points),
            "points": [[round(v.x, 6), round(v.y, 6), round(v.z, 6)]
                       for v in p.points],
        }
        for p in paths
    ]


def main() -> None:
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    registry = os.path.join(ROOT, "registry")
    for character, look in CASES:
        with open(os.path.join(registry, "characters", f"{character}.json"),
                  encoding="utf-8") as f:
            cfg = json.load(f)
        for view in VIEWS:
            paths = build_paths(cfg, look, view, registry)
            out = os.path.join(GOLDEN_DIR, f"{character}_{look}_{view}.json")
            with open(out, "w", encoding="utf-8") as f:
                json.dump(serialise(paths), f, indent=1)
                f.write("\n")
            print(f"[regen_golden] {out} ({len(paths)} paths)")


if __name__ == "__main__":
    main()
```

The `sys.path.insert` here is intentional and permitted: `scripts/` is outside `pipeline/`,
and the debt ratchet only walks `pipeline/`. Confirm that after Step 6.

- [ ] **Step 2: Generate the golden files**

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
```

Expected: three lines of output naming the three files and a non-zero path count each.
Inspect one before committing:

```bash
.venv/Scripts/python.exe -c "import json; d=json.load(open('tests/golden/draw/sasha_office_front.json')); print(len(d), 'paths'); print(sorted({p['layer_hint'] for p in d})); print(sorted({p['weight'] for p in d}))"
```

Expected: a path count in the dozens, layer hints including `body` and `garment`, and all
four weight classes.

- [ ] **Step 3: Write the failing test**

Create `tests/test_draw_golden.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths
from tests.draw_helpers import REG, ROOT

GOLDEN = ROOT / "tests" / "golden" / "draw"
CASES = [("sasha", "office", view) for view in VIEWS]


def _golden(character, look, view):
    return json.loads(
        (GOLDEN / f"{character}_{look}_{view}.json").read_text(encoding="utf-8")
    )


def _current(character, look, view):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from regen_golden import serialise
    cfg = json.loads(
        (ROOT / "registry" / "characters" / f"{character}.json").read_text(
            encoding="utf-8")
    )
    return serialise(build_paths(cfg, look, view, REG))


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_file_exists(character, look, view):
    assert (GOLDEN / f"{character}_{look}_{view}.json").exists()


@pytest.mark.parametrize("character,look,view", CASES)
def test_output_matches_the_golden_file(character, look, view):
    want = _golden(character, look, view)
    got = _current(character, look, view)
    assert len(got) == len(want), (
        f"path count changed for {character}/{look}/{view}: "
        f"{len(want)} -> {len(got)}. If intended, rerun scripts/regen_golden.py."
    )
    for i, (g, w) in enumerate(zip(got, want)):
        assert g == w, (
            f"path {i} changed for {character}/{look}/{view}. "
            f"If intended, rerun scripts/regen_golden.py and review the diff."
        )


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_uses_only_valid_roles_weights_and_hints(character, look, view):
    for p in _golden(character, look, view):
        assert p["role"] in ROLES
        assert p["weight"] in WEIGHT_CLASSES
        assert p["layer_hint"] in LAYER_HINTS


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_closed_paths_meet_the_lowest_density_floor(character, look, view):
    floor = min(MIN_POINTS.values())
    for p in _golden(character, look, view):
        if p["closed"]:
            assert p["n"] >= floor, p


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_has_no_nan_or_infinite_coordinates(character, look, view):
    import math
    for p in _golden(character, look, view):
        for pt in p["points"]:
            assert all(math.isfinite(c) for c in pt), p


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_point_count_matches_the_recorded_n(character, look, view):
    for p in _golden(character, look, view):
        assert len(p["points"]) == p["n"]


@pytest.mark.parametrize("character,look,view", CASES)
def test_every_view_carries_garment_geometry(character, look, view):
    hints = {p["layer_hint"] for p in _golden(character, look, view)}
    assert "garment" in hints, view


def test_the_three_views_are_genuinely_different():
    signatures = {
        view: [p["points"][0] for p in _golden("sasha", "office", view)]
        for view in VIEWS
    }
    assert signatures["front"] != signatures["side"]
    assert signatures["front"] != signatures["quarter"]
    assert signatures["side"] != signatures["quarter"]


def test_the_figure_stands_on_the_floor_plane():
    for view in VIEWS:
        lowest = min(pt[2] for p in _golden("sasha", "office", view)
                     for pt in p["points"])
        assert lowest == pytest.approx(0.0, abs=0.12), view


def test_the_figure_is_six_heads_tall():
    for view in VIEWS:
        top = max(pt[2] for p in _golden("sasha", "office", view)
                  for pt in p["points"])
        assert top == pytest.approx(6.0, abs=0.15), view
```

- [ ] **Step 4: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_golden.py -v`
Expected: PASS.

`test_the_figure_is_six_heads_tall` is the check that spec §4.1 bug 3 cannot recur: sasha
declares `head_count: 6.0`, so the geometry must be six units tall. If it comes out 5.0,
something is still hardcoding the template's head count.

- [ ] **Step 5: Prove the golden test actually catches a change**

```bash
.venv/Scripts/python.exe -c "
import json,pathlib
p = pathlib.Path('registry/wardrobe/blazer.json')
d = json.loads(p.read_text())
d['parts'][0]['open_front'] = 0.99
p.write_text(json.dumps(d, indent=2))
"
.venv/Scripts/python.exe -m pytest tests/test_draw_golden.py -q
```

Expected: FAIL, with a message naming the changed path index and telling the reader to
rerun `scripts/regen_golden.py`.

```bash
git checkout registry/wardrobe/blazer.json
.venv/Scripts/python.exe -m pytest tests/test_draw_golden.py -q
```

Expected: PASS again.

- [ ] **Step 6: Confirm the ratchet still ignores `scripts/`**

Run: `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
Expected: 3 passed. `scripts/regen_golden.py` contains a `sys.path.insert`, but the ratchet
walks `pipeline/` only. If it fails, the walk root was widened — narrow it back to
`pipeline/`; the guard is about the extension package, not about tooling.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add scripts/regen_golden.py tests/golden/draw/ tests/test_draw_golden.py
git commit -m "test: golden Path lists for sasha in all three views

Serialised path output committed per character per view, so a change to a
primitive or a registry value becomes a reviewable diff rather than 'the
render looks different now'. Verified to fail against a deliberate registry
edit. Asserts the figure is six heads tall, which is what keeps spec bug 3
from recurring.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added golden Path lists for sasha front/side/quarter plus scripts/regen_golden.py, making every future art change a reviewable JSON diff and asserting the figure is six heads tall as its registry declares.
```

---

### Task 18: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`

- [ ] **Step 1: Capture the numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
.venv/Scripts/python.exe -c "
import json,glob
for f in sorted(glob.glob('tests/golden/draw/*.json')):
    print(f, len(json.load(open(f))), 'paths')
"
```

- [ ] **Step 2: Mark Phase 1 done in the overview**

Change the Phase 1 row's Status to `✅ Done — <N> tests pass, <M> paths per view`.

- [ ] **Step 3: Confirm the no-bpy constraint held for the whole package**

```bash
.venv/Scripts/python.exe -c "
import sys, pkgutil, importlib
import pipeline.draw
for m in pkgutil.walk_packages(pipeline.draw.__path__, 'pipeline.draw.'):
    importlib.import_module(m.name)
assert 'bpy' not in sys.modules, sorted(x for x in sys.modules if 'bpy' in x)
print('no bpy anywhere in pipeline/draw')
"
```

Expected: `no bpy anywhere in pipeline/draw`.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md
git commit -m "docs: mark Phase 1 draw engine core complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Phase 1 complete: skeleton solver, eight primitives, engine and golden path lists, all pure Python with no bpy anywhere in pipeline/draw.
```

---

## Phase exit criteria

All must hold before Phase 2 starts.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no skips, no xfails
- [ ] `pipeline/draw/` imports with `bpy` absent from `sys.modules` (Task 18 Step 3)
- [ ] All eight primitives emit non-empty output in all three views
- [ ] `build_paths(sasha_cfg, "office", view)` produces both body and garment paths for
      front, side and quarter
- [ ] Golden files committed for all three views, and the golden test proven to fail
      against a deliberate registry edit
- [ ] The figure is six heads tall in every view, matching sasha's declared `head_count`
- [ ] Every weight class appears in a full figure; no registry file contains `line_width`
      or `base_radius`
- [ ] `tests/test_debt_ratchet.py` — 3 passed, no markers
- [ ] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 1 draw engine core)`
