# Phase 4.5 — Body/Garment Shape Pass and Face Blockers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lift sasha's Tier C cap before Phase 5 copies it eight times: fix the body and
garment shape (blazer hem, suit shading in profile, neck, legs, lapels, shoes) and four of the
five face blockers (overlay slivers, iris/lip colour roles, the lid covering the iris, an
upper-lid-only seam).

**Architecture:** Three small primitive extensions (`panel.hem_at`, `shade` on panel and tube,
`seam.span`), one face-rig extension (`clip_to`), one adapter fix (overlay roles stroke in
their own colour), two new palette roles (`iris`, `lip`). Everything else is registry tuning
against `characters/sasha/front.jpeg` and `side.jpeg`. Per-emotion pose is **carried** into
Phase 5: it needs body keys at emotion frames and builds on `pose.targets` (Phase 5 Task 3),
so doing it now would build pose twice.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest, numpy + Pillow.

**Spec:** `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md` (§6, §7.2, §8.2,
§9). Decision record: `docs/next_session_prompt.md` "Decide this before starting", answered
2026-10-04: do the shape pass first, and fix the face blockers except per-emotion pose.

## Global Constraints

- Work in `.worktrees/phase-4-5-shape-pass` (branch `phase-4-5-shape-pass`, from local
  `master` at `145a786`). Venv from the worktree: `../../.venv/Scripts/python.exe`.
- Baseline at `145a786` in this worktree: **1619 passed, 1 xfailed**. `build_all.py`: 0
  tracebacks, 12 PNGs per character and 18 for sasha. No task may reduce the pass count unless
  the same commit deletes the code those tests covered.
- Tier B gates (`docs/qa/tier-b-baseline.md`): front IoU ≥ 0.85 (now 0.8718), side IoU
  ≥ 0.84 (now 0.8479). Front palette and front shoulder/head pass. The side palette is a
  strict xfail (92.16 vs 54.21). When it starts passing, remove the xfail **in the same
  commit**.
- Only `pipeline/draw/adapter.py` imports bpy under `pipeline/draw/`. No raw line widths in
  `pipeline/draw/primitives/`, only weight classes.
- The eleven `LAYER_STACK` names are unchanged. The emotion frames key only face layers.
- Goldens change only through `../../.venv/Scripts/python.exe scripts/regen_golden.py`. Every
  task that changes geometry regenerates them and states which golden files changed and why.
  An unexplained golden diff is a bug.
- Judge every Blender run by `Traceback` count in its log plus the artifacts, never the exit
  code. Use `python -u` and write logs under `.superpowers/sdd/2026-10-04-phase-4-5-shape-pass/`.
- Never `git stash`. Use a WIP commit.
- Code style: no comments unless the WHY is non-obvious, no docstrings, YAGNI.
- CHANGELOG: after every commit, append `**<short-hash>** - <one sentence>` under
  `## 2026-10-04 (phase 4.5 shape pass)` in `CHANGELOG.md`, committed as `docs: log <hash> in CHANGELOG`.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

### Render commands (from the worktree root)

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
$log = ".superpowers/sdd/2026-10-04-phase-4-5-shape-pass"
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha *> "$log/assemble.log"
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha *> "$log/render.log"
(Select-String -Path "$log/assemble.log","$log/render.log" -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
../../.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py -q
```

Renders land in `renders/sasha/` (`turnaround_office_front.png`, `turnaround_office_side.png`,
`turnaround_office_quarter.png`, `emotion_*.png`). View them beside the reference with the
Read tool.

## Review Focus

1. **Other characters and pieces must not move.** `hem_at` defaults to 1.0, `shade` to 0.0
   and `span` to (0, 1). Their goldens must stay byte-identical: `shirt_v`, `trousers_slim`,
   every field-look piece, and every part that does not set the new key. Pinned by the
   default-equality tests in Tasks 2, 3 and 7.
2. **A shade on a role with no `.shadow` twin** (`accent`, `glow`, `line`) must raise and name
   the role, not emit an unknown material that fails later in Blender. Pinned in Task 3.
3. **The right eye must stay an exact mirror of the left** under `clip_to` and `span`, with
   the same winding. The existing `TestEmotionGeometry` mirror and winding tests must still
   pass. Task 6 and Task 7 each add a mirror check for their own key.
4. **An almost-closed lid** (`lid_cover` 0.9, so the sclera hits `_LID_SCALE_RANGE`'s 0.1
   floor) must still give a well-formed iris: no NaN and no duplicate consecutive points.
   Pinned in Task 6.
5. **Legacy characters still build.** The ROLES change (Task 5) and the adapter change
   (Task 1) touch the draw path only. Legacy `apply_face_materials` still reads its own
   `face.eyes.iris_color`. Pinned by the Task 9 `build_all.py` run: 0 tracebacks, 12 PNGs each.

---

## File Structure

| Path | Change | Task |
|---|---|---|
| `pipeline/draw/adapter.py` | overlay roles (`.shadow`, `.hi`, `glow`) stroke in their own colour | 1 |
| `pipeline/draw/primitives/panel.py` | `hem_at`; `shade`, `shade_side`, `shade_views` | 2, 3 |
| `pipeline/draw/primitives/tube.py` | `shade`, `shade_side`, `shade_views` | 3 |
| `pipeline/draw/primitives/shading.py` | **new**: shared shade validation and role | 3 |
| `pipeline/draw/primitives/seam.py` | `span` | 7 |
| `pipeline/draw/face.py` | `clip_to`: lid clips iris, pupil and catchlight | 6 |
| `pipeline/draw/constants.py`, `palette.py` | roles `iris`, `lip` | 5 |
| `registry/anatomy/humanoid.json` | `primitive_defaults` for new keys | 2, 3, 7 |
| `registry/schemas/*.schema.json` | new keys and roles | 2, 3, 5, 6, 7 |
| `registry/wardrobe/blazer.json`, `trousers_slim.json`, `shoes_heeled.json` | hem, shading, taper, lapels, shoes | 2, 3, 4 |
| `registry/bodyparts/neck.json` | neck shape | 4 |
| `registry/features/eye.json`, `mouth.json` | roles, `clip_to`, lid seams | 5, 6, 7 |
| `registry/characters/sasha.json` | palette `iris`/`lip`; face colour keys removed | 5 |
| `docs/qa/sasha-shape-pass.md` | **new** iteration log | 2–9 |
| tracker, `tier-b-baseline.md`, `derived-views-decision.md`, `next_session_prompt.md`, `CLAUDE.md`, Phase 5 plan errata | record | 9 |

---

### Task 1: Overlay roles render as strokes, not slivers

**Why:** `.shadow` and `.hi` (and `glow`) materials are fill-only (`show_stroke=False`).
Seams are **open** strokes, and an open stroke with a fill-only material renders only the
sliver its own polyline encloses. That is the "near-invisible `.shadow`/`.hi` seams" finding:
under-eye, nose line, lip shadow, and every garment `suit.shadow` seam. Fix: an overlay role
strokes in its own colour, so an open seam draws at its weight class.

**Files:**
- Modify: `pipeline/draw/adapter.py`
- Test: `tests/test_draw_adapter.py`

**Interfaces:**
- Produces: `OVERLAY_ROLES: tuple[str, ...]` in `adapter.py`, meaning the fill roles ending in
  `.shadow` or `.hi`, plus `glow`. Each gets `show_stroke=True` with
  `stroke_color == fill_color`. Base fills keep `OUTLINE_ROLE`.

- [ ] **Step 1: Confirm the cause before changing anything** (superpowers:systematic-debugging)

Open the worktree's `characters/sasha/sasha.blend` over MCP (check `bpy.data.is_dirty` first,
and save a copy to the scratchpad if dirty) or inspect it headless. Find one under-eye
`GP.Skin.Shadow` stroke on `face_features` at frame 1. Record its `cyclic` flag, its point
count and the material's `show_stroke`/`show_fill`. Expected: `cyclic=False`,
`show_stroke=False`, `show_fill=True`. If that is not what you find, stop and report: the
premise of this task is wrong.

- [ ] **Step 2: Write the failing test**

Append to `tests/test_draw_adapter.py` (reuse the file's existing palette fixture and
`MagicMock`-based `gp_data` pattern, as in the tests around line 106–170):

```python
def test_overlay_roles_stroke_in_their_own_colour(palette, gp_data):
    from pipeline.draw.adapter import OVERLAY_ROLES
    with patch("pipeline.draw.adapter.reuse_or_make_gp_material") as make:
        make.side_effect = lambda name, **kw: MagicMock(name=name, **{"name": name})
        DrawAdapter().build_materials(gp_data, palette)
    calls = {c.args[0]: c.kwargs for c in make.call_args_list}
    assert set(OVERLAY_ROLES) == {r for r in FILL_ROLES
                                  if r.endswith((".shadow", ".hi")) or r == "glow"}
    for role in OVERLAY_ROLES:
        kw = calls[material_name(role)]
        assert kw["show_stroke"] is True, role
        assert kw["show_fill"] is True, role
        assert kw["stroke_color"] == kw["fill_color"], role


def test_base_fills_keep_their_outline_role(palette, gp_data):
    with patch("pipeline.draw.adapter.reuse_or_make_gp_material") as make:
        make.side_effect = lambda name, **kw: MagicMock(name=name)
        DrawAdapter().build_materials(gp_data, palette)
    calls = {c.args[0]: c.kwargs for c in make.call_args_list}
    for role, outline in OUTLINE_ROLE.items():
        assert calls[material_name(role)]["stroke_color"] == hex_to_rgba(palette[outline])
```

Adapt the fixture names to the file's actual ones: read the top of the file first. Import
`material_name` from `pipeline.draw.compositor` and `hex_to_rgba` from
`pipeline.gp.infrastructure.gp_utils` if they are not already imported.

- [ ] **Step 3: Run it to verify it fails**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_adapter.py -v -k "overlay or outline_role"`
Expected: FAIL. `OVERLAY_ROLES` cannot be imported.

- [ ] **Step 4: Implement**

In `pipeline/draw/adapter.py`:

```python
STROKE_ROLES = ("line", "line.warm")
FILL_ROLES = tuple(sorted(ROLES - set(STROKE_ROLES)))
# Seams are open strokes; a fill-only material draws an open stroke as the sliver its
# polyline encloses, so overlays stroke in their own colour to draw at their weight.
OVERLAY_ROLES = tuple(r for r in FILL_ROLES if r.endswith((".shadow", ".hi")) or r == "glow")
```

In `build_materials`:

```python
            if is_line:
                stroke = rgba
            elif role in OVERLAY_ROLES:
                stroke = rgba
            elif outline:
                stroke = hex_to_rgba(palette[outline])
            else:
                stroke = (0.0, 0.0, 0.0, 0.0)
            mat = reuse_or_make_gp_material(
                name,
                fill_color=None if is_line else rgba,
                stroke_color=stroke,
                show_stroke=is_line or outline is not None or role in OVERLAY_ROLES,
                show_fill=not is_line,
            )
```

Rewrite the comment above `OUTLINE_ROLE` so it no longer says overlays "carry no line": they
carry a line in their own colour, never an outline colour. The existing test at
`tests/test_draw_adapter.py:161` (`overlays = ...`) asserts what overlays look like. Read it,
and update its expectation to the new rule rather than deleting it.

- [ ] **Step 5: Run the adapter tests, then the full suite**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_adapter.py -v`, then `tests/ -q`
Expected: PASS. Goldens are untouched, since geometry does not change.

- [ ] **Step 6: Render and look**

Run the render commands. Read `renders/sasha/emotion_neutral.png` and
`turnaround_office_side.png`. The under-eye, nose line and lip shadow should now be visible
thin lines, and the trouser/blazer `suit.shadow` seams visible dark lines. Record front IoU,
side IoU and side palette from the Tier B run in a new `docs/qa/sasha-shape-pass.md` (header:
`# Sasha — Phase 4.5 Shape Pass Log`, then a table with columns
`# | Change | front IoU | side IoU | front palette | side palette | notes`; row 0 is the
baseline 0.8718 / 0.8479 / 37.50 / 92.16, and row 1 is this task). If a seam is now too heavy
somewhere, note it. Do not tune it here.

- [ ] **Step 7: Commit, then CHANGELOG**

```bash
git add pipeline/draw/adapter.py tests/test_draw_adapter.py docs/qa/sasha-shape-pass.md
git commit -m "fix: overlay roles stroke in their own colour so open seams draw

Shadow, highlight and glow materials were fill-only, and every seam is an open
stroke, so under-eye, nose and lip shadows and every garment shadow seam
rendered as the hairline sliver their polyline encloses.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: `panel.hem_at`, and the blazer hems at the reference's 0.51

**Why:** The blazer panel runs `shoulder → hip`, and `hip.L` sits at 0.602 of the height
from the top. Both references hem at about 0.51. Re-tuning the segment fractions would move
every joint (two are pinned by tests, and the front IoU has 0.0218 of headroom). A hem
parameter moves only the hem.

**Files:**
- Modify: `pipeline/draw/primitives/panel.py`, `registry/anatomy/humanoid.json`
  (`primitive_defaults.panel.hem_at: 1.0`), `registry/schemas/wardrobe.schema.json` if
  wardrobe parts' keys are enumerated there, `registry/wardrobe/blazer.json`
- Test: `tests/test_draw_primitives.py` (`TestPanel`)

**Interfaces:**
- Produces: `PanelParams.hem_at: float = 1.0`, the hem's position as a fraction of the way
  from `waist` to `to_joint`. 1.0 is exactly `to_joint`, and is byte-identical to today.
  Valid range is `(0, 1]`, otherwise `ValueError`.

- [ ] **Step 1: Write the failing tests** (append to `TestPanel`)

```python
    def _lowest(self, paths):
        return min(p.z for path in paths for p in path.points)

    @pytest.mark.parametrize("view", VIEWS)
    def test_hem_at_one_is_byte_identical_to_the_default(self, view):
        sk = sasha_skeleton()
        assert panel_emit(sk, view, _blazer()) == panel_emit(sk, view, _blazer(hem_at=1.0))

    @pytest.mark.parametrize("view", VIEWS)
    def test_hem_at_raises_the_hem_between_waist_and_hip(self, view):
        sk = sasha_skeleton()
        waist_z, hip_z = sk["waist"].pos.z, sk["hip.L"].pos.z
        expected = waist_z + 0.55 * (hip_z - waist_z)
        assert self._lowest(panel_emit(sk, view, _blazer(hem_at=0.55))) == pytest.approx(
            expected, abs=0.02)

    def test_a_raised_hem_keeps_the_panel_wellformed_and_dense(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer(hem_at=0.55))
        assert_wellformed(paths, "panel")
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    @pytest.mark.parametrize("bad", [0.0, -0.1, 1.01])
    def test_hem_at_out_of_range_raises(self, bad):
        with pytest.raises(ValueError, match="hem_at"):
            panel_emit(sasha_skeleton(), "front", _blazer(hem_at=bad))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -v -k hem`
Expected: FAIL with `TypeError: ... unexpected keyword argument 'hem_at'`.

- [ ] **Step 3: Implement**

In `panel.py`, add `hem_at: float = 1.0` to `PanelParams` after `shoulder_slope`. Add:

```python
from pipeline.draw.curves import catmull_rom_chain, lerp, lerp_vec
from pipeline.draw.types import Girth, Joint, Path, Skeleton, Vec3


def _hem(waist, end, t: float):
    if t == 1.0:
        return end
    return Joint(name="hem", pos=lerp_vec(waist.pos, end.pos, t),
                 girth=Girth(lerp(waist.girth.w, end.girth.w, t),
                             lerp(waist.girth.d, end.girth.d, t)),
                 parent=None)
```

`lerp` and `lerp_vec` live in `pipeline/draw/curves.py` (`tube.py` imports them from there).
In `_edges`, replace `hip = _sided(skeleton, params.to_joint, side)` with:

```python
    hip = _hem(skeleton["waist"], _sided(skeleton, params.to_joint, side), params.hem_at)
```

At the top of `emit`:

```python
    if not 0.0 < params.hem_at <= 1.0:
        raise ValueError(f"panel hem_at must be in (0, 1], got {params.hem_at!r}")
```

Add `"hem_at": 1.0` to `registry/anatomy/humanoid.json`'s `primitive_defaults.panel`. If
`registry/schemas/wardrobe.schema.json` or `anatomy.schema.json` enumerates panel keys, add
`hem_at` (`number`, `exclusiveMinimum` 0, `maximum` 1).

- [ ] **Step 4: Run the tests**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -v -k "Panel"`, then `tests/ -q`
Expected: PASS, with goldens unchanged (nothing sets `hem_at` yet).

- [ ] **Step 5: Set the blazer's hem from the reference**

The target is a hem at 0.51 of the height from the top: `z = 6.0 × (1 − 0.51) = 2.94`. With
`waist.z = 3.605` and `hip.L.z = 2.390`, that gives `hem_at = (3.605 − 2.94) / (3.605 − 2.390) ≈ 0.55`.
Set `"hem_at": 0.55` on `blazer.json`'s `body` part.

The hem is now at a narrower girth than the hip, so re-fit `hem_flare` to the reference's hem
width. Measure the front reference's blazer half-width at the hem row in head units (one
head = the figure height / 6), with the width-profile method from
`docs/qa/sasha-front-iteration.md`. Then solve
`hem_flare = measured / lerp(waist.girth.w, hip.girth.w, 0.55) − 1`. The value is
expected to land near 0.7, not 1.0. Record the measurement and the result in the log.

Regenerate goldens: `../../.venv/Scripts/python.exe scripts/regen_golden.py`, then
`git diff --stat tests/golden/draw/`. Only sasha office files may change.

- [ ] **Step 6: Render, measure, look**

Run the render commands. Read the front and side turnarounds beside `front.jpeg` and
`side.jpeg`. Front and side IoU must stay ≥ 0.85 / ≥ 0.84. If either drops below its gate,
tune `hem_at` (±0.05) and `hem_flare` before anything else. Log every iteration as a row.

- [ ] **Step 7: Commit, then CHANGELOG**

```bash
git add pipeline/draw/primitives/panel.py tests/test_draw_primitives.py registry/ tests/golden/draw/ docs/qa/sasha-shape-pass.md
git commit -m "feat: panel hem_at; the blazer hems at the reference's 0.51

The blazer ended at the hip joint (0.60 of the height). A hem fraction moves only
the hem, so the front-calibrated segment fractions and their pinned tests stay.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Garment shading — `shade` on panel and tube

**Why:** The side reference's second colour cluster (16.7%) is suit shading: the back of the
jacket, under the arm, the back of the trouser leg. The engine paints it only as thin seams,
which is why the side palette is a strict xfail. A shade band is a second closed path along one
edge of the same outline, in the role's `.shadow` colour. It lands on `garment_shadow` (or
`body_shadow`) through the existing `layer_for`.

**Files:**
- Create: `pipeline/draw/primitives/shading.py`
- Modify: `pipeline/draw/primitives/panel.py`, `pipeline/draw/primitives/tube.py`,
  `registry/anatomy/humanoid.json` (defaults), schemas as in Task 2,
  `registry/wardrobe/blazer.json`, `registry/wardrobe/trousers_slim.json`,
  `tests/test_reference_metrics.py` (the side palette xfail, only if it now passes)
- Test: `tests/test_draw_primitives.py`

**Interfaces:**
- Produces, on both `PanelParams` and `TubeParams`:
  `shade: float = 0.0` (the fraction of the drawn width the band covers, measured from the
  shaded edge, in `[0, 0.5]`), `shade_side: str = "right"` (`"left"` or `"right"`: the screen
  edge the band hugs), `shade_views: tuple = ("front", "side", "quarter")`.
- `shading.py`:

```python
from __future__ import annotations

from pipeline.draw.constants import ROLES

SHADE_SIDES = {"left": -1.0, "right": 1.0}


def shade_role(role: str) -> str:
    shadow = f"{role}.shadow"
    if shadow not in ROLES:
        raise ValueError(
            f"shade needs a {shadow!r} role, which does not exist; roles with a "
            f"shadow are {sorted(r[:-7] for r in ROLES if r.endswith('.shadow'))}"
        )
    return shadow


def check_shade(shade: float, side: str, views) -> None:
    if not 0.0 <= shade <= 0.5:
        raise ValueError(f"shade must be in [0, 0.5], got {shade!r}")
    if side not in SHADE_SIDES:
        raise ValueError(f"shade_side must be one of {sorted(SHADE_SIDES)}, got {side!r}")
    if not views:
        raise ValueError("shade_views is empty")


def wants_shade(shade: float, views, view: str) -> bool:
    return shade > 0.0 and view in tuple(views)
```

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_draw_primitives.py`:

```python
class TestShade:
    @pytest.mark.parametrize("view", VIEWS)
    def test_no_shade_is_byte_identical(self, view):
        sk = sasha_skeleton()
        assert panel_emit(sk, view, _blazer()) == panel_emit(sk, view, _blazer(shade=0.0))
        assert tube_emit(sk, view, _upper_arm()) == tube_emit(sk, view, _upper_arm(shade=0.0))

    def test_a_shaded_tube_adds_one_closed_shadow_band(self):
        paths = tube_emit(sasha_skeleton(), "side", _upper_arm(shade=0.3))
        assert [p.role for p in paths] == ["skin", "skin.shadow"]
        assert paths[1].closed and paths[1].weight == "detail"

    def test_the_band_hugs_the_chosen_edge_and_stays_inside_the_outline(self):
        sk = sasha_skeleton()
        for side, pick in (("right", max), ("left", min)):
            fill, band = tube_emit(sk, "side", _upper_arm(shade=0.3, shade_side=side))
            fu = [project(p, "side")[0] for p in fill.points]
            bu = [project(p, "side")[0] for p in band.points]
            assert pick(bu) == pytest.approx(pick(fu), abs=1e-9), side
            assert min(fu) - 1e-9 <= min(bu) and max(bu) <= max(fu) + 1e-9, side
            width = max(fu) - min(fu)
            assert max(bu) - min(bu) == pytest.approx(0.3 * width, rel=0.15), side

    def test_a_shaded_profile_panel_adds_one_band_on_the_back_edge(self):
        sk = sasha_skeleton()
        paths = panel_emit(sk, "side", _blazer(shade=0.3, shade_side="right"))
        assert [p.role for p in paths] == ["suit", "suit.shadow"]
        fu = [project(p, "side")[0] for p in paths[0].points]
        bu = [project(p, "side")[0] for p in paths[1].points]
        assert max(bu) == pytest.approx(max(fu), abs=1e-6)
        assert min(bu) > min(fu)

    def test_front_halves_shade_only_the_half_on_the_chosen_side(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer(shade=0.3, shade_side="right"))
        bands = [p for p in paths if p.role == "suit.shadow"]
        assert len(paths) == 3 and len(bands) == 1
        assert min(project(p, "front")[0] for p in bands[0].points) > 0.0

    def test_shade_views_limits_the_band_to_those_views(self):
        sk = sasha_skeleton()
        params = _blazer(shade=0.3, shade_views=("side",))
        assert len(panel_emit(sk, "front", params)) == 2
        assert len(panel_emit(sk, "side", params)) == 2

    def test_a_shaded_band_is_wellformed(self):
        for view in VIEWS:
            paths = tube_emit(sasha_skeleton(), view, _upper_arm(shade=0.3))
            assert_no_duplicate_consecutive_points(paths)

    def test_shading_a_role_without_a_shadow_raises_and_names_it(self):
        with pytest.raises(ValueError, match="accent.shadow"):
            tube_emit(sasha_skeleton(), "side", _upper_arm(shade=0.3, role="accent"))

    @pytest.mark.parametrize("over,match", [
        ({"shade": 0.6}, "shade must be"),
        ({"shade": 0.3, "shade_side": "up"}, "shade_side"),
        ({"shade": 0.3, "shade_views": ()}, "shade_views"),
    ])
    def test_bad_shade_settings_raise(self, over, match):
        with pytest.raises(ValueError, match=match):
            panel_emit(sasha_skeleton(), "side", _blazer(**over))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -v -k Shade`
Expected: FAIL with `unexpected keyword argument 'shade'`.

- [ ] **Step 3: Implement `shading.py`** with the code in Interfaces above.

- [ ] **Step 4: Implement the tube band**

In `tube.py`, add the three fields to `TubeParams` (`shade_views: tuple = ("front", "side", "quarter")`).
Restructure `emit` so the edge offsets come from one helper, then:

```python
    check_shade(params.shade, params.shade_side, params.shade_views)
    ...
    fill = Path(points=tuple(points), closed=True, role=params.role, weight=params.weight,
                layer_hint=params.layer_hint, depth=(da + db) / 2.0)
    if not wants_shade(params.shade, params.shade_views, view):
        return [fill]
    sign = SHADE_SIDES[params.shade_side]
    edge, inner = [], []
    for i in range(n + 1):
        t = i / n
        centre = lerp_vec(a.pos, b.pos, t)
        h = lerp(ha, hb, t)
        edge.append(_offset(centre, right, sign * h))
        inner.append(_offset(centre, right, sign * h * (1.0 - 2.0 * params.shade)))
    band = Path(points=tuple(edge + list(reversed(inner))), closed=True,
                role=shade_role(params.role), weight="detail",
                layer_hint=params.layer_hint, depth=(da + db) / 2.0)
    return [fill, band]
```

Call `shade_role(params.role)` before building anything when `wants_shade` is true, so a bad
role raises even in a view without a band. A round cap is not shaded. The band stops at the
cap's base, which is fine for a shadow.

- [ ] **Step 5: Implement the panel band**

In `panel.py`, add the same three fields and validate them in `emit`. Factor `to_ctrl` out of
`_edges`, so a band can rebuild the outer chain with each `u` scaled:

```python
def _outer_uv(skeleton, view, params, side):  # the four (u, joint) pairs _edges builds today
    ...

def _chain(uv, sign, right, subdivisions):
    return catmull_rom_chain([(sign * u * right.x, j.pos.y + sign * u * right.y, j.pos.z)
                              for u, j in uv], subdivisions=subdivisions)
```

- Front and quarter: for the half whose `_SIDES[side]` equals `SHADE_SIDES[shade_side]`, the
  band is `_chain(outer_uv) + reversed(_chain([(u * (1 - shade), j) for u, j in outer_uv]))`.
- Side (profile): the shaded edge is the chain built with `side = "R"` when `shade_side` is
  `"right"`, and `"L"` otherwise. Its inner chain scales `u` by `(1 − 2·shade)`, because the
  profile's width spans both chains.

Build each band with `_path` and swap the role:
`dataclasses.replace(_path(params, view, pts), role=shade_role(params.role), weight="detail")`.
Append the band after the fill(s).

- [ ] **Step 6: Run the tests, then the suite**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -v`, then `tests/ -q`
Expected: PASS, goldens unchanged.

- [ ] **Step 7: Shade sasha in profile, matched to `side.jpeg`**

Add the shading to the wardrobe:
- `blazer.json` `body`: `"shade": 0.30, "shade_side": "right", "shade_views": ["side"]`;
- `trousers_slim.json` `leg`: `"shade": 0.30, "shade_side": "right", "shade_views": ["side"]`.

Add the defaults (`"shade": 0.0, "shade_side": "right", "shade_views": ["front", "side", "quarter"]`)
to `primitive_defaults.panel` and `.tube`. JSON gives `shade_views` as a list, so `wants_shade`
takes any iterable.

Confirm which screen side the back is on: read the current side render. The face points
left, so the back is "right". Regenerate goldens; only sasha office **side** files may change.

Render. Read `turnaround_office_side.png` beside `side.jpeg`. Run Tier B. Tune `shade`
(0.2–0.45) and, if the band is too faint at the `garment_shadow` layer's 0.4 opacity, raise
`_LAYER_OPACITY["garment_shadow"]` in `adapter.py`. That is a global change, so re-check the
front palette too. Do **not** change `style.shadow_shift`, because every derived colour moves
with it. Log each iteration.

If `test_side_palette...` (the strict xfail in `tests/test_reference_metrics.py:210`) now
XPASSes, the suite fails with XPASS(strict). Delete the xfail marker in this commit and
record the measured side palette in `docs/qa/tier-b-baseline.md` under a new
`## Revision — Phase 4.5` section. If it still fails, keep the xfail, update its reason with
the new number, and say what is still missing.

Then decide whether to shade the **front** too: the front reference darkens the blazer's
outer edges slightly. Try `shade_views: ["side", "front", "quarter"]` once. Keep it only if
the front palette stays ≤ 54.21 and front IoU is unchanged, and log the result either way.

- [ ] **Step 8: Commit, then CHANGELOG**

```bash
git add pipeline/draw/primitives/ tests/ registry/ docs/qa/ pipeline/draw/adapter.py
git commit -m "feat: shade bands on panel and tube; sasha's suit is shaded in profile

The side reference's second colour is suit shading, which the engine drew only as
seams. A shade band is a second closed path along one edge of the same outline in
the role's .shadow colour, so it rides the existing shadow layers.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Silhouette tuning — neck, legs, lapels, shoes

**Why:** With the hem and shading in place, the remaining shape faults are registry values:
- the neck is a flat-capped block as wide as the jaw (`neck.json`: `girth_a` 0.78,
  `taper` 1.12);
- the trouser legs are straight (`trousers_slim.json` leg `taper` 1.70 cancels the ankle's
  narrower girth);
- the lapel is a small bow-tie at the chest (`blazer.json` notch, `gorge_z` 0.12);
- the shoes are vertical slabs in front and a wedge in profile (`shoes_heeled.json`, a tube
  `ankle → toe`).

This task is art iteration. It invokes `gp-character-build`, and `gp-character-design` for
shape.

**Files:**
- Modify: `registry/bodyparts/neck.json`, `registry/wardrobe/trousers_slim.json`,
  `registry/wardrobe/blazer.json`, `registry/wardrobe/shoes_heeled.json`, goldens, the log
- If a target is unreachable with existing keys: one primitive change in its own commit, TDD,
  in the Task 2 shape (failing test, implement, default reproduces today's output).

**Targets (measure each from the reference before tuning, and log the measurement):**

| Item | Reference target | Keys to tune |
|---|---|---|
| Neck | front: neck width ≈ 0.35 of head width (measure), narrower than the jaw; reads as a column under the chin, mostly hidden by the collar | `neck.json` column `girth_a`, `taper`; `cap: "round"` at the chin end if the flat top shows |
| Legs | front: trousers taper from hip to ankle; ankle half-width ≈ 0.6 of the thigh's (measure at 0.62 and 0.90 of height) | `trousers_slim.json` leg `taper`, `girth_a` |
| Lapels | front: two lapel shapes from the collar (≈ 0.24 of height) down to the top button (≈ 0.43); side: one lapel edge visible | `blazer.json` notch `width`, `gorge_z`, `peak`, `roll`; the anchor can move to `waist` or stay at `chest` |
| Shoes | front: a low pump, foot narrower at the toe; side: heel at the back, toe forward, sole on the floor | `shoes_heeled.json`: per-view `blob` `pts` (`{"front": [...], "side": [...]}`) replacing or overlaying the tube |

**Rules:**
- Change one item at a time. Regenerate goldens, render, run Tier B, Read the three office
  turnarounds, and log a row.
- Front IoU ≥ 0.85 and side IoU ≥ 0.84 after every row. A change that drops a gate is
  reverted or re-tuned before the next item.
- **Stop rule:** at most four iterations per item. If an item cannot reach its target in four
  iterations, log the closest result and what limits it (a primitive's shape or a missing
  key), and move on. Phase 5 inherits that as a finding.
- If the notch primitive cannot draw a lapel long enough (its height is `2.6 × gorge_z`
  around one anchor, and a long `gorge_z` also widens the notch), the expected fix is a
  `length` key on `NotchParams` that stretches the shape vertically only, defaulting to
  today's. Write it TDD in its own commit: a default-equality test across `VIEWS`, plus a
  test that `length=2` doubles the z extent and leaves the u extent unchanged.
- A per-view `pts` dict counts toward the per-view override share (19/80). Recount it after
  the shoes, and log the new share.

- [ ] **Step 1: Neck** (measure, tune, render, log)
- [ ] **Step 2: Legs**
- [ ] **Step 3: Lapels**
- [ ] **Step 4: Shoes**
- [ ] **Step 5: Full suite**

Run `../../.venv/Scripts/python.exe -m pytest tests/ -q`. Expected: PASS.

- [ ] **Step 6: Commit (registry and goldens; any primitive change was already its own commit), then CHANGELOG**

```bash
git add registry/ tests/golden/draw/ docs/qa/sasha-shape-pass.md
git commit -m "feat: sasha's neck, tapered legs, lapels and shoes from the reference

<one line per item: the measured target and the value reached>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: `iris` and `lip` colour roles

**Why:** The iris draws in `shirt.shadow` and the lips in `hair`, while `face.eyes.iris_color`
and `face.mouth.lip_color` go unread on the draw path. The palette is a draw-engine
character's one colour source (CLAUDE.md), so the colours move **into** the palette as
roles, and the face-block keys go.

**Files:**
- Modify: `pipeline/draw/constants.py` (ROLES), `pipeline/draw/palette.py` (BASE_ROLES),
  `registry/schemas/character.schema.json` (palette `required` and `propertyNames`; face
  `eyes`/`mouth` forbid the old keys), `registry/characters/sasha.json`,
  `registry/features/eye.json` (iris `mat`), `registry/features/mouth.json` (lips `mat`)
- Test: `tests/test_draw_palette.py`, `tests/test_draw_schema.py`, `tests/test_draw_adapter.py`
  (its palette fixture at line ~36 gains `iris` and `lip`), `tests/test_gen_humanoid_template.py:651`
  (`test_sasha_json_has_face_and_emotions_blocks` asserts the old keys; repoint it at the palette)

**Interfaces:**
- Produces: `ROLES` has 16 roles, adding `iris` and `lip`. `BASE_ROLES` gains both, so a
  draw-engine palette must declare them. Neither has an outline (it is not in `OUTLINE_ROLE`)
  and neither is an overlay.

- [ ] **Step 1: Write the failing tests**

In `tests/test_draw_palette.py`:

```python
def test_iris_and_lip_are_base_roles_a_palette_must_declare():
    from pipeline.draw.palette import BASE_ROLES, build_palette
    assert {"iris", "lip"} <= set(BASE_ROLES)
    cfg = json.loads((ROOT / "registry/characters/sasha.json").read_text(encoding="utf-8"))
    palette = dict(cfg["palette"])
    del palette["lip"]
    with pytest.raises(KeyError, match="lip"):
        build_palette(palette, cfg["style"])


def test_sasha_declares_her_iris_and_lip_colours_in_the_palette():
    cfg = json.loads((ROOT / "registry/characters/sasha.json").read_text(encoding="utf-8"))
    assert cfg["palette"]["iris"] == "#6E8E7A"
    assert cfg["palette"]["lip"] == "#7A5548"
    assert "iris_color" not in cfg["face"]["eyes"]
    assert "lip_color" not in cfg["face"]["mouth"]
```

(Use the file's existing `ROOT`/`json`/`pytest` imports. Add any that are missing.)

In `tests/test_draw_schema.py`, a test that a draw-engine character with
`face.eyes.iris_color` fails validation and the error names `iris_color`. Copy sasha's cfg,
add the key back, and call `validate("character", cfg, "sasha", REG)` the way the file's other
schema tests do.

In `tests/test_draw_face.py`:

```python
def test_the_iris_and_lips_draw_in_their_own_roles():
    roles = {p.role for p in _face_paths("Neutral") if p.closed}
    assert {"iris", "lip"} <= roles
```

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_palette.py tests/test_draw_schema.py tests/test_draw_face.py -v -k "iris or lip"`
Expected: FAIL.

- [ ] **Step 3: Implement**

- `constants.py`: add `"iris", "lip"` to `ROLES`.
- `palette.py`: `BASE_ROLES = ("skin", "hair", "suit", "shirt", "accent", "glow", "line", "line.warm", "iris", "lip")`.
- `sasha.json`: move the two hex values into `palette` as `"iris"` and `"lip"`, and delete
  `face.eyes.iris_color` and `face.mouth.lip_color`.
- Schema: add both to the palette's `required` and `propertyNames.enum`. On `face.eyes`, add
  `"not": {"required": ["iris_color"]}`; on `face.mouth`, `"not": {"required": ["lip_color"]}`.
  Do not use a catch-all `patternProperties` (handoff trap 10).
- `eye.json`: the iris blob (`scale_from: ["eyes.width", "eyes.iris_frac"]`) `"mat": "iris"`.
- `mouth.json`: the `lips` blob `"mat": "lip"`.
- Fix the fixtures and tests listed under Files. Some face tests locate the iris or lips by
  their old role (`"shirt.shadow"`, `"hair"`): grep `tests/test_draw_face.py` and
  `tests/test_draw_emotions.py` for those roles and repoint them.

Check that the legacy path is untouched: `apply_face_materials` (`assemble_characters.py:113`)
runs only for legacy characters (line 351, after the draw branch at line 331). Confirm by
reading both. The legacy characters' face blocks keep their `iris_color`.

- [ ] **Step 4: Run the suite**

Run: `../../.venv/Scripts/python.exe -m pytest tests/ -q`
Expected: PASS. `test_draw_adapter`'s `len(gp.materials) == len(ROLES)` now means 16.

- [ ] **Step 5: Regenerate goldens.** Only sasha's emotion and look files change, and only in
  role names on the iris and lip paths. Check with `git diff tests/golden/draw/ | grep '"role"' | sort | uniq -c`.

- [ ] **Step 6: Render and look.** `emotion_neutral.png`: a green-grey iris and muted lips.
  Log it.

- [ ] **Step 7: Commit, then CHANGELOG**

```bash
git add pipeline/draw/ registry/ tests/ docs/qa/sasha-shape-pass.md
git commit -m "feat: iris and lip palette roles; face colour keys move into the palette

The iris drew in shirt.shadow and the lips in hair while face.eyes.iris_color and
face.mouth.lip_color went unread. The palette is a draw character's one colour
source, so both become roles and the face keys are now schema errors.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The lid covers the iris — `clip_to`

**Why:** `_shape_eye` (`face.py:272`) applies `lid_cover` and `squint` to every eye blob,
so a lowered lid squashes the iris and pupil into a flat ellipse instead of covering their
top. With `clip_to`, the lid shaping applies only to the sclera. The iris, pupil and
catchlight keep their shape and are clipped inside the shaped sclera.

**Files:**
- Modify: `pipeline/draw/face.py`, `registry/features/eye.json`,
  `registry/schemas/feature.schema.json` (allow `clip_to` on a part: a string naming an earlier
  part's `id`)
- Test: `tests/test_draw_face.py` (`TestEmotionGeometry`)

**Interfaces:**
- Consumes: Task 5's `iris` role.
- Produces: a face-feature part key `clip_to: "<id>"`. It names an earlier blob part of the
  same feature. That part's final points bound this blob's points vertically at each `du`.
  A part with `clip_to` is not shaped by the feature's shaper. Naming an id that has not
  been emitted raises `ValueError` and lists the available ids.

- [ ] **Step 1: Write the failing tests** (append to `TestEmotionGeometry`)

```python
    @staticmethod
    def _closed(paths, role, side):
        found = [p for p in paths if p.closed and p.role == role and _side_of(p) == side]
        assert len(found) == 1, (role, side, len(found))
        return found[0]

    def test_a_lowered_lid_cuts_the_iris_instead_of_squashing_it(self):
        open_ = _face_paths({"eye.L": {"lid_cover": 0.0}})
        hooded = _face_paths({"eye.L": {"lid_cover": 0.6}})
        iris_open = self._closed(open_, "iris", "L")
        iris_hooded = self._closed(hooded, "iris", "L")
        sclera = self._closed(hooded, "shirt", "L")
        assert _x_extent(iris_hooded) == pytest.approx(_x_extent(iris_open), rel=0.02)
        assert max(q.z for q in iris_hooded.points) <= max(q.z for q in sclera.points) + 0.01
        assert min(q.z for q in iris_hooded.points) == pytest.approx(
            min(q.z for q in iris_open.points), abs=0.01)

    def test_an_open_lid_leaves_the_iris_unclipped(self):
        face = _cfg()["face"]
        unclipped = dict(face, eyes={**face["eyes"], "lid_cover": 0.0})
        iris = self._closed(_face_paths({}, face=unclipped), "iris", "L")
        assert _z_extent(iris) == pytest.approx(_x_extent(iris) * 0.48 / 0.58, rel=0.1)

    def test_a_nearly_closed_lid_still_gives_a_wellformed_iris(self):
        paths = _face_paths({"eye.L": {"lid_cover": 0.9}})
        iris = self._closed(paths, "iris", "L")
        assert all(math.isfinite(c) for q in iris.points for c in (q.x, q.y, q.z))
        assert_no_duplicate_consecutive_points([iris])

    def test_clipped_eyes_stay_mirror_images(self):
        paths = _face_paths({"eye.L": {"lid_cover": 0.6}, "eye.R": {"mirror": "eye.L"}})
        left = self._closed(paths, "iris", "L")
        right = self._closed(paths, "iris", "R")
        assert sorted((-q.x, q.z) for q in left.points) == pytest.approx(
            sorted((q.x, q.z) for q in right.points), abs=1e-9)

    def test_clip_to_an_unknown_id_raises(self, tmp_path):
        ...  # copy registry/ to tmp_path, set the iris part's clip_to to "nope",
             # call build_face_paths with registry_dir=tmp_path, expect ValueError naming "nope"
```

Write the last test in full, following how `tests/test_draw_features.py` builds a temporary
registry (read it first; reuse its helper if there is one). Import `math` and
`assert_no_duplicate_consecutive_points` from `tests.draw_helpers` if not already imported.
The `0.48 / 0.58` ratio is the iris blob's own height/width from `eye.json` (z span −0.24 to
0.24, u span −0.34 to 0.24). If your measured value of this ratio differs, compute it from
the file rather than hard-coding a guess.

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_face.py -v -k "lid or clip"`
Expected: FAIL. The iris is squashed (x extent equal, but the bottom moves and the top
exceeds the sclera's), and `clip_to` is unknown.

- [ ] **Step 3: Implement**

In `face.py`:

```python
def _envelope(outline: list, du: float) -> tuple:
    lo_u = min(u for u, _ in outline)
    hi_u = max(u for u, _ in outline)
    du = _clamp(du, lo_u, hi_u)
    hits = []
    for (u0, v0), (u1, v1) in zip(outline, outline[1:] + outline[:1]):
        if min(u0, u1) <= du <= max(u0, u1) and u0 != u1:
            hits.append(v0 + (v1 - v0) * (du - u0) / (u1 - u0))
    if not hits:
        nearest = min(outline, key=lambda p: abs(p[0] - du))
        return nearest[1], nearest[1]
    return min(hits), max(hits)


def _clipped(pts: list, outline: list) -> list:
    out = []
    for du, dv in pts:
        lo, hi = _envelope(outline, du)
        out.append([du, _clamp(dv, lo, hi)])
    return out
```

Change `_resolve_face_part` to take `clips: dict` and handle `clip_to`:
- pop `clip_to` from `spec` before the `seam` and non-`blob` early returns;
- run the shaper only when there is no `clip_to`;
- after `spec["pts"]` is final, if `clip_to` is set, look up `clips[clip_to]` (or raise
  `ValueError(f"part clip_to={clip_to!r} names no earlier blob; available ids are {sorted(clips)}")`)
  and replace `spec["pts"]` with `_clipped(spec["pts"], clips[clip_to])`;
- if `part.get("id")`, store `clips[part["id"]] = spec["pts"]`.

In `build_face_paths`, create `clips = {}` next to `emitted = {}` (once per feature side)
and pass it in.

The sclera and the clipped blobs share the same transform `k`, `rot` and `squash`, so
clipping in final `[du, dv]` space is exact for the control polygon. The blob primitive then
smooths the control points, so the drawn iris can sit a hair outside the drawn sclera. The
0.01 tolerance in the test covers that.

Clamping can make two consecutive control points equal (two top points pressed onto the same
lid line). If `test_a_nearly_closed_lid_still_gives_a_wellformed_iris` fails on duplicates,
drop consecutive duplicate control points in `_clipped` (keep at least three). Do not loosen
the test.

In `eye.json`: add `"clip_to": "sclera"` to the iris, pupil and catchlight blobs.

- [ ] **Step 4: Run the face tests, then the suite**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_face.py tests/test_draw_emotions.py -v`, then `tests/ -q`
Expected: PASS. Existing `test_lid_cover_shortens_the_eye` still passes, since the sclera is
still shaped.

- [ ] **Step 5: Regenerate goldens.** The sasha emotion goldens change on the eye paths.
  Look files change only if they carry a face. Log which ones changed.

- [ ] **Step 6: Render and look** at all six `emotion_*.png`. Angry, Stressed and Defeated
  (heavier lids) should show an iris cut by the lid line. Log it.

- [ ] **Step 7: Commit, then CHANGELOG**

```bash
git add pipeline/draw/face.py registry/ tests/ docs/qa/sasha-shape-pass.md
git commit -m "feat: clip_to - the lid covers the iris instead of squashing it

lid_cover scaled every eye blob, so a heavy lid flattened the iris and pupil.
Lid shaping now applies to the sclera only, and the iris, pupil and catchlight
are clipped inside it.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: An upper-lid-only seam — `seam.span`

**Why:** A `path_of` seam runs the whole outline, so the eye's lid line is equally heavy all
round (see `emotion_neutral.png`: a thick black ring), and the dashed lash/crease seam spaces
its dashes evenly around the whole eye. The reference has a heavy upper lid and a light or
absent lower one.

**Files:**
- Modify: `pipeline/draw/primitives/seam.py`, `registry/anatomy/humanoid.json`
  (`primitive_defaults.seam.span: [0.0, 1.0]`), `registry/schemas/feature.schema.json`,
  `bodypart.schema.json` and `wardrobe.schema.json` wherever seam keys are enumerated,
  `registry/features/eye.json`
- Test: `tests/test_draw_primitives.py` (`TestSeam`), `tests/test_draw_face.py`

**Interfaces:**
- Produces: `SeamParams.span: tuple = (0.0, 1.0)`, the `[start, end]` fraction of the
  seam's spine to keep, with `0 ≤ start < end ≤ 1` (otherwise `ValueError`). The kept part
  still has at least `segments` points.

- [ ] **Step 1: Write the failing tests** (append to `TestSeam`)

```python
    @pytest.mark.parametrize("view", VIEWS)
    def test_a_full_span_is_byte_identical(self, view):
        params = _seam(from_joint="neck", to_joint="waist")
        assert seam_emit(sasha_skeleton(), view, params) == seam_emit(
            sasha_skeleton(), view, _seam(from_joint="neck", to_joint="waist", span=(0.0, 1.0)))

    def test_a_span_keeps_only_that_stretch_at_full_density(self):
        sk = sasha_skeleton()
        top, bottom = sk["neck"].pos.z, sk["waist"].pos.z
        half = seam_emit(sk, "front", _seam(from_joint="neck", to_joint="waist",
                                            span=(0.0, 0.5), segments=32))
        zs = [p.z for path in half for p in path.points]
        assert min(zs) == pytest.approx(top + 0.5 * (bottom - top), abs=0.02)
        assert max(zs) == pytest.approx(top, abs=1e-9)
        assert sum(len(p.points) for p in half) >= 32

    def test_a_span_works_on_a_path_of_seam(self):
        from pipeline.draw.types import Path, Vec3
        src = Path(points=tuple(Vec3(0.1 * i, 0.0, 0.0) for i in range(11)), closed=False,
                   role="suit", weight="contour", layer_hint="garment", depth=0.0)
        out = seam_emit(sasha_skeleton(), "front", _seam(path_of="x", span=(0.5, 1.0)),
                        source=src)
        xs = [p.x for path in out for p in path.points]
        assert min(xs) == pytest.approx(0.5, abs=0.02) and max(xs) == pytest.approx(1.0)

    @pytest.mark.parametrize("span", [(0.5, 0.5), (0.6, 0.2), (-0.1, 0.5), (0.0, 1.1)])
    def test_a_bad_span_raises(self, span):
        with pytest.raises(ValueError, match="span"):
            seam_emit(sasha_skeleton(), "front", _seam(from_joint="neck", to_joint="waist",
                                                       span=span))
```

In `tests/test_draw_face.py` (reuse `_closed` from Task 6, or `_side_of`):

```python
def test_the_upper_lid_line_runs_over_the_top_of_the_eye_only():
    paths = _face_paths("Neutral")
    sclera = next(p for p in paths if p.closed and p.role == "shirt" and _side_of(p) == "L")
    mid = 0.5 * (max(q.z for q in sclera.points) + min(q.z for q in sclera.points))
    lid = [p for p in paths if not p.closed and p.role == "line" and p.weight == "edge"
           and _side_of(p) == "L" and abs(_mean_x(p) - _mean_x(sclera)) < 0.2]
    assert lid, "no upper lid seam"
    assert all(q.z >= mid - 0.005 for p in lid for q in p.points)


def test_the_upper_lid_seams_are_mirror_images():
    paths = [p for p in _face_paths("Neutral") if not p.closed and p.role == "line"
             and p.weight == "edge"]
    left = sorted((round(-q.x, 9), round(q.z, 9)) for p in paths if _side_of(p) == "L"
                  for q in p.points)
    right = sorted((round(q.x, 9), round(q.z, 9)) for p in paths if _side_of(p) == "R"
                   for q in p.points)
    assert left == right
```

The second test assumes the only edge-weight `line` seams near the eyes are the lid seams.
If the mouth or brows also have edge-weight `line` seams, filter by height above the nose
anchor, as `_eye_and_brow_paths` does.

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py tests/test_draw_face.py -v -k "span or lid_line or lid_seams"`
Expected: FAIL.

- [ ] **Step 3: Implement**

In `seam.py`, add `span: tuple = (0.0, 1.0)` to `SeamParams`. In `emit`:

```python
    a, b = (float(x) for x in params.span)
    if not 0.0 <= a < b <= 1.0:
        raise ValueError(f"seam span must satisfy 0 <= start < end <= 1, got {params.span!r}")
    n = max(int(params.segments), 24)
    full = n if (a, b) == (0.0, 1.0) else math.ceil(n / (b - a))
```

Build the spine with `full` points instead of `n` (both modes), then keep
`spine[round(a * (full - 1)):round(b * (full - 1)) + 1]`. The `(0.0, 1.0)` case must take
exactly today's path, which the byte-identical test pins. Add `import math`.

In `eye.json`, replace the `lid` seam and the dashed `skin.shadow` seam with:

```json
    {"id": "lid", "prim": "seam", "path_of": "sclera", "mat": "line",
     "weight": "edge", "layer_hint": "face", "offset": 0.0, "dash": 0.0,
     "segments": 28, "span": [0.0, 0.45]},
    {"prim": "seam", "path_of": "sclera", "mat": "line.warm",
     "weight": "detail", "layer_hint": "face", "offset": 0.0, "dash": 0.0,
     "segments": 24, "span": [0.5, 0.95]},
    {"prim": "seam", "path_of": "sclera", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": 0.0,
     "dash": 0.5, "segments": 14, "span": [0.05, 0.40], "views": ["front", "quarter"]}
```

The sclera control points run from the inner corner `[-0.50, 0.02]` over the top to
`[0.48, 0.08]` (3 of 7 segments ≈ 0.43 of the loop). **Verify the split** by printing the
emitted sclera's first 50% of points against the anchor z before trusting 0.45. If the
blob's emitted loop starts somewhere else, adjust the spans so the test above passes: the
edge-weight seam must be above the eye's midline.

Add `"span": [0.0, 1.0]` to `primitive_defaults.seam` and the schemas. A JSON list becomes
a tuple through `float(x) for x in params.span`, so no conversion is needed elsewhere.

- [ ] **Step 4: Run the suite.** `../../.venv/Scripts/python.exe -m pytest tests/ -q`. Expected: PASS.
- [ ] **Step 5: Regenerate goldens** (sasha emotion files, and any look file with a face).
- [ ] **Step 6: Render and look.** All six emotions: a heavy upper lid, a light lower lid,
  no black ring. Log it.
- [ ] **Step 7: Commit, then CHANGELOG**

```bash
git add pipeline/draw/primitives/seam.py registry/ tests/ docs/qa/sasha-shape-pass.md
git commit -m "feat: seam span; a heavy upper lid and a light lower one

A path_of seam ran the whole outline, so the eye had an even black ring and its
lash dashes spaced round the whole eye. span keeps a stretch of the spine at full
density.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The stray stroke at the hair's left edge

**Why:** Phase 4 finding 7. A thin vertical stroke shows outside the hair's left outer edge
(visible in `emotion_neutral.png` at the left of the bob). It is a technical fault, and
technical scores 7.5 against 8.0.

**Files:** determined by the diagnosis. Likely `registry/bodyparts/hair.json` or a hair part's
seam.

- [ ] **Step 1: Diagnose** (superpowers:systematic-debugging). Use
  `build_paths(cfg, "office", "front", "registry")` with `emotion=None` and `emotion="Neutral"`.
  List every **open** path whose layer is `back_hair` or `front_hair`, or whose role starts
  with `hair`, with its role, weight, `min/max` x and z. The stray is a near-vertical open path
  whose x lies outside the hair outline's x range at that height. Name the part that emits it.
- [ ] **Step 2: Write a failing test** in `tests/test_draw_hair.py`: no open hair path's
  points lie more than 0.01 outside the closed hair outline's x range (front view, office
  look).
- [ ] **Step 3: Fix the cause** (registry or code, whichever the diagnosis names), run the
  suite, regenerate goldens, render, and confirm in `emotion_neutral.png`.
- [ ] **Step 4: Commit, then CHANGELOG.** Message: `fix: <the cause> drew a stray stroke outside the bob`.

If the diagnosis shows the stroke is not in the path list (it appears only in Blender), stop
and report it with the evidence. It is then an adapter or GP issue, out of this plan's scope.

---

### Task 9: Record the result

**Files:** `docs/qa/sasha-shape-pass.md`, `docs/qa/tier-b-baseline.md`,
`docs/qa/derived-views-decision.md`, `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`,
`docs/superpowers/plans/2026-09-20-primitive-draw-engine-phase-5-nine-characters.md`
(errata), `docs/next_session_prompt.md`, `CLAUDE.md`, `CHANGELOG.md`

- [ ] **Step 1: Clean full build**

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
../../.venv/Scripts/python.exe -u pipeline/build_all.py *> .superpowers/sdd/2026-10-04-phase-4-5-shape-pass/build-final.log
```

Expect 0 tracebacks, 12 PNGs per character and 18 for sasha. Then run the full suite and
Tier B, and record every number.

- [ ] **Step 2: Independent Tier C re-score.** Dispatch a fresh reviewer subagent that has
  not seen the iteration log. It loads `gp-visual-score`, reads the reference JPEGs and all 18
  sasha renders, and scores silhouettes, turnarounds, emotions and technical against the
  CLAUDE.md checklist. Record its scores beside the log's own, as Phase 4 did in
  `docs/qa/sasha-emotions-iteration.md`. Emotion pose support stays capped at 5. Say so.
- [ ] **Step 3: GUI check over MCP.** Check `bpy.data.is_dirty` first, and save a scratchpad
  copy if dirty. Open the worktree's `characters/sasha/sasha.blend` and confirm the 11 layers,
  16 materials (including `GP.Iris` and `GP.Lip`), and face keys at frames 1–6. Take a
  viewport screenshot.
- [ ] **Step 4: Update the records.**
  - `tier-b-baseline.md`: a `## Revision — Phase 4.5` section with the new numbers. Raise the
    IoU gates only if the headroom now clearly exceeds the 0.0092 noise floor, and say so either way.
  - `derived-views-decision.md`: a "Phase 4.5 re-score" section. If front, side and quarter
    now clear 7, the GO condition is met. If not, say what still caps them.
  - Overview tracker: a Phase 4.5 row in the phase table and a `## Phase 4.5 findings carried forward`
    section above Phase 4's. Mark resolved: the face blockers 1, 2, 3 and 5 (Phase 4 finding 2),
    the side palette xfail (Phase 4 finding 3) if lifted, the stray stroke and flat neck
    (Phase 4 finding 7), and Phase 3 finding 3 (blazer length). Carry: per-emotion pose (needs
    `pose.targets`, Phase 5 Task 3, then body keys at emotion frames, which contradicts the
    current face-only rule and needs a design call), anything Task 4's stop rule left, and the
    per-view override share recount.
  - Phase 5 plan errata, as a dated note at the top of that plan: `palette` now requires
    `iris` and `lip`, so `migrate_character.py`'s scaffold must emit them. The legacy
    `face.eyes.iris_color` / `face.mouth.lip_color` move into the palette, and the face block
    must drop them, otherwise the schema rejects it. The new keys `hem_at`, `shade*`, `span`
    and `clip_to` are available to each migration.
  - `next_session_prompt.md`: rewrite for Phase 5, carrying forward its still-valid traps.
  - `CLAUDE.md`: a Phase 4.5 status line under Phase 4.
- [ ] **Step 5: Commit the records, then CHANGELOG.** Run
  superpowers:finishing-a-development-branch. Do not merge without the human's call.
