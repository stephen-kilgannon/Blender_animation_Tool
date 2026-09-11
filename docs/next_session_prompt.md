# Next Session: Pipeline Domain Separation Refactor

## Background

We've been doing visual quality work on the Sasha character and hit a recurring problem:
shoulder "wing" artifacts were caused by `sh_neck` being recalculated independently in
7 locations across `gen_humanoid_template.py` and `costume_pieces.py` — each slightly
differently. Fixing it required touching 7 locations and was only found after deep MCP
inspection of live GP stroke data.

The user identified this as a structural problem: the code conflates body geometry, fill
drawing, outline drawing, and costume logic in monolithic procedural files. This makes
bugs hard to find and fixes expensive to apply.

## Goal

Refactor the character drawing pipeline into three clean domains so that:
- Geometry values (`sh_neck`, `arm_o`, `sh_peak_z`, etc.) are computed once and passed
  everywhere — no local recomputation
- Each domain can be read and tested independently
- Visual output is identical before and after (pure structural refactor)

---

## The Three Domains

### 1. Body Geometry — `pipeline/body/geometry.py`

A `BodyGeometry` dataclass (or named dict) computed **once** from anatomy params.
Holds ALL derived values: landmarks AND shape parameters.

**Source:** `compute_landmarks()` in `gen_humanoid_template.py` lines 119–159, plus the
`sh_neck`/`arm_o` local computations currently duplicated inside:
- `_fill_torso` (gen_humanoid_template.py)
- `_outline_front` (gen_humanoid_template.py)
- `_fill_torso_quarter` (gen_humanoid_template.py)
- field/side body outline (gen_humanoid_template.py)
- `_draw_jacket_body` (costume_pieces.py)
- `draw_blazer` (costume_pieces.py)
- `draw_dress_shirt` (costume_pieces.py)

**Result:** `sh_neck = arm_o * 0.88` becomes a one-line fix in one place.

### 2. Body Drawing — `pipeline/body/template.py`

Functions that accept `BodyGeometry` and call drawing primitives. No geometry logic —
pure `add_polyline_stroke` / `catmull_rom` calls.

**Source:** `_fill_torso`, `_fill_arm`, `_fill_leg`, `_outline_front`, etc. in
`gen_humanoid_template.py`.

### 3. Costume — `pipeline/costume/base.py` + concrete pieces

Abstract `CostumePiece` interface:
```python
class CostumePiece:
    def draw(self, frame, geometry: BodyGeometry) -> None: ...
```
Concrete classes: `BlazerCostume`, `DressShirtCostume`, `TrousersCostume`, etc.
Each receives pre-computed `BodyGeometry` — no local geometry derivation.

**Source:** `draw_blazer`, `draw_dress_shirt`, etc. in `costume_pieces.py`.

---

## Migration Order

1. **Extract `BodyGeometry`** — add derived fields (`sh_neck`, `arm_o`, `sh_peak_z`) to
   `compute_landmarks()` return value; remove all local recomputations from drawing
   functions and replace with references to the passed geometry object.
   Verify: full rebuild produces identical renders.

2. **Thread `BodyGeometry` through drawing functions** — all fill/outline functions in
   `gen_humanoid_template.py` accept it as a parameter.
   Verify: full rebuild produces identical renders.

3. **`CostumePiece` abstract base** — migrate `draw_blazer`, `draw_dress_shirt` etc.
   into classes implementing the common interface.
   Verify: full rebuild produces identical renders.

4. **Unified `BlazerCostume`** (secondary goal) — make the blazer draw jacket body AND
   sleeve fills as one unified piece, removing the separate arm fill in `arm_l`/`arm_r`
   layers for blazer characters. This eliminates the shoulder junction bug at its root.

---

## Constraints

- Do NOT change visual output — renders before and after must be identical.
- The CLI interfaces for `gen_humanoid_template.py`, `assemble_characters.py`, and
  `render_batch.py` must remain unchanged.
- Keep `gen_humanoid_template.py` as the runnable entry point; have it delegate to the
  new modules.
- All tests in `tests/` must continue to pass (`.venv\Scripts\python.exe -m pytest tests/ -v`).

---

## Session Start Checklist

1. Read memory index: `C:\Users\Stephen\.claude\projects\C--Users-Stephen-Documents-DevSecOps-2\memory\MEMORY.md`
2. Read these four files in full:
   - `pipeline/gen_humanoid_template.py`
   - `pipeline/costume_pieces.py`
   - `pipeline/assemble_characters.py`
   - `pipeline/stroke_variants.py`
3. Produce a detailed refactor plan (module structure, what moves where, migration order)
   and get user approval **before writing any code**
4. Implement one step at a time; run a full rebuild + render after each step to confirm
   no visual regression

---

## Key Context

- Template is built at `head_count=5.0` coordinate space
- `assemble_characters.py` line 248 hardcodes `head_count=5.0` for landmark computation
- `stroke_variants.py` `apply_scale_to_gp_object` has `body_top=6.8` hardcoded (line 49)
  — potential bug, worth investigating during refactor
- Wing fix state: `sh_neck = arm_o * 0.88` applied in 7 locations; pipeline files have
  uncommitted changes (see `git status`)
- Current session transcript at:
  `C:\Users\Stephen\.claude\projects\C--Users-Stephen-Documents-DevSecOps-2\a152ce02-2df0-4f9d-aab1-6975774124dc.jsonl`
