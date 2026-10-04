# Phase 4.6 — Shoulders and Collar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove sasha's flat shoulder shelf, the skin outline past the sleeves and the bare long neck, then measure
with a blind before/after checkpoint whether the scored read moved.

**Architecture:** The shelf is structural, not a registry value. The shoulder joints sit at `neck_z`
(`pipeline/draw/skeleton.py:105`), the panel's collar point and shoulder point share that z, so its top edge is
horizontal whatever `shoulder_slope` says (the key only insets the shoulder point), and each sleeve's upper tube starts
there with a flat cap (`pipeline/draw/primitives/sleeve.py:41`). Task 1 adds three capabilities that default to
today's output: a `shoulder_drop_frac` segment, a panel collar point that stays at the neck, and a round cap at a
tube's start (`cap_a`, exposed on the sleeve as `head_cap`). Task 2 measures and turns them on for sasha. Task 3 adds a
band `rise` so the shirt collar stands around the neck. Task 4 is the checkpoint.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest, numpy + Pillow.

**Spec:** `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Decisions for this phase, taken by the
human on 2026-10-04:
- Phase 5's eight migrations wait. Order: this plan, then Phase 5 Task 1 (with a per-role colour check), Task 2,
  Task 3 (trevor), then a human call on the remaining shape items and Tasks 4–10. See the Phase 5 plan's errata of
  2026-10-04 (second note).
- Head count stays at the reference's measured 5.65, not `character_spec.md`'s 6.8. The reference wins for
  proportions; the long-neck read is the shoulder line and the missing collar, not head size.
- Waist and hem flare, the quarter arm gap, the profile chest/back curve and the seat-to-leg step are **out of scope**.
  They are decided after trevor, with two characters' evidence.

## Global Constraints

- **Python:** `../../.venv/Scripts/python.exe -m pytest tests/ -q` from the worktree. Never system Python.
- **Worktree:** `.worktrees/phase-4-6-shoulders-trevor`, branch `phase-4-6-shoulders-trevor`, from local master
  `8bc5876`. Baseline: `build_all.py` 0 Tracebacks, 12 PNGs per character and 18 for sasha; **1712 passed**.
- **SDD workspace:** `.superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/` (git-ignored). Build logs go here.
  The pre-change sasha renders are in `before-sasha/` there; do not overwrite them.
- **Blender exit code is meaningless.** Judge a build by `Traceback` count 0 and the PNGs existing.
- **bpy boundary:** only `pipeline/draw/adapter.py` imports bpy.
- **Code style:** no comments unless the WHY is non-obvious; no docstrings; YAGNI.
- **Gates held after every change:** front IoU ≥ 0.85, side IoU ≥ 0.84, front and side palette ≤ 54.21, front
  shoulder/head within the Tier B tolerance, suite green with 0 xfailed.
- **Per-view override share stays at or below 20/80 (25.0%).** No new `views` filter and no new per-view `pts`.
- **Goldens change only through `scripts/regen_golden.py`.**
- **Iteration log:** `docs/qa/sasha-shoulders-collar.md`, same columns as `docs/qa/sasha-shape-pass.md`
  (`# | Change | front IoU | side IoU | front palette | side palette | notes`), row 0 the baseline.
- **CHANGELOG:** after every commit, `**<short-hash>** - <one sentence>` under `## 2026-10-04 (phase 4.6 shoulders
  and collar)` in `CHANGELOG.md`, committed separately as `docs: log <hash> in CHANGELOG`.
- **Never use bare `git stash`.** Use a WIP commit.

## Review Focus

1. **A character with no drop.** `shoulder_drop_frac` 0 must give byte-identical paths to today for every primitive.
   Task 1 pins this through the goldens, which must not change in Task 1.
2. **A cap name typo** (`"rounded"`) must raise, not silently draw flat. Task 1 validates `cap` and `cap_a`.
3. **A drop larger than the chest.** If `shoulder_drop_frac` puts the shoulder below the chest joint, the skeleton's
   vertical order breaks and the panel folds. Task 1 raises on it.
4. **Skin wider than its sleeve** in any draw-engine look shows as an outline past the sleeve. Task 2 adds a test over
   every sleeve in the wardrobe.
5. **The field look.** It shares the skeleton and the sleeve, so it changes too; it must pass Tier A and its goldens
   are reviewed, not just regenerated.

---

## File Structure

| Path | Change |
|---|---|
| `pipeline/draw/skeleton.py` | `shoulder_drop_frac` lowers `shoulder.L/R`; raise if they fall below `chest` |
| `pipeline/draw/primitives/tube.py` | `cap_a` (round cap at the start); validate `cap` and `cap_a` |
| `pipeline/draw/primitives/sleeve.py` | `head_cap` passed to the upper tube's `cap_a` |
| `pipeline/draw/primitives/panel.py` | the inner edge's top (collar) point sits at the `neck` joint's z |
| `pipeline/draw/primitives/band.py` | `rise` lifts the band's centre |
| `registry/anatomy/humanoid.json` | `segments.shoulder_drop_frac`; `primitive_defaults` for `cap_a`, `head_cap`, `rise` |
| `registry/schemas/*.schema.json` | the new keys |
| `registry/bodyparts/arm.json` | upper arm inside the sleeve, round head |
| `registry/wardrobe/blazer.json`, `shirt_collar.json` | sleeve `head_cap: "round"` |
| `registry/wardrobe/shirt_v.json` | collar band `rise` and `width` |
| `tests/test_draw_skeleton.py`, `tests/test_draw_primitives.py`, `tests/test_draw_invariants.py` | new tests |
| `tests/golden/draw/*.json` | regenerated in Tasks 2 and 3 |
| `docs/qa/sasha-shoulders-collar.md` | iteration log and checkpoint result |

---

### Task 1: Shoulder drop, collar point and round tube start (no visual change)

**Files:**
- Modify: `pipeline/draw/skeleton.py:78-105`
- Modify: `pipeline/draw/primitives/tube.py`
- Modify: `pipeline/draw/primitives/sleeve.py`
- Modify: `pipeline/draw/primitives/panel.py:73-81`
- Modify: `registry/anatomy/humanoid.json`, the anatomy and wardrobe/bodypart schemas under `registry/schemas/`
- Test: `tests/test_draw_skeleton.py`, `tests/test_draw_primitives.py`

**Interfaces:**
- Produces: `anatomy["segments"]["shoulder_drop_frac"]` (float ≥ 0, required); `TubeParams.cap_a: str = "flat"`;
  `SleeveParams.head_cap: str = "flat"`; `TUBE_CAPS = ("flat", "round")` in `tube.py`. The panel's collar point uses
  the `neck` joint's z. With a drop of 0 and both caps flat, every path is byte-identical to today.

- [ ] **Step 1: Write the failing skeleton tests**

Append to `tests/test_draw_skeleton.py` (`_anatomy` is the file's existing helper; if it builds `segments` by hand
rather than loading `humanoid.json`, add `"shoulder_drop_frac": 0.0` to it):

```python
def _with_drop(drop):
    anatomy = _anatomy()
    return {**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": drop}}


def test_shoulder_drop_lowers_only_the_shoulder_joints():
    flat = solve_skeleton(_with_drop(0.0))
    dropped = solve_skeleton(_with_drop(0.04))
    body_h = flat.head_count - flat.head_h
    for side in ("L", "R"):
        assert dropped[f"shoulder.{side}"].pos.z == pytest.approx(
            flat[f"shoulder.{side}"].pos.z - body_h * 0.04)
        assert dropped[f"shoulder.{side}"].pos.x == pytest.approx(flat[f"shoulder.{side}"].pos.x)
    for name in ("neck", "chest", "armpit.L", "elbow.L", "waist"):
        assert dropped[name].pos == flat[name].pos, name


def test_zero_drop_keeps_the_shoulders_at_the_neck():
    s = solve_skeleton(_with_drop(0.0))
    assert s["shoulder.L"].pos.z == pytest.approx(s["neck"].pos.z)


def test_a_drop_below_the_chest_raises():
    with pytest.raises(ValueError, match="shoulder_drop_frac"):
        solve_skeleton(_with_drop(0.20))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_skeleton.py -q`
Expected: the three new tests FAIL (the drop is ignored; nothing raises).

- [ ] **Step 3: Implement the drop**

In `pipeline/draw/skeleton.py`, after `chest_z` is computed:

```python
    shoulder_z = neck_z - body_h * seg["shoulder_drop_frac"]
    if shoulder_z <= chest_z:
        raise ValueError(
            f"shoulder_drop_frac {seg['shoulder_drop_frac']!r} puts the shoulder at or below the chest "
            f"(shoulder z {shoulder_z:.3f}, chest z {chest_z:.3f})"
        )
```

and change the `shoulder.R` entry to `(shoulder_x, 0.0, shoulder_z)`. Add `"shoulder_drop_frac": 0.0` to
`registry/anatomy/humanoid.json`'s `segments`, and to the anatomy schema's `segments` properties and `required` list
(`"type": "number", "minimum": 0`).

- [ ] **Step 4: Run them to verify they pass**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_skeleton.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing primitive tests**

Append to `tests/test_draw_primitives.py`:

```python
class TestTubeStartCap:
    def test_a_round_start_rises_above_the_from_joint(self):
        s = sasha_skeleton()
        flat = tube_emit(s, "front", _upper_arm(cap_a="flat"))[0]
        round_ = tube_emit(s, "front", _upper_arm(cap_a="round"))[0]
        assert projected_bounds(flat, "front")[3] == pytest.approx(s["shoulder.L"].pos.z, abs=0.05)
        assert projected_bounds(round_, "front")[3] > projected_bounds(flat, "front")[3] + 0.03

    def test_a_round_start_is_wellformed_in_every_view(self):
        assert_emits_in_every_view(tube_emit, sasha_skeleton(), _upper_arm(cap_a="round"), "tube")
        for view in VIEWS:
            paths = tube_emit(sasha_skeleton(), view, _upper_arm(cap_a="round"))
            assert_wellformed(paths, "tube")
            assert_no_duplicate_consecutive_points(paths)

    @pytest.mark.parametrize("key", ["cap", "cap_a"])
    def test_an_unknown_cap_raises(self, key):
        with pytest.raises(ValueError, match=key):
            tube_emit(sasha_skeleton(), "front", _upper_arm(**{key: "rounded"}))


class TestSleeveHeadCap:
    def test_a_round_head_rises_above_the_shoulder_joint(self):
        s = sasha_skeleton()
        def top(head_cap):
            paths = sleeve_emit(s, "front", SleeveParams(arm="arm.L", girth_a=0.18, head_cap=head_cap))
            return max(projected_bounds(p, "front")[3] for p in paths if p.closed)
        assert top("round") > top("flat") + 0.02


class TestPanelCollarPoint:
    def test_the_collar_point_stays_at_the_neck_when_the_shoulder_drops(self):
        from pipeline.draw.skeleton import solve_skeleton
        from tests.draw_helpers import sasha_anatomy
        anatomy = sasha_anatomy()
        anatomy = {**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": 0.04}}
        s = solve_skeleton(anatomy)
        left = panel_emit(s, "front", _blazer())[0]
        top = max(project(p, "front")[1] for p in left.points)
        assert top == pytest.approx(s["neck"].pos.z, abs=0.02)
        shoulder_u = half_extent(s["shoulder.L"].girth, "front") * (1.0 - _blazer().shoulder_slope)
        above = [abs(project(p, "front")[0]) for p in left.points
                 if project(p, "front")[1] > s["shoulder.L"].pos.z + 0.02]
        assert above and max(above) < shoulder_u
```

`sasha_anatomy` is the resolved anatomy that `sasha_skeleton()` solves; if `tests/draw_helpers.py` has no such
function, add it by extracting the anatomy dict that `sasha_skeleton()` already builds, and make `sasha_skeleton()`
call it.

- [ ] **Step 6: Run them to verify they fail**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -q -k "StartCap or HeadCap or CollarPoint"`
Expected: FAIL (`cap_a` and `head_cap` are unknown fields; the collar point follows the shoulder).

- [ ] **Step 7: Implement `cap_a` and cap validation in `tube.py`**

```python
TUBE_CAPS = ("flat", "round")
```

Add `cap_a: str = "flat"` after `cap` in `TubeParams`. At the top of `emit`:

```python
    for key in ("cap", "cap_a"):
        if getattr(params, key) not in TUBE_CAPS:
            raise ValueError(f"tube {key} must be one of {list(TUBE_CAPS)}, got {getattr(params, key)!r}")
```

Build the points so the start cap closes the loop from the far side back to the near side:

```python
    points = list(left)
    if params.cap == "round":
        points.extend(_cap_arc(b.pos, _axis_dir(a.pos, b.pos), right, hb))
    points.extend(reversed(far))
    if params.cap_a == "round":
        start = lerp_vec(a.pos, b.pos, t0)
        points.extend(_cap_arc(start, _axis_dir(b.pos, a.pos),
                               Vec3(-right.x, -right.y, -right.z), ha))
```

The negated `right` makes the arc run from the far edge (+h) to the near edge (−h), the order the closed loop needs.

- [ ] **Step 8: Implement `head_cap` in `sleeve.py`**

Add `head_cap: str = "flat"` to `SleeveParams` and pass `cap_a=params.head_cap` to the upper tube's `TubeParams`.

- [ ] **Step 9: Put the panel's collar point at the neck**

In `panel.py`'s `_edges`, replace the inner edge's top entry:

```python
    neck = skeleton["neck"]
    collar = Joint(name="collar", pos=Vec3(shoulder.pos.x, shoulder.pos.y, neck.pos.z),
                   girth=shoulder.girth, parent=None)

    inner_uv = [
        (half_extent(hip.girth, view) * params.open_front, hip),
        (half_extent(chest.girth, view) * params.open_front, chest),
        (half_extent(shoulder.girth, view) * params.open_front * 0.30, collar),
    ]
```

Only the collar's y and z are read (`_chain` takes u from the first element), so with a zero drop this is
byte-identical. Add a comment line above `collar` only if the reviewer finds the WHY unclear: the top edge runs from
the collar at the neck down to the dropped shoulder point, which is what gives the shoulder line its slope.

- [ ] **Step 10: Register the new keys**

Add `"cap_a": "flat"` to `primitive_defaults.tube` and `"head_cap": "flat"` to `primitive_defaults.sleeve` in
`registry/anatomy/humanoid.json`, and both keys (enum `["flat", "round"]`) to the schemas that validate tube and
sleeve parts (`grep -l '"cap"' registry/schemas/*.json` finds them).

- [ ] **Step 11: Run the full suite; the goldens must not change**

Run: `../../.venv/Scripts/python.exe -m pytest tests/ -q`
Expected: 1712 + the new tests pass, 0 failed, 0 xfailed. Then run
`../../.venv/Scripts/python.exe scripts/regen_golden.py` and `git status --short tests/golden` must print nothing.
If any golden changed, a default is not neutral: fix it, do not commit the golden.

- [ ] **Step 12: Commit, then log**

```bash
git add pipeline/draw registry/anatomy/humanoid.json registry/schemas tests
git commit -m "feat: shoulder_drop_frac, tube cap_a and a panel collar point at the neck

The shoulder joints sat at neck_z and the panel's collar and shoulder points shared
that z, so shoulder_slope only inset the top edge and the sleeve's flat cap drew a
shelf. All three default to today's output; goldens unchanged."
```

Add the CHANGELOG line and commit it.

---

### Task 2: Measure and slope sasha's shoulders, and keep the skin inside the sleeve

**Files:**
- Modify: `registry/anatomy/humanoid.json` (`shoulder_drop_frac`)
- Modify: `registry/bodyparts/arm.json`, `registry/wardrobe/blazer.json`, `registry/wardrobe/shirt_collar.json`
- Modify: `tests/test_draw_invariants.py`
- Create: `docs/qa/sasha-shoulders-collar.md`
- Regenerate: `tests/golden/draw/*.json`

**Interfaces:**
- Consumes: Task 1's `shoulder_drop_frac`, `cap_a`, `head_cap`.
- Produces: sasha's measured drop in `humanoid.json` (Phase 5 Task 2 decides whether it is shared or sasha's own;
  see the Phase 5 errata).

- [ ] **Step 1: Write the failing skin-inside-sleeve test**

Append to `tests/test_draw_invariants.py`:

```python
def _sleeve_parts():
    import glob, json, os
    out = []
    for path in sorted(glob.glob(os.path.join("registry", "wardrobe", "*.json"))):
        with open(path, encoding="utf-8") as f:
            piece = json.load(f)
        out += [(piece["piece"], p) for p in piece["parts"] if p["prim"] == "sleeve"]
    return out


@pytest.mark.parametrize("piece,part", _sleeve_parts(), ids=lambda v: v if isinstance(v, str) else "")
@pytest.mark.parametrize("view", ["front", "quarter"])
def test_the_skin_upper_arm_stays_inside_every_sleeve(piece, part, view):
    import json
    from pipeline.draw.primitives import build_params
    from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
    from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
    from tests.draw_helpers import prim_defaults, projected_bounds, sasha_skeleton

    s = sasha_skeleton()
    with open("registry/bodyparts/arm.json", encoding="utf-8") as f:
        upper = next(p for p in json.load(f)["parts"] if p.get("id") == "upper")
    skin_part = {**upper, "from": "shoulder.L", "to": "elbow.L"}
    skin = tube_emit(s, view, build_params(TubeParams, skin_part, prim_defaults("tube")))[0]
    sleeve_part = {**part, "arm": "arm.L"}
    sleeve = sleeve_emit(s, view, build_params(SleeveParams, sleeve_part, prim_defaults("sleeve")))[0]
    su0, su1, _, sv1 = projected_bounds(skin, view)
    lu0, lu1, _, lv1 = projected_bounds(sleeve, view)
    assert su0 >= lu0 - 0.005 and su1 <= lu1 + 0.005, (piece, view, (su0, su1), (lu0, lu1))
    assert sv1 <= lv1 + 0.005, (piece, view, sv1, lv1)
```

If `build_params` needs the part's `mat` translated to `role`, follow how `emit_part` in
`pipeline/draw/primitives/__init__.py` does it, and call that instead of re-implementing it.

- [ ] **Step 2: Run it to verify it fails**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py -q -k skin_upper_arm`
Expected: FAIL for `blazer` and `shirt_collar`. The skin's `girth_a` is 0.22 against the sleeves' 0.18, which is the
scorer's "skin-brown outline past both front sleeves".

- [ ] **Step 3: Measure the shoulder drop from `characters/sasha/front.jpeg`**

Write `.superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/measure_shoulder.py` (scratch, not committed):

```python
import numpy as np
from pipeline.qa.reference_metrics import load_mask, normalise_height

mask = normalise_height(load_mask("characters/sasha/front.jpeg"))
head_px = 512 / 6.0
widths = mask.sum(axis=1)
chin = int(np.argmin(widths[int(512 * 0.10):int(512 * 0.30)]) + 512 * 0.10)
neck_rows = [r for r in range(chin, chin + int(head_px)) if widths[r] < 0.5 * head_px]
neck_base = neck_rows[-1] if neck_rows else chin
window = widths[neck_base:neck_base + int(0.6 * head_px)]
tip = neck_base + int(np.argmax(window >= 0.97 * window.max()))
drop_head = (tip - neck_base) / head_px
print(f"chin {chin} neck_base {neck_base} tip {tip} drop {drop_head:.3f} head "
      f"-> shoulder_drop_frac {drop_head / 5.0:.4f}")
```

Run it with the venv from the worktree root. Record the rows and the result in the log's measurement section. Expect
0.15–0.30 head (frac 0.03–0.06). If the result is outside that range, view the mask rows around `neck_base` and
`tip` and fix the method before using the number; record what was wrong.

- [ ] **Step 4: Turn the shoulders on**

- `humanoid.json`: `"shoulder_drop_frac"` = the measured value.
- `blazer.json` and `shirt_collar.json` sleeves: `"head_cap": "round"`.
- `arm.json` upper: `"cap_a": "round"`, and `girth_a` and `taper` no wider than the sleeves (start at
  `girth_a` 0.17, `taper` 0.90).

Run Step 1's test until it passes, then rebuild sasha (assemble + render, the CLAUDE.md fast-rebuild commands, logs
into the SDD workspace), and run Tier A/B:

```powershell
../../.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py -q
```

Log row 1 with the four numbers, and view `renders/sasha/turnaround_office_front.png`, `_quarter.png` and `_side.png`
against `before-sasha/` and the references. Note in the row whether the shelf is gone and the shoulder line slopes
from the collar to the sleeve head.

- [ ] **Step 5: Iterate, at most four rows**

Tune only `shoulder_drop_frac`, the panel `shoulder_slope` in `blazer.json` and `shirt_v.json`, and the arm/sleeve
`girth_a`. Stop at the first row where the shoulder line slopes in front and quarter, no skin shows past a sleeve and
every gate holds, or after four rows, whichever is first. If four rows end with a gate failing, revert to the best
passing row and record the limit in the log. Do not add a per-view override.

- [ ] **Step 6: Regenerate and review the goldens**

Run `../../.venv/Scripts/python.exe scripts/regen_golden.py`. In `git diff --stat tests/golden`, expect the body,
garment and look goldens for both sasha looks to change; the face and emotion goldens change only if the face anchors
read a moved joint (they should not: the head and neck do not move). If an emotion golden changes, find out why
before committing.

- [ ] **Step 7: Full suite, commit, log**

Run: `../../.venv/Scripts/python.exe -m pytest tests/ -q` — all pass, 0 xfailed.

```bash
git add registry tests docs/qa/sasha-shoulders-collar.md
git commit -m "feat: sasha's shoulders slope from the collar to a round sleeve head

shoulder_drop_frac measured from front.jpeg; the skin upper arm now sits inside
every sleeve, which removes the outline past the front sleeves."
```

Add the CHANGELOG line and commit it.

---

### Task 3: A shirt collar that stands around the neck

**Files:**
- Modify: `pipeline/draw/primitives/band.py`
- Modify: `registry/anatomy/humanoid.json` (`primitive_defaults.band.rise`), the schema that validates band parts
- Modify: `registry/wardrobe/shirt_v.json`
- Test: `tests/test_draw_primitives.py`
- Regenerate: `tests/golden/draw/*.json`

**Interfaces:**
- Produces: `BandParams.rise: float = 0.0`, in head units, added to the band's centre z.

- [ ] **Step 1: Write the failing test**

```python
class TestBandRise:
    def test_rise_lifts_every_point_by_exactly_rise(self):
        s = sasha_skeleton()
        base = band_emit(s, "front", BandParams(at="neck", width=0.1))[0]
        lifted = band_emit(s, "front", BandParams(at="neck", width=0.1, rise=0.07))[0]
        for p, q in zip(base.points, lifted.points):
            assert (q.x, q.y) == pytest.approx((p.x, p.y))
            assert q.z == pytest.approx(p.z + 0.07)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `../../.venv/Scripts/python.exe -m pytest tests/test_draw_primitives.py -q -k BandRise`
Expected: FAIL (`rise` is an unknown field).

- [ ] **Step 3: Implement**

Add `rise: float = 0.0` to `BandParams`, and in `emit`:

```python
    centre_z = joint.pos.z + params.rise
    top = centre_z + params.width * 0.5
    bottom = centre_z - params.width * 0.5
```

Add `"rise": 0.0` to `primitive_defaults.band` and `rise` (number) to the band schema. Run the suite and
`regen_golden.py`: no golden may change.

- [ ] **Step 4: Measure the collar from `front.jpeg`**

With the same mask method as Task 2 Step 3 on the RGB image, find the first row below the chin where shirt-coloured
pixels (within 40 of sasha's `palette.shirt`) appear beside the neck, and the row where the collar meets the lapels
at its lowest point. Convert both to head units below the chin and record them. The band's top at its sides must
reach the first row; its centre sag (`wrap`) should leave neck skin showing in the V, as the reference does.

- [ ] **Step 5: Tune `shirt_v.json`'s band, at most four rows**

Tune `width`, `rise` and `wrap` only. Log each row (four numbers and a note), view the front and quarter crops
against `before-sasha/` and the reference, and stop at the first row where the collar wraps the base of the neck in
front and quarter, the visible neck is no longer a bare column above the shirt, and every gate holds, or after four
rows. The field look's `shirt_collar.json` band is **not** tuned here: it has no office collar in its reference, and
the field look is out of scope beyond keeping its gates.

Collar leaves (the points that lie over the lapels) are out of scope. If the stand alone does not read as a collar,
record that as a finding; do not add a per-view part.

- [ ] **Step 6: Regenerate goldens, full suite, commit, log**

```bash
../../.venv/Scripts/python.exe scripts/regen_golden.py
../../.venv/Scripts/python.exe -m pytest tests/ -q
git add pipeline/draw/primitives/band.py registry tests docs/qa/sasha-shoulders-collar.md
git commit -m "feat: band rise; sasha's shirt collar stands around the base of the neck"
```

Add the CHANGELOG line and commit it.

---

### Task 4: Blind before/after checkpoint, and the record

**Files:**
- Modify: `docs/qa/sasha-shoulders-collar.md`, `docs/qa/derived-views-decision.md`,
  `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`, `CLAUDE.md`, `docs/next_session_prompt.md`

- [ ] **Step 1: Clean full build**

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
../../.venv/Scripts/python.exe -u pipeline/build_all.py *> .superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/build-final.log
```

Expected: 0 `Traceback`, 12 PNGs per character, 18 for sasha. Then the full suite, all passing.

- [ ] **Step 2: Build the blind pairs**

In `.superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/blind/`, for each of the six office images
(`turnaround_office_{front,side,quarter}.png`, `silhouette_office_{front,side,quarter}.png`), copy the before and after
files as `<image>_A.png` and `<image>_B.png`, assigning before/after to A/B with
`random.Random(20261004).shuffle`. Write the key to `.superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/blind-key.json`,
**outside** `blind/`. Also copy the 18 after renders into `blind/current/`.

- [ ] **Step 3: Dispatch three independent scorers**

Three fresh `general-purpose` subagents (model `opus`), dispatched in parallel. Each gets only:
- the paths under `blind/` and `characters/sasha/{front,side,expressions}.jpeg`, `character_spec.md`;
- CLAUDE.md's "Visual Analysis Checklist" section, pasted in;
- the instructions: for each A/B pair, say which is closer to the reference and why, in one line; then score the 18
  images in `blind/current/` 0–10 per the checklist, with per-view silhouette and turnaround scores, and the
  category averages.

They must not be told which of A/B is new, what changed, or be given the iteration logs, the ledger or this plan.
Save each reply as `scorer-1.md` … `scorer-3.md` in the SDD workspace.

- [ ] **Step 4: Apply the checkpoint rule**

Unblind with the key. The checkpoint **passes** if both hold:
- for `turnaround_office_front`, at least two of the three scorers prefer the after image;
- the mean front silhouette is ≥ 7.0, **or** the mean front turnaround is ≥ 6.25 (Phase 4.5: 6.0 and 5.5).

Record the per-scorer and mean scores beside Phase 4.5's in the log, with the pairwise votes for all six pairs.
The result does not block Phase 5 Tasks 1–3, which run either way (the human's order). It is evidence for the call
after trevor: whether the remaining shape items (waist and flare, quarter arm gap, profile curve and seat step) are
worth doing, or whether this primitive set has a ceiling below 7 that needs a new outline primitive instead.

- [ ] **Step 5: GUI check over MCP**

Before opening, check `bpy.data.is_dirty` in the live session and save a copy if it is dirty. Open the worktree's
`characters/sasha/sasha.blend` read-only: 11 layers in canonical order, 16 materials, face keys at frames 1–6, 10, 20,
31, 40 and 50, body keys at 1, 10, 20, 31, 40 and 50. Screenshot the front frame into the SDD workspace.

- [ ] **Step 6: Record**

- `docs/qa/sasha-shoulders-collar.md`: the checkpoint table and the verdict, stated plainly.
- `docs/qa/derived-views-decision.md`: a "Phase 4.6 re-score" section with the three views.
- Overview tracker: a Phase 4.6 row in the phase table and a `## Phase 4.6 findings carried forward` section.
- `CLAUDE.md`: a Phase 4.6 line under Phase Status with the numbers.
- `docs/next_session_prompt.md`: rewrite for Phase 5 Task 1, with the amended order.

```bash
git add docs CLAUDE.md
git commit -m "docs: record the Phase 4.6 checkpoint and hand off to Phase 5 Task 1"
```

Add the CHANGELOG line and commit it.
