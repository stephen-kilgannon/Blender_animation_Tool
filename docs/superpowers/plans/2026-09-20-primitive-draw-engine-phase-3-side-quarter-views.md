# Phase 3 — Sasha's Side and Quarter Views Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Get sasha's side and quarter views to the quality bar, and in doing so prove or
disprove the design's riskiest assumption — that a side and a quarter view can be derived
cleanly from a 3D skeleton rather than hand-drawn per view. Then delete the ~60 per-view
functions in `gen_humanoid_template.py` that exist because they could not be.

**Architecture:** Three additions to the existing pipeline. Girth depth values get
calibrated against `characters/sasha/side.jpeg` instead of the seeded ratios. An occlusion
pass in the compositor drops or reorders paths hidden behind the body. A per-primitive,
per-view override hook exists as the declared fallback if foreshortening cannot be derived —
spec §12 names this as the most likely place a fallback is needed.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest, numpy + Pillow.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §5.2, §11 (Phase 3), §12.

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phases 0–2 complete (all exit criteria met).

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **bpy boundary:** `pipeline/draw/adapter.py` remains the only bpy importer under
  `pipeline/draw/`.
- **No raw line widths.** The compositor is still the only place a number is produced.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **Blender commands** use the Phase 0 form, with the `--python-expr` prefix.
- **Golden files** are regenerated after every deliberate geometry change and the diff
  reviewed. `scripts/regen_golden.py` is the only way they change.
- **Front view must not regress.** Every task re-runs
  `tests/test_reference_metrics.py`; sasha's front IoU may not fall below the Phase 2
  figure recorded in `docs/qa/tier-b-baseline.md`.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 3 side and quarter)` after every commit.

## Why this phase is deliberately early

Spec §11: "View-aware primitives are the riskiest assumption in this design; if a quarter
view cannot be derived cleanly from a 3D skeleton, that must surface with one character
migrated, not eight." Task 6 is the explicit go/no-go decision point, with a written
fallback if the answer is no.

---

## File Structure

**Created**

| Path | Responsibility |
|---|---|
| `pipeline/draw/occlusion.py` | Drops or reorders paths hidden behind nearer geometry in a given view |
| `tests/test_draw_occlusion.py` | Occlusion behaviour per view |
| `docs/qa/depth-calibration.md` | Measured depth values and the method used to get them |
| `docs/qa/sasha-side-quarter-iteration.md` | The iteration log for this phase |
| `scripts/measure_depth.py` | Measures depth girths from `characters/<name>/side.jpeg` |

**Modified**

| Path | Change |
|---|---|
| `registry/anatomy/humanoid.json` | `girths` depth values replaced with measured ones |
| `registry/characters/sasha.json` | Per-character girth depth overrides where sasha differs from the archetype |
| `registry/bodyparts/*.json` | Per-view `pts` for `head`, `hand` and `foot` blobs, measured from `side.jpeg` |
| `registry/wardrobe/*.json` | Per-view `pts` for `shoes_heeled`; `views` filters where a part is front-only |
| `pipeline/draw/compositor.py` | `composite` runs the occlusion pass before sorting |
| `pipeline/draw/primitives/__init__.py` | `emit_part` honours a `views` key |
| `registry/schemas/wardrobe.schema.json`, `bodypart.schema.json` | Allow the `views` key |
| `tests/golden/draw/*.json` | Regenerated |
| `docs/qa/tier-b-baseline.md` | Thresholds revisited once, now with three views of evidence |

**Deleted on completion**

| Item | Size | Where |
|---|---|---|
| The per-view `_fill_*_side`, `_outline_*_side`, `_fill_*_quarter`, `_outline_*_quarter` functions | ~60 functions | `pipeline/character/infrastructure/gen_humanoid_template.py` |
| The tests covering only those functions | — | `tests/test_gen_humanoid_template.py` |

`gen_humanoid_template.py` itself survives to Phase 6 — the eight legacy characters still
need its front-view path.

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | Measure real depth values from `side.jpeg` |
| 2 | Occlusion pass |
| 3 | Per-view overrides: the `views` filter and per-view blob points |
| 4 | Side view to the bar |
| 5 | Quarter view to the bar |
| 6 | **Go/no-go on derived views**, and the fallback if no |
| 7 | Delete the ~60 per-view functions |
| 8 | Revisit the Tier B thresholds with three views of evidence |
| 9 | Record the phase result |

---

### Task 1: Measure real depth values from `side.jpeg`

**Files:**
- Create: `scripts/measure_depth.py`
- Create: `docs/qa/depth-calibration.md`
- Modify: `registry/anatomy/humanoid.json` (`girths`)
- Modify: `registry/characters/sasha.json` (girth overrides, if any)
- Test: `tests/test_draw_anatomy.py` (add depth assertions)

**Interfaces:**
- Consumes: `load_mask`, `_bbox` from `pipeline/qa/reference_metrics.py` (Phase 2 Task 10).
- Produces:

```python
# scripts/measure_depth.py
BANDS: dict[str, tuple[float, float]]     # joint -> (top, bottom) as fractions of height
measure(side_jpeg: str) -> dict[str, float]     # joint -> half-depth in head units
main() -> None
```

**Why this is Task 1.** Phase 1 Task 4 seeded every girth's depth at a documented ratio of
width — torso 0.42, head 0.52, limbs 1.0, foot 2.4 — with the note that Phase 3 calibrates
them. Every side and quarter width in the engine comes from
`half_extent = sqrt((w·cos a)² + (d·sin a)²)`, so at `a = pi/2` the side view is **entirely**
determined by `d`. Guessed depths mean a guessed side view.

**The method.** Use the same width-profile approach the front view was measured with (see
the `reference-calibrated-proportions` memory note): key the flat grey out of
`characters/sasha/side.jpeg`, take the row-wise pixel width at each joint's height band, and
convert to head units using the measured head height. Take the **maximum** width in each
band, not the mean — the silhouette half-extent is what the projection formula produces.

- [ ] **Step 1: Confirm the reference exists and is usable**

```bash
.venv/Scripts/python.exe -c "
from PIL import Image
import numpy as np
from pipeline.qa.reference_metrics import load_mask
img = Image.open('characters/sasha/side.jpeg')
print('size', img.size)
mask = load_mask('characters/sasha/side.jpeg')
print('figure pixels', int(mask.sum()), 'of', mask.size)
rows = np.any(mask, axis=1)
print('figure rows', int(rows.sum()))
"
```

Expected: a non-trivial pixel count and a row span covering most of the image. If the mask
is nearly empty, the side reference has a different background than `#737373` — measure the
actual background colour and pass it as `background` rather than changing the keying
tolerance blindly:

```bash
.venv/Scripts/python.exe -c "
from PIL import Image
import numpy as np
a = np.asarray(Image.open('characters/sasha/side.jpeg').convert('RGB'))
corners = np.concatenate([a[:8,:8].reshape(-1,3), a[:8,-8:].reshape(-1,3),
                          a[-8:,:8].reshape(-1,3), a[-8:,-8:].reshape(-1,3)])
print('corner median', np.median(corners, axis=0))
"
```

- [ ] **Step 2: Write `scripts/measure_depth.py`**

```python
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.reference_metrics import BACKGROUND_HEX, load_mask

BANDS = {
    "crown":    (0.000, 0.045),
    "head":     (0.045, 0.125),
    "chin":     (0.140, 0.170),
    "neck":     (0.170, 0.205),
    "shoulder": (0.205, 0.250),
    "armpit":   (0.250, 0.300),
    "chest":    (0.270, 0.330),
    "waist":    (0.380, 0.430),
    "hip":      (0.455, 0.505),
    "elbow":    (0.400, 0.440),
    "wrist":    (0.520, 0.560),
    "hand":     (0.560, 0.620),
    "knee":     (0.650, 0.700),
    "ankle":    (0.900, 0.940),
    "toe":      (0.960, 1.000),
}


def measure(side_jpeg: str, background: str = BACKGROUND_HEX,
            head_frac: float = 0.170) -> dict:
    import numpy as np

    mask = load_mask(side_jpeg, background)
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    r0, r1 = np.where(rows)[0][[0, -1]]
    crop = mask[r0:r1 + 1, :]
    h = crop.shape[0]
    widths = crop.sum(axis=1)
    head_px = h * head_frac

    out = {}
    for joint, (top, bottom) in BANDS.items():
        band = widths[int(h * top):max(int(h * bottom), int(h * top) + 1)]
        if len(band) == 0:
            continue
        out[joint] = round(float(band.max()) / head_px / 2.0, 3)
    return out


def main() -> None:
    character = sys.argv[1] if len(sys.argv) > 1 else "sasha"
    path = os.path.join("characters", character, "side.jpeg")
    if not os.path.exists(path):
        raise SystemExit(f"no side reference for {character!r} at {path}")
    depths = measure(path)
    print(json.dumps(depths, indent=2))


if __name__ == "__main__":
    main()
```

`head_frac` is the head's share of total figure height — for a six-head figure that is
`1/6 = 0.167`, rounded to `0.170` to match the measured 955px/160px front reference. If the
side reference crops differently, adjust `head_frac` from a direct measurement of the head
band rather than assuming.

- [ ] **Step 3: Run it and record the numbers**

```bash
.venv/Scripts/python.exe scripts/measure_depth.py sasha
```

Record the full output. Sanity-check three of them before trusting any:

- `head` depth should exceed `head` width (`0.425`) — a skull is deeper than wide
- `waist` depth should be well under `waist` width (`0.456`) — a torso is a flattened oval
- `toe` depth should be several times `toe` width (`0.110`) — a foot points forward

If any of those three is the wrong way round, the band in `BANDS` is at the wrong height —
fix the band, re-measure, and note the correction in `docs/qa/depth-calibration.md`.

- [ ] **Step 4: Write `docs/qa/depth-calibration.md`**

```markdown
# Girth Depth Calibration

Phase 1 seeded every girth's depth at a ratio of its width, because the front reference
carries no depth information. This document records the measurement that replaced those
seeds.

**Method.** Key the flat background out of `characters/sasha/side.jpeg`, take the maximum
row-wise pixel width in each joint's height band, halve it, and divide by the measured head
height in pixels. Maximum rather than mean, because the projection formula
`half_extent = sqrt((w·cos a)² + (d·sin a)²)` produces the silhouette half-extent.

**Source:** `characters/sasha/side.jpeg`
**Script:** `scripts/measure_depth.py`
**Measured:** 2026-09-20

| Joint | Width (front-measured) | Depth seeded in Phase 1 | Depth measured | Ratio measured/seeded |
|---|---|---|---|---|
| crown | 0.360 | 0.187 | <fill> | <fill> |
| head | 0.425 | 0.221 | <fill> | <fill> |
| chin | 0.289 | 0.150 | <fill> | <fill> |
| neck | 0.225 | 0.225 | <fill> | <fill> |
| shoulder | 0.665 | 0.279 | <fill> | <fill> |
| armpit | 0.560 | 0.235 | <fill> | <fill> |
| chest | 0.520 | 0.218 | <fill> | <fill> |
| waist | 0.456 | 0.192 | <fill> | <fill> |
| hip | 0.303 | 0.145 | <fill> | <fill> |
| elbow | 0.094 | 0.094 | <fill> | <fill> |
| wrist | 0.070 | 0.070 | <fill> | <fill> |
| hand | 0.105 | 0.070 | <fill> | <fill> |
| knee | 0.098 | 0.098 | <fill> | <fill> |
| ankle | 0.087 | 0.087 | <fill> | <fill> |
| toe | 0.110 | 0.264 | <fill> | <fill> |

## Bands corrected during measurement

<fill: any BANDS entry whose height range had to be adjusted, and why. "None" if none.>

## Joints the side reference cannot resolve

<fill: any joint occluded in the side view — an elbow tucked against the torso, for
instance. For these, state the ratio kept from Phase 1 and why the seed is acceptable.>
```

Fill every `<fill>`. A remaining `<fill>` is a plan failure.

- [ ] **Step 5: Write the failing test**

Append to `tests/test_draw_anatomy.py`:

```python
class TestDepthCalibration:
    def _girths(self):
        return load_anatomy("humanoid", str(ROOT / "registry"))["girths"]

    def test_the_head_is_deeper_than_it_is_wide(self):
        w, d = self._girths()["head"]
        assert d > w, "a skull is deeper front-to-back than it is wide"

    def test_the_torso_is_a_flattened_oval_not_a_cylinder(self):
        for joint in ("chest", "waist"):
            w, d = self._girths()[joint]
            assert d < w * 0.75, (joint, w, d)

    def test_the_foot_points_forward(self):
        w, d = self._girths()["toe"]
        assert d > w * 1.8, "a foot is far deeper than it is wide"

    def test_limbs_are_near_circular_in_section(self):
        for joint in ("elbow", "wrist", "knee", "ankle"):
            w, d = self._girths()[joint]
            assert 0.7 <= d / w <= 1.4, (joint, w, d)

    def test_no_depth_is_still_at_its_phase_one_seed_ratio(self):
        seeds = {
            "head": 0.52, "chest": 0.42, "waist": 0.42, "hip": 0.48,
            "shoulder": 0.42, "armpit": 0.42, "crown": 0.52, "chin": 0.52,
        }
        girths = self._girths()
        unchanged = [
            j for j, ratio in seeds.items()
            if abs(girths[j][1] / girths[j][0] - ratio) < 0.001
        ]
        assert not unchanged, (
            f"these depths are still the Phase 1 seed ratio, not measured: {unchanged}"
        )

    def test_the_calibration_document_has_no_unfilled_placeholders(self):
        doc = (ROOT / "docs" / "qa" / "depth-calibration.md").read_text(encoding="utf-8")
        assert "<fill" not in doc, "depth-calibration.md still has placeholders"

    def test_side_half_extent_now_uses_measured_depth(self):
        from pipeline.draw.projection import half_extent
        from pipeline.draw.skeleton import solve_skeleton
        anatomy = resolve_anatomy(load_anatomy("humanoid", str(ROOT / "registry")), {})
        s = solve_skeleton(anatomy)
        assert half_extent(s["waist"].girth, "side") == pytest.approx(
            anatomy["girths"]["waist"][1]
        )
```

- [ ] **Step 6: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py::TestDepthCalibration -v`
Expected: `test_no_depth_is_still_at_its_phase_one_seed_ratio` FAILS, naming every joint
still at its seed. `test_the_calibration_document_has_no_unfilled_placeholders` FAILS until
Step 4's document is filled.

- [ ] **Step 7: Replace the depth values in `registry/anatomy/humanoid.json`**

Update each `girths` entry's second number with the measured value from Step 3. Leave the
first number (width) exactly as it is — it is front-measured and correct.

For any joint Step 4 recorded as unresolvable from the side view, keep the Phase 1 seed and
add it to the seeds exemption in the test with a one-line reason.

- [ ] **Step 8: Add sasha's own overrides if she differs from the archetype**

`registry/anatomy/humanoid.json` now holds sasha-measured values, which makes sasha the
archetype's reference figure. That is correct for now — she is the only migrated character.
Add no overrides to `sasha.json` in this task. Phase 5 adds per-character girth overrides as
each character is measured.

- [ ] **Step 9: Run the tests, regenerate golden, check the front view held**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py -v`
Expected: PASS.

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
git diff --stat tests/golden/draw/
```

Expected: `sasha_office_front.json` **unchanged** — depth does not affect the front view,
because `half_extent(g, "front") == g.w`. If the front golden changed, something reads
depth in the front view and should not. `sasha_office_side.json` and
`sasha_office_quarter.json` change substantially, which is the point.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS, including `tests/test_reference_metrics.py` — the front IoU must be
unchanged.

- [ ] **Step 10: Commit**

```bash
git add scripts/measure_depth.py docs/qa/depth-calibration.md registry/anatomy/humanoid.json tests/golden/draw/ tests/test_draw_anatomy.py
git commit -m "feat: calibrate girth depths from the side reference

Phase 1 seeded every depth at a ratio of its width because the front
reference carries none. Measured them from characters/sasha/side.jpeg with the
same width-profile method the front proportions used. The side view is
entirely determined by depth, so guessed depths meant a guessed side view.
Front-view golden output is byte-identical, which confirms depth reaches only
the side and quarter projections.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 11: Update CHANGELOG and commit**

```
**<short-hash>** - Replaced the Phase 1 seeded girth depths with values measured from characters/sasha/side.jpeg, so the side and quarter projections rest on measurement instead of a ratio guess; front-view output is unchanged.
```

---

### Task 2: Occlusion pass

**Files:**
- Create: `pipeline/draw/occlusion.py`
- Modify: `pipeline/draw/compositor.py` (`composite`)
- Test: `tests/test_draw_occlusion.py`

**Interfaces:**
- Consumes: `Path`, `VIEWS` (Phase 1); `project` (Phase 1 Task 2).
- Produces:

```python
occlude(paths: list[Path], view: str) -> list[Path]
is_hidden(path: Path, occluders: list[Path], view: str) -> bool
```

**What this is for.** Spec §5.2's table says `tube` in side view should emit the "near edge
only". Phase 1 deliberately did not do that — a tube needs two edges to be a closed fillable
shape, and deciding *which limb of a pair* is visible is depth sorting, not geometry. This
task is where that decision lives.

The rule: in a given view, a path is hidden if it is a **paired limb whose depth places it
behind its mirror twin** and the two overlap in projection by more than `OVERLAP_MIN`. In
the front view nothing is hidden — both arms read. In the side view the far arm and far leg
are hidden. In the quarter view the far limbs are partly visible, so they are kept but sorted
behind.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_occlusion.py`:

```python
import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.occlusion import OVERLAP_MIN, is_hidden, occlude
from pipeline.draw.types import Path, Vec3


def _limb(x, y, role="skin", hint="body", depth=None):
    pts = (Vec3(x - 0.1, y, 3.0), Vec3(x + 0.1, y, 3.0),
           Vec3(x + 0.1, y, 1.0), Vec3(x - 0.1, y, 1.0))
    return Path(points=pts, closed=True, role=role, weight="contour",
                layer_hint=hint, depth=y if depth is None else depth)


def test_front_view_hides_nothing():
    paths = [_limb(-0.6, 0.0), _limb(0.6, 0.0)]
    assert len(occlude(paths, "front")) == 2


def test_front_view_preserves_order():
    paths = [_limb(-0.6, 0.0), _limb(0.6, 0.0)]
    assert occlude(paths, "front") == paths


def test_side_view_hides_the_far_limb_of_an_overlapping_pair():
    near = _limb(0.6, -0.2)
    far = _limb(-0.6, 0.2)
    kept = occlude([near, far], "side")
    assert len(kept) == 1
    assert kept[0] is near


def test_side_view_keeps_both_when_they_do_not_overlap():
    a = _limb(0.6, -0.9)
    b = _limb(-0.6, 0.9)
    assert len(occlude([a, b], "side")) == 2


def test_quarter_view_keeps_both_limbs():
    near = _limb(0.6, -0.2)
    far = _limb(-0.6, 0.2)
    assert len(occlude([near, far], "quarter")) == 2


def test_quarter_view_sorts_the_far_limb_first():
    near = _limb(0.6, -0.2)
    far = _limb(-0.6, 0.2)
    kept = occlude([near, far], "quarter")
    assert kept[0].depth > kept[1].depth


def test_a_single_path_is_never_hidden():
    lone = _limb(0.6, 0.0)
    assert occlude([lone], "side") == [lone]


def test_centre_line_paths_are_never_hidden():
    torso = _limb(0.0, 0.0)
    assert occlude([torso], "side") == [torso]
    assert occlude([torso, _limb(0.0, 0.3)], "side") == [torso, _limb(0.0, 0.3)][:2]


def test_garment_paths_occlude_the_same_way_as_body_paths():
    near = _limb(0.6, -0.2, role="suit", hint="garment")
    far = _limb(-0.6, 0.2, role="suit", hint="garment")
    assert len(occlude([near, far], "side")) == 1


def test_fx_paths_are_never_hidden():
    near = _limb(0.6, -0.2, role="glow", hint="fx")
    far = _limb(-0.6, 0.2, role="glow", hint="fx")
    assert len(occlude([near, far], "side")) == 2


def test_face_paths_are_never_hidden():
    a = _limb(0.1, -0.2, role="line", hint="face")
    b = _limb(-0.1, 0.2, role="line", hint="face")
    assert len(occlude([a, b], "side")) == 2


def test_is_hidden_needs_more_than_the_minimum_overlap():
    near = _limb(0.6, -0.2)
    far = _limb(0.6, 0.2)
    assert is_hidden(far, [near], "side") is True
    apart = _limb(0.6, 0.2)
    shifted = Path(points=tuple(Vec3(p.x, p.y + 5.0, p.z) for p in apart.points),
                   closed=True, role="skin", weight="contour",
                   layer_hint="body", depth=0.2)
    assert is_hidden(shifted, [near], "side") is False


def test_overlap_minimum_is_a_fraction_between_zero_and_one():
    assert 0.0 < OVERLAP_MIN < 1.0


def test_occlude_handles_an_empty_list():
    assert occlude([], "side") == []


def test_occlude_is_defined_for_every_view():
    for view in VIEWS:
        assert occlude([_limb(0.6, 0.0)], view)


def test_an_unknown_view_raises():
    with pytest.raises(ValueError):
        occlude([_limb(0.6, 0.0)], "back")
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_occlusion.py -v`
Expected: collection error — `No module named 'pipeline.draw.occlusion'`.

- [ ] **Step 3: Write `pipeline/draw/occlusion.py`**

```python
from __future__ import annotations

from pipeline.draw.projection import VIEW_AZIMUTH, project

OVERLAP_MIN = 0.55
_NEVER_HIDDEN = ("fx", "face", "hair")
_HIDE_IN = ("side",)
_SORT_ONLY_IN = ("quarter",)


def _bounds(path, view: str) -> tuple:
    us = [project(v, view)[0] for v in path.points]
    vs = [project(v, view)[1] for v in path.points]
    return (min(us), max(us), min(vs), max(vs))


def _overlap_fraction(a, b, view: str) -> float:
    au0, au1, av0, av1 = _bounds(a, view)
    bu0, bu1, bv0, bv1 = _bounds(b, view)
    du = min(au1, bu1) - max(au0, bu0)
    dv = min(av1, bv1) - max(av0, bv0)
    if du <= 0.0 or dv <= 0.0:
        return 0.0
    area = max((au1 - au0) * (av1 - av0), 1e-12)
    return (du * dv) / area


def is_hidden(path, occluders: list, view: str) -> bool:
    if path.layer_hint in _NEVER_HIDDEN:
        return False
    for other in occluders:
        if other is path:
            continue
        if other.depth >= path.depth:
            continue
        if _overlap_fraction(path, other, view) >= OVERLAP_MIN:
            return True
    return False


def occlude(paths: list, view: str) -> list:
    if view not in VIEW_AZIMUTH:
        raise ValueError(
            f"unknown view {view!r}; valid views are {sorted(VIEW_AZIMUTH)}"
        )
    if not paths:
        return []
    if view in _HIDE_IN:
        return [p for p in paths if not is_hidden(p, paths, view)]
    if view in _SORT_ONLY_IN:
        return sorted(paths, key=lambda p: -p.depth)
    return list(paths)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_occlusion.py -v`
Expected: PASS, 16 tests.

If `test_centre_line_paths_are_never_hidden` fails, two coincident centre-line paths (the
torso's two tubes, say) are occluding each other. Add a guard: a path whose projected
`u`-centre is within `1e-6` of zero is never hidden.

- [ ] **Step 5: Wire it into `composite`**

In `pipeline/draw/compositor.py`, change `composite`'s loop header from:

```python
    for path in sorted(paths, key=sort_key):
```

to:

```python
    from pipeline.draw.occlusion import occlude

    for path in sorted(occlude(paths, view), key=sort_key):
```

- [ ] **Step 6: Assert the wiring in the compositor tests**

Append to `tests/test_draw_compositor.py`, inside `class TestComposite`:

```python
    def test_composite_runs_the_occlusion_pass(self):
        from pipeline.draw.compositor import composite
        from pipeline.draw.types import Path, Vec3

        def limb(x, y):
            pts = (Vec3(x - 0.1, y, 3.0), Vec3(x + 0.1, y, 3.0),
                   Vec3(x + 0.1, y, 1.0), Vec3(x - 0.1, y, 1.0))
            return Path(points=pts, closed=True, role="skin", weight="contour",
                        layer_hint="body", depth=y)

        paths = [limb(0.6, -0.2), limb(-0.6, 0.2)]
        front = composite(paths, "front", self.STYLE, self._palette(), 6.0)
        side = composite(paths, "side", self.STYLE, self._palette(), 6.0)
        assert len(front) == 2
        assert len(side) == 1

    def test_front_view_output_is_unaffected_by_occlusion(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert len(got) == len(self._paths())
```

- [ ] **Step 7: Regenerate golden, verify the front view held, run everything**

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
git diff --stat tests/golden/draw/
```

Expected: `sasha_office_front.json` **unchanged**; side has fewer paths than before; quarter
has the same count in a different order.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add pipeline/draw/occlusion.py pipeline/draw/compositor.py tests/test_draw_occlusion.py tests/test_draw_compositor.py tests/golden/draw/
git commit -m "feat: occlusion pass for side and quarter views

Spec 5.2 asks for the near edge only in side view; a tube needs two edges to
be fillable, so the real decision is which limb of a pair is visible. That is
depth sorting, and it now lives in one place: the far limb is dropped in side
view, sorted behind in quarter, and nothing is hidden in front. Face, hair
and fx are never occluded.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/occlusion.py: the far limb of a pair is dropped in side view and depth-sorted in quarter, so 'near edge only' becomes a depth decision in one place rather than per-view geometry in every primitive.
```

---

### Task 3: Per-view overrides — the `views` filter and per-view blob points

**Files:**
- Modify: `pipeline/draw/primitives/__init__.py` (`emit_part`)
- Modify: `registry/schemas/wardrobe.schema.json`, `registry/schemas/bodypart.schema.json`
- Modify: `registry/bodyparts/head.json`, `hand.json`, `foot.json`
- Modify: `registry/wardrobe/shoes_heeled.json`
- Test: `tests/test_draw_primitive_registry.py` (add tests)

**Interfaces:**
- Produces: `emit_part` honouring a `views` key on a part:

```json
{"prim": "seam", "views": ["front", "quarter"], ...}
```

A part with no `views` key emits in every view, as now. A part with `views` emits only in
the listed ones.

**This is the declared fallback, used sparingly.** Spec §12: "Depth sorting and
foreshortening from flat GP strokes is most likely to need a fallback — a per-view override
on specific primitives." Two mechanisms:

1. **`views`** — a part that only makes sense in some views. A sternum seam is meaningless
   in side view.
2. **Per-view `pts`** — already supported by `blob` since Phase 1 Task 13. This task fills
   in the measured side and quarter points for the head, hand, foot and shoe.

A `views` key is a **budget**, not a tool of first resort. Task 6's go/no-go counts how many
parts use it; if most parts need per-view overrides, the derived-view design has failed and
the fallback becomes the plan.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_primitive_registry.py`:

```python
class TestViewFilter:
    def _part(self, **over):
        base = {"prim": "seam", "from": "neck", "to": "waist"}
        base.update(over)
        return base

    def _defaults(self):
        return {"seam": prim_defaults("seam")}

    def test_a_part_with_no_views_key_emits_everywhere(self):
        for view in VIEWS:
            assert emit_part(sasha_skeleton(), view, self._part(), self._defaults())

    def test_a_part_listing_only_front_emits_only_in_front(self):
        part = self._part(views=["front"])
        assert emit_part(sasha_skeleton(), "front", part, self._defaults())
        assert emit_part(sasha_skeleton(), "side", part, self._defaults()) == []
        assert emit_part(sasha_skeleton(), "quarter", part, self._defaults()) == []

    def test_a_part_listing_two_views_emits_in_both(self):
        part = self._part(views=["front", "quarter"])
        assert emit_part(sasha_skeleton(), "front", part, self._defaults())
        assert emit_part(sasha_skeleton(), "quarter", part, self._defaults())
        assert emit_part(sasha_skeleton(), "side", part, self._defaults()) == []

    def test_an_empty_views_list_raises_rather_than_silently_emitting_nothing(self):
        with pytest.raises(ValueError) as exc:
            emit_part(sasha_skeleton(), "front", self._part(views=[]),
                      self._defaults())
        assert "views" in str(exc.value)

    def test_an_unknown_view_name_in_views_raises(self):
        with pytest.raises(ValueError) as exc:
            emit_part(sasha_skeleton(), "front", self._part(views=["back"]),
                      self._defaults())
        assert "back" in str(exc.value)

    def test_views_is_not_passed_through_to_the_params_class(self):
        part = self._part(views=["front"])
        paths = emit_part(sasha_skeleton(), "front", part, self._defaults())
        assert paths


class TestPerViewOverrideBudget:
    def test_the_view_filter_is_used_sparingly(self):
        import glob
        import json
        total, filtered = 0, 0
        for pattern in ("registry/wardrobe/*.json", "registry/bodyparts/*.json"):
            for path in sorted(glob.glob(pattern)):
                doc = json.loads(open(path, encoding="utf-8").read())
                for part in doc["parts"]:
                    total += 1
                    if "views" in part:
                        filtered += 1
        assert total > 0
        assert filtered / total <= 0.25, (
            f"{filtered} of {total} parts use a per-view filter; above 25% the "
            f"derived-view design is not carrying its weight — see Phase 3 Task 6"
        )
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitive_registry.py::TestViewFilter -v`
Expected: `test_a_part_listing_only_front_emits_only_in_front` FAILS — `views` is currently
in `_STRUCTURAL_KEYS` and silently ignored.

- [ ] **Step 3: Honour `views` in `emit_part`**

In `pipeline/draw/primitives/__init__.py`, add after the `prim` validation:

```python
    views = part.get("views")
    if views is not None:
        if not views:
            raise ValueError(f"part has an empty 'views' list: {part!r}")
        from pipeline.draw.constants import VIEWS
        unknown = [v for v in views if v not in VIEWS]
        if unknown:
            raise ValueError(
                f"part 'views' names unknown views {unknown}; valid views are {list(VIEWS)}"
            )
        if view not in views:
            return []
```

`views` is already in `_STRUCTURAL_KEYS`, so it is not passed to the params class.

- [ ] **Step 4: Allow `views` in both schemas**

In `registry/schemas/wardrobe.schema.json` and `registry/schemas/bodypart.schema.json`, add
to the `part` definition's `properties`:

```json
        "views": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {"enum": ["front", "side", "quarter"]}
        },
```

- [ ] **Step 5: Add measured per-view points and view filters where needed**

The parts genuinely needing a per-view treatment, with the reason each is unavoidable:

| File | Part | Change | Why |
|---|---|---|---|
| `bodyparts/torso.json` | the clavicle seam | `"views": ["front", "quarter"]` | A clavicle is edge-on in side view and reads as a stray tick |
| `bodyparts/torso.json` | the sternum seam | `"views": ["front", "quarter"]` | Same |
| `bodyparts/head.json` | `skull` blob | side and quarter `pts` already present from Phase 1 — **re-measure** them from `side.jpeg` | Phase 1's side points were estimated |
| `bodyparts/hand.json` | palm and the five finger blobs | add side `pts`: a hand seen edge-on is a narrow wedge, not a spread palm | The escape hatch doing its job (spec §12) |
| `bodyparts/foot.json` | `last` blob | side and quarter `pts` already present — **re-measure** | Same |
| `wardrobe/shoes_heeled.json` | both blobs | side and quarter `pts` already present — **re-measure** | Same |

Re-measure each blob's side outline from `characters/sasha/side.jpeg`: read off the
silhouette at that part's height band in pixels, convert to head units by dividing by the
measured head height, and express as `[du, dv]` offsets from the anchor joint. Record the
measurements in `docs/qa/depth-calibration.md` under a new section:

```markdown
## Per-view blob outlines measured from side.jpeg

| Part | View | Control points (du, dv in head units) |
|---|---|---|
| head.skull | side | <fill> |
| hand.palm | side | <fill> |
| foot.last | side | <fill> |
| shoes_heeled | side | <fill> |
```

For the hand, the side outline is a narrow wedge — roughly four control points rather than
six, with total width around 40% of the front outline. The five finger blobs collapse into
one in side view; give them `"views": ["front", "quarter"]` and add a single side-view
finger mass blob with `"views": ["side"]`.

- [ ] **Step 6: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_primitive_registry.py -v`
Expected: PASS, including `TestPerViewOverrideBudget`.

If `test_the_view_filter_is_used_sparingly` fails, **do not raise the 25% ceiling**. That
test failing is Task 6's no-go signal arriving early; go to Task 6 and take the decision
properly.

- [ ] **Step 7: Regenerate golden, check the front view, run everything**

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
git diff --stat tests/golden/draw/
.venv/Scripts/python.exe -m pytest tests/ -q
```

Expected: the front golden changes only by the number of paths the new side-only finger mass
adds (which should be zero, since it is `views: ["side"]`). PASS overall.

- [ ] **Step 8: Commit**

```bash
git add pipeline/draw/primitives/__init__.py registry/ docs/qa/depth-calibration.md tests/ 
git commit -m "feat: per-view part filter and measured per-view blob outlines

A part may name the views it belongs in, so a clavicle seam stops reading as a
stray tick in side view. Head, hand, foot and shoe blob outlines are now
measured from side.jpeg rather than estimated. A test caps per-view overrides
at 25% of all parts: above that, the derived-view design is not carrying its
weight and Phase 3 Task 6's decision is due.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added a per-view part filter and measured per-view blob outlines for head, hand, foot and shoe, with a test capping per-view overrides at 25% of all parts so the fallback cannot quietly become the design.
```

---

### Task 4: Side view to the bar

**Files:**
- Modify: `registry/anatomy/humanoid.json`, `registry/characters/sasha.json`, `registry/bodyparts/*.json`, `registry/wardrobe/*.json` (parameter tuning only)
- Modify: `tests/golden/draw/sasha_office_side.json` (regenerated)
- Create: `docs/qa/sasha-side-quarter-iteration.md`
- Modify: `tests/test_reference_metrics.py` (add the side threshold test)

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: a side view meeting Tier B against `characters/sasha/side.jpeg` and Tier C's
  perceptual scores.

**Invoke `gp-character-build` first**, per CLAUDE.md — it routes to `gp-visual-score`,
`gp-character-design` and `gp-line-quality`. Use MCP for the inner loop, not a headless
rebuild per tweak; the `blender-mcp-iteration` skill has the reload-without-restart pattern.

- [ ] **Step 1: Read the side reference before rendering**

`view_image characters/sasha/side.jpeg`. Write down the target: how the head profile reads,
where the spine curve sits, how the blazer's shoulder and hem behave in profile, whether one
arm or two are visible, how the shoe's last extends forward. Compare against
`characters/sasha/character_spec.md`.

- [ ] **Step 2: Add the side reference to the metrics table**

`pipeline/qa/reference_metrics.py`'s `REFERENCE_FILES` maps one file per character, which is
the front. Add a second table:

```python
SIDE_REFERENCE_FILES = {
    "sasha": "side.jpeg",
    "trevor": "side.jpeg",
    "neil": "side.jpeg",
    "lynx": "side.jpeg",
    "steve": "side.jpeg",
}


def side_reference_path(character: str, characters_dir: str = "characters") -> str:
    if character not in SIDE_REFERENCE_FILES:
        raise KeyError(
            f"no side reference for {character!r}; "
            f"characters with one are {sorted(SIDE_REFERENCE_FILES)}"
        )
    path = os.path.join(characters_dir, character, SIDE_REFERENCE_FILES[character])
    if not os.path.exists(path):
        raise FileNotFoundError(f"side reference missing: {path}")
    return path
```

Only five characters have a `side.jpeg`; auditor, cryptolocker, enforcer and syndicate do
not. Tier B skips a side check for those — Phase 5 states that explicitly rather than
inventing a reference.

- [ ] **Step 3: Build and render**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

Expected: `renders/sasha/turnaround_office_side.png` and
`silhouette_office_side.png` written fresh.

- [ ] **Step 4: Measure, then score**

```bash
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, proportion_ratios, side_reference_path
ref = side_reference_path('sasha')
png = 'renders/sasha/turnaround_office_side.png'
print('side IoU    ', round(silhouette_iou(png, ref), 4))
print('render prop ', {k: round(v,3) for k,v in proportion_ratios(png).items()})
print('ref prop    ', {k: round(v,3) for k,v in proportion_ratios(ref).items()})
"
```

Then `view_image` both renders and score 0–10 per CLAUDE.md's checklist against
`characters/sasha/side.jpeg`. Pass: silhouette/turnaround ≥ 7.0, technical ≥ 8.0.

- [ ] **Step 5: Iterate on registry values**

| Symptom | Registry change |
|---|---|
| Profile too flat front-to-back | `anatomy.girths.<joint>[1]` — depth — up; re-check against Task 1's measurement first |
| Head profile wrong shape | `bodyparts/head.json` → `pts.side` control points |
| Both arms visible when one should be | `OVERLAP_MIN` in `occlusion.py` is too high — lower it, with a test |
| Near arm missing | `OVERLAP_MIN` too low, or the near/far depth sign is inverted |
| Blazer reads as a flat slab in profile | `wardrobe/blazer.json` panel → the side branch returns one half; check `hem_flare` and `waist_suppression` |
| Shoe does not extend forward | `bodyparts/foot.json` → `pts.side` and `anatomy.girths.toe[1]` |
| Stray ticks where a seam is edge-on | add `"views"` to that seam — and count it against Task 3's 25% budget |

After each change: rebuild, re-render, re-measure, `scripts/regen_golden.py`,
`.venv\Scripts\python.exe -m pytest tests/ -q`, and review the golden diff.

- [ ] **Step 6: Record every iteration**

Create `docs/qa/sasha-side-quarter-iteration.md`:

```markdown
# Sasha Side and Quarter — Phase 3 Iteration Log

## Side

| # | Change | IoU vs side.jpeg | Silhouette | Turnaround | Technical | Per-view overrides used |
|---|---|---|---|---|---|---|
| 0 | baseline after depth calibration | <fill> | <fill> | <fill> | <fill> | <fill> |
| 1 | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |

## Quarter

| # | Change | Silhouette | Turnaround | Technical | Per-view overrides used |
|---|---|---|---|---|---|
| 0 | baseline | <fill> | <fill> | <fill> | <fill> |
```

The "per-view overrides used" column is the evidence Task 6's decision rests on. Fill it
every row.

- [ ] **Step 7: Add the side threshold test**

Append to `tests/test_reference_metrics.py`:

```python
SIDE_IOU_MIN = None      # set from the Task 8 threshold revision


@pytest.mark.skipif(not (ROOT / "renders" / "sasha").exists(),
                    reason="no render present; run render_batch first")
def test_sasha_side_meets_the_silhouette_threshold():
    from pipeline.qa.reference_metrics import side_reference_path
    assert SIDE_IOU_MIN is not None, "side threshold not calibrated"
    png = str(ROOT / "renders" / "sasha" / "turnaround_office_side.png")
    ref = side_reference_path("sasha", str(ROOT / "characters"))
    assert silhouette_iou(png, ref) >= SIDE_IOU_MIN
```

Set `SIDE_IOU_MIN` in Task 8, when the thresholds are revised with three views of evidence.
Until then, mark it
`@pytest.mark.xfail(reason="side threshold is set in Phase 3 Task 8", strict=True)` and
**remove the marker in Task 8 Step 4**.

- [ ] **Step 8: Verify the front view did not regress**

Run: `.venv\Scripts\python.exe -m pytest tests/test_reference_metrics.py -v --runxfail`
Expected: the front IoU is at or above the Phase 2 figure in
`docs/qa/tier-b-baseline.md`. If side tuning cost the front view, the change belongs in a
per-view override, not in a shared value.

- [ ] **Step 9: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/ pipeline/qa/reference_metrics.py tests/ docs/qa/sasha-side-quarter-iteration.md
git commit -m "feat: sasha side view to the quality bar

Side IoU against characters/sasha/side.jpeg within threshold, Tier C
silhouette and turnaround at or above 7.0, technical at or above 8.0. Front
view unchanged. Every change is a registry value. Side references exist for
only five of nine characters, so the metrics table records which.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Sasha's side view now meets the quality bar against side.jpeg with the front view unchanged, driven entirely by registry values.
```

---

### Task 5: Quarter view to the bar

**Files:**
- Modify: registry files (parameter tuning only)
- Modify: `tests/golden/draw/sasha_office_quarter.json` (regenerated)
- Modify: `docs/qa/sasha-side-quarter-iteration.md`

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces: a quarter view meeting Tier C. **There is no quarter reference image** for any
  character — `characters/sasha/` has `front`, `side`, `back`, `silhouette` and
  `expressions`, but no three-quarter. So Tier B cannot score this view.

**How the quarter view is judged instead.** Three objective checks plus Tier C:

1. **Interpolation check.** Every projected width at azimuth 45° must lie between the front
   and side widths at the same height. The ellipse support function guarantees this
   mathematically; the test confirms the pipeline preserves it end to end.
2. **Silhouette area check.** The quarter silhouette's area must sit between the front and
   side areas after height normalisation.
3. **No-crossing check.** No path may cross the figure's midline in a way it does not in
   either the front or the side view — the usual symptom of a depth-sort error.

Then Tier C perceptual scoring, which is the real judge here.

- [ ] **Step 1: Write the three objective checks**

Create `tests/test_draw_quarter.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.compositor import composite
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.projection import half_extent
from pipeline.draw.skeleton import solve_skeleton
from pipeline.draw.anatomy import load_anatomy, resolve_anatomy

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _specs(view):
    cfg = _cfg()
    palette = build_palette(cfg["palette"], cfg["style"])
    return composite(build_paths(cfg, "office", view, REG), view,
                     cfg["style"], palette, cfg["anatomy"]["head_count"])


def _width(view):
    us = [p[0] for s in _specs(view) for p in s.points]
    return max(us) - min(us)


def test_every_joint_projects_to_an_intermediate_width_at_quarter():
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG), _cfg()["anatomy"])
    s = solve_skeleton(anatomy)
    for name, joint in s.joints.items():
        f = half_extent(joint.girth, "front")
        d = half_extent(joint.girth, "side")
        q = half_extent(joint.girth, "quarter")
        lo, hi = min(f, d), max(f, d)
        assert lo - 1e-9 <= q <= hi + 1e-9, (name, f, d, q)


def test_the_figure_width_at_quarter_lies_between_front_and_side():
    f, s, q = _width("front"), _width("side"), _width("quarter")
    lo, hi = min(f, s), max(f, s)
    assert lo <= q <= hi, (f, s, q)


def test_the_quarter_view_is_not_a_copy_of_either_neighbour():
    f = [s.points for s in _specs("front")]
    d = [s.points for s in _specs("side")]
    q = [s.points for s in _specs("quarter")]
    assert q != f and q != d


def test_the_quarter_view_has_at_least_as_many_paths_as_the_side_view():
    assert len(_specs("quarter")) >= len(_specs("side"))


def test_no_path_crosses_the_midline_in_quarter_unless_it_does_in_front():
    def crossers(view):
        out = 0
        for spec in _specs(view):
            us = [p[0] for p in spec.points]
            if min(us) < -1e-6 < 1e-6 < max(us):
                out += 1
        return out

    assert crossers("quarter") <= crossers("front") + crossers("side")


def test_quarter_paths_are_depth_sorted_within_each_layer():
    from pipeline.draw.constants import LAYER_STACK
    specs = _specs("quarter")
    indices = [LAYER_STACK.index(s.layer) for s in specs]
    assert indices == sorted(indices)


def test_the_quarter_figure_stands_on_the_floor_and_is_six_heads_tall():
    zs = [p[2] for s in _specs("quarter") for p in s.points]
    assert min(zs) == pytest.approx(0.0, abs=0.12)
    assert max(zs) == pytest.approx(6.0, abs=0.15)


def test_the_quarter_view_carries_garment_geometry():
    assert [s for s in _specs("quarter") if s.layer.startswith("garment")]


def test_there_is_no_quarter_reference_image_and_that_is_recorded():
    doc = (ROOT / "docs" / "qa" / "sasha-side-quarter-iteration.md").read_text(
        encoding="utf-8")
    assert "no quarter reference" in doc.lower(), (
        "the iteration log must state that Tier B cannot score the quarter view"
    )
    assert not (ROOT / "characters" / "sasha" / "quarter.jpeg").exists()
```

- [ ] **Step 2: Run them**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_quarter.py -v`
Expected: the first eight PASS (the projection maths guarantees the interpolation
properties); the last FAILS until Step 4 adds the note to the iteration log.

A failure in `test_every_joint_projects_to_an_intermediate_width_at_quarter` would mean
`half_extent` is not the ellipse support function any more — that is a Phase 1 regression,
not a quarter-view problem.

A failure in `test_no_path_crosses_the_midline_in_quarter_unless_it_does_in_front` is the
depth-sort error spec §12 predicts. Fix it in `occlusion.py` with a test, not by loosening
this assertion.

- [ ] **Step 3: Build, render, score**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

`view_image renders/sasha/turnaround_office_quarter.png` and
`silhouette_office_quarter.png`. Score 0–10 per CLAUDE.md's checklist. With no reference to
compare against, judge against the front and side references *jointly*: a quarter view is
wrong if it could not be the same character seen from between them.

- [ ] **Step 4: Record the quarter section of the iteration log**

Fill the Quarter table in `docs/qa/sasha-side-quarter-iteration.md`, and add above it:

```markdown
**There is no quarter reference image** for any of the nine characters — `characters/<name>/`
holds `front`, `side`, `back`, `silhouette` and `expressions` only. Tier B therefore cannot
score this view. It is judged by three objective interpolation checks
(`tests/test_draw_quarter.py`) plus Tier C perceptual scoring against the front and side
references jointly.
```

- [ ] **Step 5: Iterate**

| Symptom | Fix |
|---|---|
| Figure looks like a squashed front view | depth values too small — re-check Task 1 |
| Figure looks like a rotated flat cutout | correct; GP is flat. Judge whether it reads, not whether it is 3D |
| Far arm punches through the torso | `occlusion.py` — quarter sorts rather than hides; consider hiding above a higher overlap fraction |
| Head profile reads as neither front nor side | `bodyparts/head.json` → `pts.quarter` |
| Shoe direction ambiguous | `bodyparts/foot.json` → `pts.quarter` |

- [ ] **Step 6: Regenerate golden, run everything, commit**

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
.venv/Scripts/python.exe -m pytest tests/ -q
```

Expected: PASS, with the front and side IoU tests still at or above their thresholds.

```bash
git add registry/ tests/ docs/qa/sasha-side-quarter-iteration.md
git commit -m "feat: sasha quarter view to the quality bar

No quarter reference image exists for any character, so Tier B cannot score
this view. Judged instead by three objective interpolation checks — every
quarter width must lie between the front and side widths, the silhouette area
must too, and no path may cross the midline unless it does in a neighbour —
plus Tier C against the front and side references jointly.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Sasha's quarter view meets the bar, judged by three objective interpolation checks plus Tier C, since no quarter reference image exists for any of the nine characters.
```

---

### Task 6: Go/no-go on derived views

**Files:**
- Create: `docs/qa/derived-views-decision.md`
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`

**Interfaces:**
- Consumes: the evidence from Tasks 1–5.
- Produces: a written decision. **This is the phase's purpose** — spec §11 puts Phase 3
  early precisely so this answer arrives with one character migrated, not eight.

**This task has no code.** It is a measurement, a judgement and a written record. Take it
seriously: if the answer is no, Phases 4–6 change shape, and finding that out now is the
whole point of ordering the phases this way.

- [ ] **Step 1: Gather the evidence**

```bash
.venv/Scripts/python.exe -c "
import glob, json
total = per_view = per_view_pts = 0
detail = []
for pattern in ('registry/wardrobe/*.json', 'registry/bodyparts/*.json'):
    for path in sorted(glob.glob(pattern)):
        doc = json.load(open(path, encoding='utf-8'))
        for part in doc['parts']:
            total += 1
            tags = []
            if 'views' in part:
                per_view += 1
                tags.append('views=' + ','.join(part['views']))
            if isinstance(part.get('pts'), dict):
                per_view_pts += 1
                tags.append('pts per view')
            if tags:
                detail.append(f\"  {path}  {part['prim']}  {' + '.join(tags)}\")
print(f'total parts           {total}')
print(f'using a views filter  {per_view}  ({per_view/total:.0%})')
print(f'using per-view pts    {per_view_pts}  ({per_view_pts/total:.0%})')
print(f'either                {per_view + per_view_pts}  ({(per_view+per_view_pts)/total:.0%})')
print()
print('\n'.join(detail))
"
```

```bash
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, reference_path, side_reference_path
print('front IoU', round(silhouette_iou('renders/sasha/turnaround_office_front.png', reference_path('sasha')), 4))
print('side IoU ', round(silhouette_iou('renders/sasha/turnaround_office_side.png', side_reference_path('sasha')), 4))
"
```

And the Tier C scores from `docs/qa/sasha-side-quarter-iteration.md`.

- [ ] **Step 2: Apply the decision rule**

The design succeeds if **all four** hold:

1. Per-view overrides (either mechanism) are at or under **25%** of all parts.
2. Side IoU meets the Task 8 threshold, and the front IoU has not regressed.
3. All eight objective quarter checks in `tests/test_draw_quarter.py` pass.
4. Tier C: side and quarter both score ≥ 7.0 silhouette and turnaround, ≥ 8.0 technical.

- [ ] **Step 3: Write `docs/qa/derived-views-decision.md`**

```markdown
# Derived Views — Go/No-Go Decision

**Date:** <fill>
**Question:** can a side and a quarter view be derived cleanly from a 3D skeleton, or does
each view need to be drawn?

## Evidence

| Criterion | Threshold | Measured | Pass |
|---|---|---|---|
| Per-view overrides as a share of all parts | ≤ 25% | <fill> | <fill> |
| Side IoU vs `side.jpeg` | ≥ <fill> | <fill> | <fill> |
| Front IoU (no regression) | ≥ <fill, the Phase 2 figure> | <fill> | <fill> |
| Objective quarter checks | 8 of 8 | <fill> | <fill> |
| Tier C side — silhouette / turnaround / technical | 7.0 / 7.0 / 8.0 | <fill> | <fill> |
| Tier C quarter — silhouette / turnaround / technical | 7.0 / 7.0 / 8.0 | <fill> | <fill> |

## Parts that needed a per-view override, and why

<fill: one line per part, from Step 1's detail output, with the reason.>

## Decision

<fill: GO or NO-GO.>

<fill: two or three sentences of reasoning tied to the numbers above, not to impressions.>

## Consequences

<fill, on GO: Phases 4-6 proceed as planned. Note any part where the override is expected
to be needed for other characters too.>

<fill, on NO-GO: which of the four criteria failed, and which fallback applies — see below.>
```

Fill every `<fill>`.

- [ ] **Step 4: If NO-GO, take the fallback — do not churn**

Spec §12 names the fallback and warns against churning on it. Three graded options, in
order of preference:

**Fallback A — raise the override budget, with the reason recorded.**
If overrides are between 25% and 45% and every quality bar is met, the design works but
needs more escape hatches than hoped. Raise the ceiling in
`TestPerViewOverrideBudget` to the measured figure plus 5%, record the new number and the
reason in the decision document, and proceed. Phase 5's per-character work then carries a
known, bounded cost.

**Fallback B — derive front and side, author quarter.**
If front and side both pass but the quarter view cannot be made to read, drop quarter from
the derived set: give every quarter-view part an explicit per-view `pts` or `views` entry and
treat quarter as an authored view. This keeps two of three views derived — still a large win
over 60 per-view functions — and the interface (three views, same frame numbers) is
unchanged, so rigging and scene assembly are unaffected. Record it, update Task 7's deletion
list to keep the quarter functions, and proceed.

**Fallback C — reduced detail rather than more overrides.**
If specific parts are the problem — spec §12 names hands and hair as where flat-shade
procedural art usually fails — then "the correct answer is a reduced-detail hand, stated
openly rather than churned on". Simplify that part's outline in every view until it reads at
animation scale, record the reduction in the decision document, and proceed.

**Not an option:** reverting to per-view Python functions. Spec §4.2 identifies those 60
functions as a *symptom* of `compute_landmarks` having no depth axis, and the depth axis now
exists and is measured. If all three fallbacks fail, stop and escalate to the user with the
decision document rather than starting a fourth approach.

- [ ] **Step 5: Record the decision in the overview**

Add to the overview's "Design clarifications against the spec" section:

```markdown
6. **Derived views: <fill GO or NO-GO>.** Decided 2026-09-20 on measured evidence — see
   [`docs/qa/derived-views-decision.md`](../../qa/derived-views-decision.md). <fill: one
   sentence of consequence.>
```

- [ ] **Step 6: Commit**

```bash
git add docs/qa/derived-views-decision.md docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md
git commit -m "docs: go/no-go decision on derived side and quarter views

The riskiest assumption in the design, decided on measured evidence with one
character migrated rather than eight, which is why spec 11 puts this phase
early.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Recorded the derived-views go/no-go decision in docs/qa/derived-views-decision.md on measured evidence: per-view override share, side IoU, the eight objective quarter checks and Tier C scores.
```

---

### Task 7: Delete the ~60 per-view functions

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py`
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: a GO (or a Fallback A/C) decision from Task 6. **On Fallback B, keep the
  quarter-view functions** and delete only the side ones.
- Produces: `gen_humanoid_template.py` reduced to its front-view path, which the eight
  legacy characters still need until Phase 5.

**Do not start this task before Task 6's decision is written.** Deleting the fallback before
knowing whether it is needed is how a phase paints itself into a corner.

- [ ] **Step 1: Inventory what is actually per-view**

```bash
grep -n "^def .*_side\|^def .*_quarter\|^def .*side(\|^def .*quarter(" pipeline/character/infrastructure/gen_humanoid_template.py
grep -c "^def " pipeline/character/infrastructure/gen_humanoid_template.py
```

Record the count and the list. Then find who calls each:

```bash
.venv/Scripts/python.exe -c "
import ast, pathlib
p = pathlib.Path('pipeline/character/infrastructure/gen_humanoid_template.py')
tree = ast.parse(p.read_text(encoding='utf-8'))
defs = {n.name: n.lineno for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
per_view = {n: l for n, l in defs.items() if '_side' in n or '_quarter' in n}
src = p.read_text(encoding='utf-8')
for name, line in sorted(per_view.items(), key=lambda kv: kv[1]):
    uses = src.count(name) - 1
    print(f'{line:5d}  {name:45s} referenced {uses} time(s) elsewhere')
print()
print(f'{len(per_view)} per-view functions of {len(defs)} total')
"
```

- [ ] **Step 2: Check nothing outside this module and its tests uses them**

```bash
.venv/Scripts/python.exe -c "
import ast, pathlib, glob
p = pathlib.Path('pipeline/character/infrastructure/gen_humanoid_template.py')
tree = ast.parse(p.read_text(encoding='utf-8'))
names = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
         and ('_side' in n.name or '_quarter' in n.name)]
for f in glob.glob('pipeline/**/*.py', recursive=True) + glob.glob('tests/**/*.py', recursive=True) + glob.glob('scripts/**/*.py', recursive=True):
    if f.endswith('gen_humanoid_template.py'):
        continue
    text = open(f, encoding='utf-8').read()
    hits = [n for n in names if n in text]
    if hits:
        print(f, hits)
"
```

Expected: only `tests/test_gen_humanoid_template.py`. Any other file means a per-view
function is live elsewhere — investigate before deleting.

- [ ] **Step 3: Confirm the front-view path survives their removal**

The functions being deleted are called from a view dispatch inside
`build_humanoid_template`. Find it:

```bash
grep -n "quarter\|\"side\"\|'side'" pipeline/character/infrastructure/gen_humanoid_template.py | head -40
```

The dispatch must be reduced to the front branch, not deleted — the eight legacy characters
render from frame 1. Their side and quarter frames will be **empty** after this task. That
is acceptable and expected: Phase 5 migrates them to the draw engine, which fills all three.
Record it explicitly in the commit message so an empty legacy side frame is not later read
as a bug.

- [ ] **Step 4: Write the failing test**

Append to `tests/test_gen_humanoid_template.py`:

```python
def test_no_per_view_side_or_quarter_functions_remain():
    import ast
    import pathlib
    p = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
         / "infrastructure" / "gen_humanoid_template.py")
    tree = ast.parse(p.read_text(encoding="utf-8"))
    offenders = [
        n.name for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef)
        and ("_side" in n.name or "_quarter" in n.name)
    ]
    assert not offenders, f"per-view functions still present: {offenders}"


def test_the_module_is_substantially_smaller():
    import pathlib
    p = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
         / "infrastructure" / "gen_humanoid_template.py")
    lines = len(p.read_text(encoding="utf-8").splitlines())
    assert lines < 800, (
        f"{lines} lines; the per-view functions were ~60 of ~1282 and should "
        f"bring it well under 800"
    )


def test_the_front_view_path_still_exists():
    from pipeline.character.infrastructure.gen_humanoid_template import (
        build_humanoid_template, LAYERS, EMOTION_FRAME_MAP,
    )
    assert callable(build_humanoid_template)
    assert LAYERS
    assert EMOTION_FRAME_MAP
```

On Fallback B, change the first test to assert only `_side` functions are gone, and say why
in a comment — that is a WHY the code does not carry.

- [ ] **Step 5: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v -k "per_view or smaller or front_view_path"`
Expected: the first two FAIL, listing every per-view function and the current line count.

- [ ] **Step 6: Delete them**

Delete each function from Step 1's list, and reduce the view dispatch in
`build_humanoid_template` to the front branch. Then delete every test in
`tests/test_gen_humanoid_template.py` that referenced a deleted function.

- [ ] **Step 7: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v`
Expected: PASS, with a lower test count. Record the reduction.

- [ ] **Step 8: Verify a legacy character still builds and renders**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character neil
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character neil
```

Expected: exit 0. `view_image renders/neil/turnaround_office_front.png` — the front view
must be unchanged from before this task. `renders/neil/turnaround_office_side.png` will be
empty or near-empty; that is the expected consequence recorded in Step 3.

- [ ] **Step 9: Verify sasha is unaffected**

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

Run: `.venv\Scripts\python.exe -m pytest tests/test_reference_metrics.py -v --runxfail`
Expected: front and side IoU unchanged — sasha does not touch `gen_humanoid_template`'s
draw functions at all.

- [ ] **Step 10: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "chore: delete the per-view side and quarter draw functions

These ~60 functions existed because compute_landmarks had no depth axis, so a
side or quarter view could not be derived and had to be hand-drawn per view.
The depth axis now exists and is measured from side.jpeg, and sasha's side and
quarter views come from the same code as her front. The eight legacy
characters keep their front-view path until Phase 5; their side and quarter
frames are empty in the interim, which is expected, not a bug.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 11: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted the ~60 per-view side and quarter draw functions from gen_humanoid_template.py; they existed only because the old 2D landmark solver had no depth axis, and the measured one now derives all three views from the same code.
```

---

### Task 8: Revisit the Tier B thresholds with three views of evidence

**Files:**
- Modify: `docs/qa/tier-b-baseline.md`
- Modify: `tests/test_reference_metrics.py`

**Interfaces:**
- Consumes: front and side measurements across the whole phase.
- Produces: final thresholds, and the `SIDE_IOU_MIN` value Task 4 left unset.

**Why now and only now.** Phase 2 Task 10's document says the thresholds "are revisited once
— at the end of Phase 3, when side and quarter views exist and the metric has three views of
evidence rather than one. They are not adjusted to make a failing render pass." This is that
revision. The distinction matters: revising upward on evidence is calibration; revising
downward to pass is cheating.

- [ ] **Step 1: Measure all three views, and the bounds for each**

```bash
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import (
    silhouette_iou, proportion_ratios, palette_distance,
    reference_path, side_reference_path,
)
front_ref, side_ref = reference_path('sasha'), side_reference_path('sasha')
print('FRONT')
print('  render vs ref   ', round(silhouette_iou('renders/sasha/turnaround_office_front.png', front_ref), 4))
print('  ref vs itself   ', round(silhouette_iou(front_ref, front_ref), 4))
print('  ref vs trevor   ', round(silhouette_iou(front_ref, reference_path('trevor')), 4))
print('SIDE')
print('  render vs ref   ', round(silhouette_iou('renders/sasha/turnaround_office_side.png', side_ref), 4))
print('  ref vs itself   ', round(silhouette_iou(side_ref, side_ref), 4))
print('  ref vs trevor   ', round(silhouette_iou(side_ref, side_reference_path('trevor')), 4))
print('PALETTE')
print('  front render    ', round(palette_distance('renders/sasha/turnaround_office_front.png', front_ref), 2))
print('  side render     ', round(palette_distance('renders/sasha/turnaround_office_side.png', side_ref), 2))
"
```

- [ ] **Step 2: Check the metric's own repeatability**

A threshold tighter than the measurement's noise floor is a flaky test. Measure the noise:

```bash
.venv/Scripts/python.exe -c "
import os, tempfile
import numpy as np
from PIL import Image
from pipeline.qa.reference_metrics import silhouette_iou, reference_path
ref = reference_path('sasha')
png = 'renders/sasha/turnaround_office_front.png'
base = silhouette_iou(png, ref)
src = np.asarray(Image.open(png).convert('RGB'))
shifted = []
tmp = os.path.join(tempfile.gettempdir(), 'iou_shift.png')
for dx in (-2, -1, 1, 2):
    Image.fromarray(np.roll(src, dx, axis=1)).save(tmp)
    shifted.append(silhouette_iou(tmp, ref))
os.remove(tmp)
print('base           ', round(base, 4))
print('under +/-2px   ', [round(s, 4) for s in shifted])
print('noise floor    ', round(base - min(shifted), 4))
"
```

Any threshold must sit at least one noise floor below the achieved value.

- [ ] **Step 3: Update `docs/qa/tier-b-baseline.md`**

Add a section, keeping the Phase 2 measurements above it so the history is visible:

```markdown
## Revision — end of Phase 3

Three views of evidence rather than one. Thresholds are set one measured noise floor below
the achieved value, and above the unrelated-figure lower bound.

| Metric | Phase 2 threshold | Achieved | Noise floor (±2px) | Phase 3 threshold |
|---|---|---|---|---|
| front `silhouette_iou` | <fill> | <fill> | <fill> | <fill> |
| side `silhouette_iou` | — | <fill> | <fill> | <fill> |
| front `palette_distance` | <fill> | <fill> | — | <fill> |
| side `palette_distance` | — | <fill> | — | <fill> |
| proportion ratios | ±12% | <fill> | — | <fill> |

Quarter view has **no reference image** and therefore no IoU threshold. It is gated by the
eight objective interpolation checks in `tests/test_draw_quarter.py` plus Tier C.

**No threshold in this table was lowered to make a render pass.** <fill: if any threshold
did move down, state which, by how much, and the measurement that justified it.>
```

- [ ] **Step 4: Set the thresholds in the test and remove the xfail**

In `tests/test_reference_metrics.py`, set `SILHOUETTE_IOU_MIN`, `SIDE_IOU_MIN` and
`PALETTE_DISTANCE_MAX` to the Phase 3 values, and delete the `@pytest.mark.xfail` from
`test_sasha_side_meets_the_silhouette_threshold`.

- [ ] **Step 5: Run everything**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, no xfails, the only skip being the Phase 4 emotions skip.

- [ ] **Step 6: Commit**

```bash
git add docs/qa/tier-b-baseline.md tests/test_reference_metrics.py
git commit -m "test: revise Tier B thresholds with three views of evidence

The single revision Phase 2 scheduled. Thresholds sit one measured noise floor
below the achieved value and above the unrelated-figure lower bound, with the
noise floor measured by shifting the render +/-2px. No threshold was lowered
to make a render pass.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Revised the Tier B thresholds with front and side evidence and a measured +/-2px noise floor, and set the side IoU threshold Phase 3 Task 4 had left open.
```

---

### Task 9: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`
- Modify: `CLAUDE.md` (Phase Status)

- [ ] **Step 1: Capture the numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
wc -l pipeline/character/infrastructure/gen_humanoid_template.py
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, reference_path, side_reference_path
print('front IoU', round(silhouette_iou('renders/sasha/turnaround_office_front.png', reference_path('sasha')), 4))
print('side IoU ', round(silhouette_iou('renders/sasha/turnaround_office_side.png', side_reference_path('sasha')), 4))
"
```

- [ ] **Step 2: Mark Phase 3 done in the overview**

Change the Phase 3 row's Status to
`✅ Done — <N> tests, front IoU <X>, side IoU <Y>, gen_humanoid_template down to <L> lines, decision: <GO/NO-GO>`.

- [ ] **Step 3: Verify all three views in the Blender GUI**

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/sasha/sasha.blend
```

Step to frames 1, 10 and 20 and confirm each view is populated, on the right layers, with
one arm visible in side view and both in front and quarter.

- [ ] **Step 4: Commit and update CHANGELOG**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md CLAUDE.md
git commit -m "docs: mark Phase 3 side and quarter views complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Phase 3 complete: girth depths measured, occlusion pass added, sasha's side and quarter views at the bar, the ~60 per-view functions deleted and the derived-views decision recorded.
```

---

## Phase exit criteria

All must hold before Phase 4 starts.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no xfails; the only skip is
      the Phase 4 emotions skip
- [ ] Girth depths measured from `side.jpeg`, with `docs/qa/depth-calibration.md` complete
      and no `<fill>` remaining
- [ ] Front-view golden output byte-identical to Phase 2 after the depth calibration
- [ ] Sasha's side view meets its Tier B threshold and scores ≥ 7.0 / ≥ 8.0 on Tier C
- [ ] Sasha's quarter view passes all eight objective checks and scores ≥ 7.0 / ≥ 8.0
- [ ] Per-view overrides at or below the recorded ceiling, with each one justified
- [ ] `docs/qa/derived-views-decision.md` written, with a GO or a named fallback, and no
      `<fill>` remaining
- [ ] No `_side` or `_quarter` function remains in `gen_humanoid_template.py` (or only the
      quarter ones, on Fallback B, with the reason recorded)
- [ ] `gen_humanoid_template.py` under 800 lines
- [ ] The eight legacy characters still build and render their front view unchanged
- [ ] Tier B thresholds revised once, upward or held, with the noise floor measured
- [ ] `tests/test_debt_ratchet.py` — 3 passed
- [ ] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 3 side and quarter)`
