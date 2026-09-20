# Primitive Draw Engine — Design

**Date:** 2026-09-19
**Status:** Approved for planning
**Supersedes:** the `gen_humanoid_template.py` + `costume_pieces.py` drawing model

---

## 1. Problem

Generated character renders are far below the reference art in `characters/<name>/`.
Measured against `characters/sasha/front.jpeg`, the current
`renders/sasha/turnaround_office_front.png` scores roughly 2/10: shoulders render as a
flat horizontal bar, arms and legs as uniform tubes, hands as stubs, shoes as wedges.
Every line carries the same heavy weight. The blazer is one closed blob with two gorge
ticks. `renders/sasha/emotion_angry.png` draws the chin contour over the jaw and gives
brows longer and heavier than the eyes are wide.

Separately, the tool is meant to build characters generically from registry data, with
every object that composes a character passed as parameters. It does not. The body — the
single largest determinant of silhouette quality — is 1282 lines of hardcoded,
Sasha-tuned Python.

These are the same problem. The parts of the pipeline that are not registry-driven are the
parts that look worst.

## 2. Goals

1. Reach **on-model flat-shade** fidelity against the reference art: correct construction
   (notch lapels, collar stands, sleeve seams, five-finger hands, heel blocks), correct
   proportions, a three-tier line-weight hierarchy, and base + shadow + highlight colour
   blocking. Painterly texture (leather sheen, denim wash, stubble grain, gradient AO) is
   explicitly **out of scope**.
2. Make character composition **fully registry-driven**. Adding a character, a costume
   piece, or a body part is a JSON change. Only adding a new *shape primitive* is Python.
3. Keep every character **mechanically identical**: same layer stack, same joint names,
   same emotion frame numbers, same material role contract — so rigging, animation and
   scene assembly bind to a stable interface regardless of how a character looks.
4. **Remove technical debt as the work proceeds.** No phase completes while leaving a
   shim, a dead branch, a duplicated source of truth, or a skipped test behind.

## 3. Non-goals

- Painterly or textured shading; GP gradient and texture fill materials are not used.
- Arbitrary camera angles. The engine is designed so they become possible later, but only
  front, side and quarter are delivered.
- Rig, animation or scene-assembly changes beyond keeping their interface stable.
- Re-authoring the reference art or changing character designs.

---

## 4. Current state — findings

### 4.1 Live bugs

Defects in the current shipping path, not merely design weaknesses. Each is listed with the
invariant that will prevent its return (§9).

| # | Bug | Location |
|---|---|---|
| 1 | **Every costume piece draws into the `torso` layer.** `layers_dict["color"] = layers_dict.get("torso")` combined with `StrokeSpec.layer` defaulting to `"color"`, which all 37 piece functions use. Z-order and per-layer shading are destroyed by construction | `assemble_characters.py:337` |
| 2 | **Costumes are drawn in the front view only** (`if view == "front"`). Side and quarter receive no registry costume at all | `assemble_characters.py:343` |
| 3 | **The registry `head_count` is discarded for costume placement.** `compute_landmarks({**anatomy, "head_count": 5.0})` hardcodes 5.0 while `sasha.json` declares 6.0, so garments are placed against a body a head shorter than the one that renders | `assemble_characters.py:318` |
| 4 | **The hair-reorder block is a no-op.** It looks for layers `fill.hair` and `face.base`; the canonical stack defines `hair` and `face`. Every iteration hits `continue` | `assemble_characters.py:345-358` |
| 5 | **Material lookup silently falls back to slot 0** on a name miss and prints a warning, so wrong colours render as success | `gp_utils.py` `GpAdapter._get_mat_idx` |
| 6 | **Taper envelope is symmetric `4t(1-t)`**, peaking mid-stroke. On `cyclic=True` it pinches the loop shut at the seam, visible as nicks in the current turnaround | `gp_utils.py` `add_curve_stroke` |

Bugs 1-3 account for a large share of the visual gap on their own.

### 4.2 Architectural problems

- **The body is not registry-driven.** `gen_humanoid_template.py` is 1282 lines with ~60
  separate `_fill_*` / `_outline_*` functions written independently per view.
- **Two competing costume systems** live in `costume_pieces.py`: a legacy hardcoded
  `draw_office_*` / `draw_field_*` path (lines 23-505) and the `StrokeSpec` +
  `DRAW_REGISTRY` path. Only the latter is live.
- **`compute_landmarks` returns 2D.** A flat dict of `(x, z)` tuples with ~15 denormalised
  width scalars (`arm_cx_armpit`, `sh_peak_z_side`) that exist purely to work around the
  absence of a depth axis. A side or quarter view cannot be derived from it, which is why
  60 per-view functions exist.
- **`head_count` is not proportional.** All nine characters are built from one 5-head
  template and scaled in Z afterwards, producing elongated limbs rather than different
  builds.
- **No line-weight system.** `draw_blazer` uses width 16, `draw_shirt_v` uses 1, the body
  uses others. Arbitrary per-function numbers.
- **Four sources of colour truth** with no written precedence: the global
  `registry/materials.json` table (which gives all nine characters the same navy suit),
  the `PALETTE_COLORS` dict in `character_library.py:60`, `looks.<variant>.colors`, and a
  top-level `colors` block used by 2 of 9 characters.
- **Layer model conflict.** The code defines 16 layers named after body parts; the
  `gp-material-setup` skill documents a 5-layer canonical architecture. The body-part
  naming is why bug 1 had to exist — there was no layer meaning "a garment".

### 4.3 Registry insufficiency

Character files range from **52 lines (steve) to 215 (sasha)**. Validation is
enum-membership only, with no numeric ranges and no required visual fields, across *three*
vocabularies: `_validate_humanoid_new`, `_validate_humanoid_legacy`, and a `gen` block used
by 2 of 9 characters. The `emotions` block appears in **exactly one of nine files**; the
other eight silently inherit hardcoded `_EMOTION_SPECS` from Python, which is why their
expressions are interchangeable.

What the reference art shows and the schema cannot express:

| Reference feature | Expressible today |
|---|---|
| Jaw shape, cheekbone height/width, chin width, forehead | No — only `jaw_taper`, `face_width` |
| Eye shape, spacing, tilt, lid cover, crease, lash weight | No — only `iris_color` |
| Brow thickness, shape, length, inner drop | Partial — `brow_arch`, `brow_weight` |
| Nose shape, length, bridge, nostril flare | No |
| Mouth width, lip fullness, corner turn, philtrum | No — only `lip_color` |
| Stubble, nasolabial lines, under-eye | No |
| Hair parting, fringe sweep, layered strands, underside | No — a cap plus one highlight polyline |
| Fingers, knuckles, thumb position | No — `preset: "open_relaxed"` only |
| Hands-on-hips pose (trevor) | No — scalar leans only, no joint targets |
| Body depth (required for side/quarter) | No — every width is a single number |
| Boot laces, cargo pockets, zip pulls, belt buckles | No primitive vocabulary |
| Line colour, weight ratios, shadow shift | No — hardcoded in Python |

### 4.4 Inventory of debt for removal

| Item | Size | Notes |
|---|---|---|
| Legacy `draw_office_*` / `draw_field_*` path | ~480 lines | `costume_pieces.py:23-505`, dead except via `gen_costume_library.py` |
| `gen_humanoid_template.py` | 1282 lines | Dead once all 9 migrate |
| `uv_tools.py`, `greebling.py`, `boolean_tools.py`, `modeling_operators.py` | 4 modules | Mesh-era leftovers from before the Grease Pencil pivot; reachable only via repo-root `__init__.py`, untouched by any GP code path |
| `tests/test_uv_tools.py`, `test_greebling.py`, `test_boolean_tools.py`, `test_modeling_operators.py` | 4 files | Cover only the above |
| `pipeline/test_headless_fill.py` | 71 lines | A test file shipped inside the extension package, referenced by nothing |
| Six `pipeline/*.py` shims | ~55 lines | `sys.path.insert` + `from ... import *` re-exports of DDD modules; exist only because CLAUDE.md build commands point at pre-refactor paths |
| `pytest_output.txt`, `test_output.log`, `test_output.txt` | 3 files | Build output committed to git |
| `registry/materials.json`, `PALETTE_COLORS` | — | Two of the four colour sources |

---

## 5. Architecture

A new package `pipeline/draw/`. Five modules; only the adapter imports `bpy`.

```
registry JSON  ->  Skeleton  ->  Engine  ->  Primitives  ->  Compositor  ->  GpAdapter
 (character +      (3D joints,   (resolves   (emit paths     (layer, weight,   (bpy)
  wardrobe +        girths)       parts)      in 3D)          z-order, role)
  anatomy)
```

### 5.1 `skeleton.py`

Replaces `compute_landmarks`. Builds a **3D joint tree**:

```python
Joint(name="elbow.L", pos=Vec3(x, y, z), girth=Girth(w, d), parent="shoulder.L")
```

Every joint carries a position and a cross-section. The depth term is what makes side and
quarter views derivable rather than hand-drawn. `head_count` and `girths` are **inputs to
the solver**, not a post-hoc scale: a 7.5-head trevor and a 6-head sasha are solved as
different skeletons, so there is no scaling step left to desynchronise.

### 5.2 `primitives/`

Eight pure functions, `(skeleton, view, params) -> list[Path]`. No `bpy`. They know nothing
about blazers or trousers.

| Primitive | Params | Emits |
|---|---|---|
| `tube` | `from`, `to`, `girth_a`, `girth_b`, `taper`, `cap` | Tapered volume between two joints. Front: both silhouette edges. Side: near edge only. Quarter: foreshortened, depth-sorted |
| `panel` | `from`, `to`, `open_front`, `hem_flare`, `waist_suppression`, `shoulder_slope` | Closed garment body over the torso with a front opening revealing layers beneath |
| `sleeve` | `arm`, `taper`, `cuff`, `shoulder_seam`, `break_at` | `tube` plus shoulder seam arc and cuff break |
| `band` | `at`, `width`, `wrap` | Closed ring around a joint: belt, cuff, collar stand, boot top |
| `patch` | `anchor`, `kind` (`welt`/`flap`/`cargo`/`zip`), `w`, `h` | Applied bounded shape with outline and optional flap line |
| `notch` | `anchor`, `width`, `gorge_z`, `peak`, `roll` | Mirrored lapel or collar-point pair with gorge notch |
| `seam` | `path_of`, `offset`, `dash` | Open detail line following another primitive surface |
| `blob` | `anchor`, `pts`, `scale` | Free closed form from landmark-relative control points |

`blob` is the only primitive taking literal coordinates. It is the deliberate escape hatch
for organic forms (hair, hands, shoes, props) where a parametric description would be worse
than the points.

### 5.3 `engine.py`

Reads character JSON, resolves `looks.<variant>.pieces` against wardrobe definitions, calls
primitives, returns a flat `list[StrokeSpec]`. Pure Python.

### 5.4 `compositor.py`

Assigns each spec its layer, line-weight class and z-order, and resolves material roles
against the character palette. **Raises on an unresolved role** rather than falling back
(fixes bug 5).

### 5.5 Adapter

The existing `GpAdapter`, corrected: hard error on material miss, directional taper, and
`cyclic=True` forces `taper=0` (fixes bugs 5 and 6).

---

## 6. Registry design

### 6.1 Layering — mechanical vs. identity

Shared **mechanical** data lives in archetype files; **visual identity** lives in the
character file.

```
registry/anatomy/<archetype>.json    segment fractions, girth defaults, style,
                                     emotion deltas, primitive defaults
registry/wardrobe/<piece>.json       garments as primitive stacks
registry/bodyparts/<part>.json       head, neck, torso, arm, hand, leg, foot
registry/characters/<name>.json      identity + overrides  (~250 lines)
```

This departs from the CLAUDE.md convention that each character file is fully
self-contained. **CLAUDE.md must be updated in the same phase** — stale documentation is
debt. The spirit of the convention is preserved: a character's *look* still lives entirely
in its own file. Only constants identical across all nine are shared.

Resolution order is single and documented: `anatomy/<archetype>.json` provides defaults,
the character file overrides key by key, and no other source contributes.

### 6.2 Schema extensions

Seven blocks, taking a character file from ~215 to ~250 lines with the shared portion
factored out.

**`anatomy.girths`** — each joint gets `[width, depth]`. Without the depth term, view-aware
primitives cannot work.

**`face`** — expands from 5 keys to `proportions`, `eyes`, `brows`, `nose`, `mouth`,
`ears`, `detail`. The largest single quality lever, since emotion renders fail here.

**`hair`** — becomes a part list (`mass`, `fringe`, `strand`, `shadow`, `highlight`) built
from the same primitives as everything else, replacing the cap-plus-polyline model.

**`hands`** — `finger_spread`, `curl`, `thumb`, per-finger override.

**`pose`** — gains `targets`, mapping a joint to an anchor plus offset, so a hands-on-hips
pose becomes data.

**`emotions`** — **required for all nine**, generated from a documented default so no
character silently inherits Python constants.

**`style`** — line colour, the four weight ratios, base radius, shadow and highlight shift.
Removes the last rendering constants from Python.

### 6.3 Example — wardrobe piece

```json
{
  "piece": "blazer",
  "parts": [
    {"prim": "panel",  "anchor": "torso",  "from": "shoulder", "to": "hip",
     "open_front": 0.34, "hem_flare": 0.06, "mat": "suit", "weight": "contour"},
    {"prim": "sleeve", "anchor": "arm.L",  "taper": 0.82, "cuff": 0.04,
     "mat": "suit", "weight": "contour"},
    {"prim": "notch",  "anchor": "chest",  "width": 0.14, "gorge_z": 0.12,
     "mat": "suit", "weight": "edge"},
    {"prim": "patch",  "anchor": "hip.L",  "kind": "welt", "w": 0.18,
     "mat": "suit", "weight": "detail"}
  ]
}
```

### 6.4 Validation

A JSON Schema per registry file type, enforced in tests and at build time. `jsonschema`
becomes a **venv-only development dependency** — validation runs outside Blender, so
`blender_manifest.toml` and `wheels/` are unchanged. The three existing validation
vocabularies collapse into one.

---

## 7. Line weight and materials

### 7.1 Line-weight hierarchy

Four named classes resolved centrally in the compositor. **No draw code writes a raw
number.**

| Class | Relative weight | Taper | Used for |
|---|---|---|---|
| `silhouette` | 1.00 | none | Outer contour of the whole figure |
| `contour` | 0.62 | none | Garment and body-part outer edges |
| `edge` | 0.40 | light | Lapel, collar, cuff, pocket-flap boundaries |
| `detail` | 0.24 | directional | Seams, creases, buttons, stitching, folds |

Weights are a fraction of a base radius derived from figure height, so they hold at any
`head_count` and any render resolution.

### 7.2 Material roles

`registry/materials.json` and `PALETTE_COLORS` are deleted. Primitives reference **roles**,
never material names:

```
skin  skin.shadow  skin.hi
hair  hair.shadow  hair.hi
suit  suit.shadow      shirt  shirt.shadow
accent  glow
line  line.warm
```

Each character carries one `palette` block mapping role to hex. The compositor builds
concrete GP materials per character, deriving `.shadow` and `.hi` by a registry-controlled
shift rather than a hardcoded `darken()`.

Two details taken from the reference art: the line colour is a **warm near-black, not
`#000000`**, and `line.warm` gives skin a lighter, warmer contour than garments.

---

## 8. Body and face

### 8.1 Body parts

Moved into `registry/bodyparts/` as primitive stacks on the same footing as garments.

| Part | Primitives | Fixes |
|---|---|---|
| `head` | `blob` (cranium-cheek-jaw-chin) + `seam` (cheekbone) | No skull contour exists today |
| `neck` | `tube` + `seam` (sternocleidomastoid) | Currently a bare rectangle |
| `torso` | `tube` + `seam` (clavicle, sternum) | Currently a flat horizontal shoulder bar |
| `arm` | `tube` x2 (upper, fore) + `seam` (elbow) | Currently one uniform tube |
| `hand` | `blob` (palm) + `blob` x5 (fingers) + `seam` (knuckles) | Currently a stub |
| `leg` | `tube` x2 (thigh, shin) + `seam` (knee) | Currently one uniform tube |
| `foot` | `blob` (last) + `band` (sole) + `blob` (heel) | Currently a wedge |

### 8.2 Face feature rig

The broken angry render is a structural failure: the jaw contour is redrawn per emotion and
lands over the head silhouette, brows are longer and heavier than the eyes are wide, and
eyes are drawn from a fixed almond unrelated to face proportions.

Nine features, each a primitive stack anchored to landmarks derived from
`face.proportions`:

```
jaw   brow.L  brow.R   eye.L  eye.R   nose   mouth   ear.L  ear.R
```

**An emotion is a transform set over those anchors** — translate, rotate, scale per
feature, plus a mouth-shape selection. It never re-emits geometry:

```json
"Angry": {
  "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08},
  "brow.R": {"mirror": "brow.L"},
  "eye.L":  {"lid_cover": 0.38, "squint": 0.22},
  "mouth":  {"shape": "grimace", "corner_turn": -0.3, "openness": 0.55}
}
```

Consequences: the jaw cannot be drawn over the head because only the `head` primitive emits
it; every character gets all six emotions with identical structure; emotions become tunable
data rather than Python constants.

### 8.3 Layer stack

The 16 body-part-named layers and the skill 5-layer architecture are both replaced by a
**depth-ordered compositing stack**, where a stroke layer is a function of its role and
depth, not which body part it belongs to:

```
back_hair -> body_base -> body_shadow -> garment_base -> garment_shadow
-> garment_detail -> face_base -> face_features -> front_hair -> line -> fx
```

Eleven layers, fixed for every character and archetype. Bots use the same stack with
`body_*` reading as chassis. This is the interface rigging and animation bind against. The
`gp-material-setup` skill document is reconciled to match, so a third description does not
remain in circulation.

---

## 9. Quality gate

Three tiers, cheapest first, each blocking.

### Tier A — structural invariants (pure Python, runs every commit)

Encodes "mechanically the same" and prevents the §4.1 bugs from returning:

- All nine characters produce the identical 11-layer stack, same names, same order
- All six emotion frames exist at the same frame numbers for every character
- Every material role resolves; no fallback path exists (bug 5)
- No `cyclic=True` stroke carries `taper > 0` (bug 6)
- No stroke falls below the per-part minimum point count
- Costume strokes land in garment layers, never `torso` (bug 1)
- All three views emit costume geometry (bug 2)
- Costume placement uses the character own skeleton (bug 3)

### Tier B — reference metrics (numpy + Pillow, already in the venv and in `wheels/`)

For characters with reference art:

- **Silhouette IoU** against `characters/<name>/front.jpeg`, height-normalised, background
  keyed off the flat grey
- **Proportion ratios** — head count, shoulder/head, waist/shoulder, inseam/height —
  within tolerance of the pixel-measured reference
- **Palette distance** — rendered fill colours vs. reference sampled colours

**Thresholds are not set in this document.** Phase 2 measures the current output as a
baseline and measures a deliberately good result, and thresholds are derived from that
evidence. A number invented now would either pass everything or block forever.

### Tier C — perceptual scoring

`view_image` scoring per CLAUDE.md: 0-10 per category, silhouette / turnaround / emotion
>= 7.0, technical >= 8.0. Tiers A and B exist so Tier C is spent only on art judgement.

### Debt ratchet

Three tests making the Phase 0 cleanup permanent:

- No module under `pipeline/` contains `sys.path.insert`
- No module under `pipeline/` uses a star import
- No module under `pipeline/` is unreachable from the extension entry point or build
  scripts

---

## 10. Test strategy

| Layer | Approach |
|---|---|
| Primitives | Pure functions, no bpy. Invariants: closed paths close, mirrors are symmetric, taper is monotonic, point density meets `gp-stroke-geometry` targets |
| Skeleton | Pure. Golden joint positions per character; proportion assertions against reference measurements |
| Engine | **Golden `StrokeSpec` lists** committed as JSON per character per view. Any diff is an intended art change or a regression, and review can tell which |
| Compositor | Pure. Role resolution, weight-class mapping, z-order |
| Adapter | bpy-mocked via the existing `conftest.py` fixtures |
| End to end | Headless build + render, then Tier B metrics |

Golden `StrokeSpec` files are what make art iteration safe: changes become reviewable diffs
rather than "the render looks different now".

---

## 11. Migration and phases

Strangler migration. A per-character `"engine"` flag selects the renderer. The flag is a
**migration counter, not a feature** — the final character commit deletes it.

| Phase | Work | Deletes on completion |
|---|---|---|
| **0** | Debt purge | Mesh-era modules + their 4 tests, `pipeline/test_headless_fill.py`, 3 tracked output files, `registry/materials.json`, `PALETTE_COLORS`, the 6 `pipeline/*.py` shims (CLAUDE.md build commands repointed to real paths) |
| **1** | Skeleton solver, 8 primitives, engine. Pure Python, TDD, no bpy, nothing renders yet | — |
| **2** | Compositor, adapter, palette roles, schema + validator. **Sasha front view to the bar.** Calibrate Tier B thresholds | `_validate_humanoid_legacy`, the `gen`-block vocabulary |
| **3** | Sasha side + quarter. Proves the view-aware design before 8 characters depend on it | The ~60 per-view functions in `gen_humanoid_template.py` |
| **4** | Face feature rig + emotion transforms, all six frames | `_EMOTION_SPECS`, `apply_emotion_specs` |
| **5** | Extend all 9 registry files, migrate remaining 8 characters. Parallelisable per character | Each character `"engine": "legacy"` flag as it lands |
| **6** | Final gate | `gen_humanoid_template.py`, the legacy costume path, `gen_costume_library.py`, the `"engine"` flag, `apply_scale_to_gp_object` |

**Phase 3 is deliberately early.** View-aware primitives are the riskiest assumption in
this design; if a quarter view cannot be derived cleanly from a 3D skeleton, that must
surface with one character migrated, not eight.

Relative weighting: Phase 1 is the largest single block; Phases 2-4 are comparable to each
other; Phase 5 is mostly per-character art iteration rather than engineering; Phases 0 and
6 are small.

---

## 12. Risks

- **Quarter view is the hard one.** Depth sorting and foreshortening from flat GP strokes
  is most likely to need a fallback — a per-view override on specific primitives. Phase 3
  exists to surface this early.
- **Hands and hair are where flat-shade procedural art usually fails.** Both lean on
  `blob`, the escape hatch. If a hand cannot be made to read at animation scale, the
  correct answer is a reduced-detail hand, stated openly rather than churned on.
- **Phase 5 is art iteration, not engineering.** Eight characters through a subjective gate
  is where schedules slip. Tier A and B automation is what keeps it bounded.
- **Two systems coexist during Phases 2-5.** Accepted deliberately in exchange for a build
  that never breaks. The per-phase deletion gates are what stop it becoming permanent.
