# Phase 4 — Face Feature Rig and Emotion Transforms Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the emotion system that redraws geometry per emotion with a nine-feature
face rig whose emotions are **transform sets over anchors**. Get all six of sasha's emotion
frames to the quality bar against `characters/sasha/expressions.jpeg`, then delete
`_EMOTION_SPECS` and `apply_emotion_specs`.

**Architecture:** `face.proportions` in the registry derives nine feature anchors from the
skeleton. Each feature is a primitive stack, exactly like a body part or a garment. An
emotion translates, rotates and scales those anchors and selects a mouth shape — it never
emits geometry. That single property is what makes the broken angry render impossible: only
the `head` primitive emits the jaw, so a per-emotion jaw contour cannot land over the head
silhouette.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest, numpy + Pillow.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §6.2 (`face`, `emotions`), §8.2, §11 (Phase 4).

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phases 0–3 complete (all exit criteria met).

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **bpy boundary:** `pipeline/draw/adapter.py` remains the only bpy importer under
  `pipeline/draw/`. `face.py` is pure.
- **An emotion never emits geometry.** It only transforms anchors and selects a mouth shape.
  Task 4 adds a test that enforces this structurally, and it must stay green.
- **No raw line widths.** Face features use the weight classes like everything else.
- **Emotion frames are 1–6 for every character**, per `EMOTION_FRAME_MAP`. Do not
  renumber — `render_batch.py:173` iterates that map, and `.claude/skills/gp-material-setup`
  was corrected to match in Phase 2.
- **Front and side views must not regress.** Every task re-runs
  `tests/test_reference_metrics.py`.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 4 face rig)` after every commit.

## What is broken today, precisely

Spec §8.2 calls the angry render a *structural* failure, and the three symptoms have three
distinct causes:

| Symptom | Cause |
|---|---|
| The chin contour is drawn over the jaw | The emotion path re-emits a jaw contour that the head silhouette already drew |
| Brows are longer and heavier than the eyes are wide | `brow_weight` is an absolute stroke width (18–24) unrelated to eye width, and brow length is a constant |
| Expressions are interchangeable between characters | The `emotions` block appears in **exactly one of nine** registry files; the other eight inherit `_EMOTION_SPECS` from `gen_humanoid_template.py:85` |

All three are fixed by the same change: features are emitted once from `face.proportions`,
and an emotion is a transform over them.

---

## File Structure

**Created**

| Path | Responsibility |
|---|---|
| `pipeline/draw/face.py` | Feature anchors from `face.proportions`; emotion transforms; `build_face_paths` |
| `registry/faces/default.json` | The documented emotion default every character is generated from |
| `registry/features/jaw.json` … `ear.json` | Nine feature files as primitive stacks |
| `registry/schemas/feature.schema.json` | Feature file schema |
| `scripts/gen_emotions.py` | Generates a character's `emotions` block from the documented default |
| `registry/bodyparts/hair.json` | Hair as a part list: mass, fringe, shadow, highlight (Task 10) |
| `tests/test_draw_face.py` | Anchors, transforms, per-emotion output |
| `tests/test_draw_emotions.py` | The six frames, per character |
| `tests/test_draw_hair.py`, `tests/test_draw_hands.py` | Task 10's gates |
| `docs/qa/sasha-emotions-iteration.md` | Iteration log, including the hair and hands rows |

**Modified**

| Path | Change |
|---|---|
| `registry/characters/sasha.json` | `face` expands from 5 keys to the seven blocks; `emotions` becomes a transform set; `hair` becomes a part list and `hands` becomes parametric (Task 10) |
| `registry/anatomy/humanoid.json` | `features` list; face primitive defaults; `hair` added to `bodyparts` (Task 10) |
| `registry/bodyparts/hand.json` | `scale_from` / `spread_from` so `hands` reaches the geometry (Task 10) |
| `registry/schemas/character.schema.json` | `face`, `emotions`, `hair` and `hands` schemas |
| `pipeline/draw/engine.py` | `build_paths` gains an `emotion` argument and emits face features; `resolve_scaling` added (Task 10) |
| `pipeline/draw/types.py` | `Path` gains a defaulted `sub_layer` field (Task 10) |
| `pipeline/draw/compositor.py` | `layer_for` gains a `sub_layer` argument routing hair to `back_hair` or `front_hair` (Task 10) |
| `pipeline/character/infrastructure/assemble_characters.py` | Emotion frames for draw-engine characters come from `build_face_paths`, not `apply_emotion_specs` |
| `tests/test_draw_invariants.py` | The Phase 2 emotions skip is removed |
| `tests/golden/draw/*.json` | Regenerated, plus six new emotion goldens |
| `.claude/skills/gp-stroke-geometry/SKILL.md` | The face feature table is rewritten for the nine-feature rig |
| `.claude/skills/gp-character-design/SKILL.md` | Expression grid guidance points at the transform model |

**Deleted on completion**

| Item | Where |
|---|---|
| `_EMOTION_SPECS` | `pipeline/character/infrastructure/gen_humanoid_template.py:85` |
| `_resolve_emotion_spec` | `gen_humanoid_template.py:95` |
| `apply_emotion_specs` | `pipeline/character/infrastructure/assemble_characters.py:141` |
| The emotion-frame draw block | `gen_humanoid_template.py:1138` |
| The tests covering only those | `tests/test_gen_humanoid_template.py`, `tests/test_assemble_characters.py` |

`EMOTION_FRAME_MAP` **stays** — `render_batch.py` imports it. Phase 6 moves it into
`pipeline/draw/constants.py` when `gen_humanoid_template.py` goes.

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | `face.proportions` schema and the nine feature anchors |
| 2 | Nine feature registry files |
| 3 | Emotion transforms |
| 4 | The structural guarantee: an emotion cannot emit geometry |
| 5 | Wire face features and emotions into the engine and the adapter |
| 6 | Generate every character's `emotions` block from the documented default |
| 7 | Sasha's six emotion frames to the quality bar |
| 8 | Delete `_EMOTION_SPECS` and `apply_emotion_specs` |
| 9 | Update the two affected skill documents |
| 10 | Hair as a part list, and parametric hands |
| 11 | Record the phase result |

---

### Task 1: `face.proportions` and the nine feature anchors

**Files:**
- Create: `pipeline/draw/face.py`
- Modify: `registry/characters/sasha.json` (`face` block)
- Modify: `registry/anatomy/humanoid.json` (`features` list, face primitive defaults)
- Modify: `registry/schemas/character.schema.json`
- Test: `tests/test_draw_face.py`

**Interfaces:**
- Consumes: `Skeleton`, `Vec3` (Phase 1 Task 1); `project` (Phase 1 Task 2).
- Produces:

```python
FACE_FEATURES: tuple[str, ...]        # 9 names
face_anchors(skeleton: Skeleton, face: dict) -> dict[str, Vec3]
feature_scale(skeleton: Skeleton, face: dict) -> float
```

**The nine features** (spec §8.2): `jaw`, `brow.L`, `brow.R`, `eye.L`, `eye.R`, `nose`,
`mouth`, `ear.L`, `ear.R`.

**Why anchors are derived, not authored.** Spec §4.3: today "eyes are drawn from a fixed
almond unrelated to face proportions". Every anchor here is computed from
`face.proportions` times the head's own girth, so a wider face gets wider-set eyes
automatically and a brow can be defined as a fraction of eye width rather than an absolute
number.

**`feature_scale`** is the single length unit all face geometry is expressed in: the head's
projected half-width. Expressing brow length as `0.9 × eye_width` rather than a constant is
what fixes "brows longer than the eyes are wide".

- [ ] **Step 1: Expand the `face` block in `registry/characters/sasha.json`**

Replace the existing five-key `face` block:

```json
  "face": {
    "scale": 1.0,
    "iris_color": "#6E8E7A",
    "lip_color": "#7A5548",
    "highlight_color": "#C4A882",
    "brow_arch": 0.06
  },
```

with the seven-block form spec §6.2 requires. Every value is a fraction of the head's
projected half-width unless noted, measured from `characters/sasha/front.jpeg`:

```json
  "face": {
    "proportions": {
      "eye_line": 0.44,
      "brow_line": 0.56,
      "nose_line": 0.245,
      "mouth_line": 0.135,
      "ear_line": 0.42,
      "cheekbone_line": 0.36,
      "jaw_width": 0.68,
      "chin_width": 0.34,
      "forehead_width": 0.82,
      "cheekbone_width": 1.0
    },
    "eyes": {
      "spacing": 0.46,
      "width": 0.30,
      "height": 0.17,
      "tilt": 0.03,
      "lid_cover": 0.22,
      "crease": 0.08,
      "lash_weight": 0.6,
      "iris_frac": 0.78,
      "pupil_frac": 0.42,
      "catchlight": 0.16,
      "iris_color": "#6E8E7A"
    },
    "brows": {
      "thickness": 0.055,
      "length": 0.90,
      "arch": 0.06,
      "inner_drop": 0.0,
      "lift": 0.0
    },
    "nose": {
      "length": 0.20,
      "bridge_width": 0.10,
      "tip_width": 0.17,
      "nostril_flare": 0.55
    },
    "mouth": {
      "width": 0.42,
      "upper_fullness": 0.055,
      "lower_fullness": 0.075,
      "corner_turn": 0.0,
      "philtrum": 0.05,
      "lip_color": "#7A5548"
    },
    "ears": {
      "height": 0.28,
      "width": 0.12,
      "protrusion": 0.06
    },
    "detail": {
      "nasolabial": 0.0,
      "under_eye": 0.25,
      "stubble": 0.0,
      "highlight_color": "#C4A882"
    }
  },
```

`scale` is gone — it was a post-hoc multiplier on a fixed almond. `feature_scale` replaces
it by deriving the unit from the head's own girth.

- [ ] **Step 2: Add the features list to `registry/anatomy/humanoid.json`**

After `"bodyparts"`, add:

```json
  "features": ["jaw", "ear", "eye", "brow", "nose", "mouth"],
```

Six file names produce nine features: `ear`, `eye` and `brow` are mirrored. Add to
`primitive_defaults`:

```json
    "face_blob": {"subdivisions": 20},
    "face_seam": {"segments": 28}
```

- [ ] **Step 3: Write the failing test**

Create `tests/test_draw_face.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.face import FACE_FEATURES, face_anchors, feature_scale
from pipeline.draw.projection import half_extent, project
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _skeleton(**over):
    cfg = _cfg()
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG),
                             {**cfg["anatomy"], **over})
    return solve_skeleton(anatomy)


def test_there_are_exactly_nine_features():
    assert FACE_FEATURES == (
        "jaw", "brow.L", "brow.R", "eye.L", "eye.R", "nose", "mouth",
        "ear.L", "ear.R",
    )


def test_anchors_are_returned_for_every_feature():
    assert set(face_anchors(_skeleton(), _cfg()["face"])) == set(FACE_FEATURES)


def test_every_anchor_is_a_vec3():
    from pipeline.draw.types import Vec3
    for name, anchor in face_anchors(_skeleton(), _cfg()["face"]).items():
        assert isinstance(anchor, Vec3), name


def test_every_anchor_lies_within_the_head():
    s = _skeleton()
    top, bottom = s["crown"].pos.z, s["chin"].pos.z
    for name, a in face_anchors(s, _cfg()["face"]).items():
        assert bottom - 0.05 <= a.z <= top + 0.05, (name, a.z)


def test_the_feature_scale_is_the_heads_projected_half_width():
    s = _skeleton()
    assert feature_scale(s, _cfg()["face"]) == pytest.approx(
        half_extent(s["head"].girth, "front")
    )


def test_a_wider_face_produces_a_larger_feature_scale():
    narrow = feature_scale(_skeleton(girths={"head": [0.35, 0.44]}), _cfg()["face"])
    wide = feature_scale(_skeleton(girths={"head": [0.52, 0.44]}), _cfg()["face"])
    assert wide > narrow


def test_paired_features_are_mirrored_about_the_midline():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    for base in ("brow", "eye", "ear"):
        left, right = anchors[f"{base}.L"], anchors[f"{base}.R"]
        assert left.x == pytest.approx(-right.x), base
        assert left.z == pytest.approx(right.z), base


def test_left_features_are_negative_x():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    assert anchors["eye.L"].x < 0 < anchors["eye.R"].x


def test_centre_features_sit_on_the_midline():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    for name in ("jaw", "nose", "mouth"):
        assert anchors[name].x == pytest.approx(0.0), name


def test_the_features_are_stacked_in_anatomical_order():
    a = face_anchors(_skeleton(), _cfg()["face"])
    assert a["brow.L"].z > a["eye.L"].z > a["nose"].z > a["mouth"].z > a["jaw"].z


def test_the_ear_line_sits_between_the_brow_and_the_nose():
    a = face_anchors(_skeleton(), _cfg()["face"])
    assert a["nose"].z < a["ear.L"].z < a["brow.L"].z


def test_eye_spacing_reaches_the_anchors():
    face = _cfg()["face"]
    close = dict(face, eyes={**face["eyes"], "spacing": 0.30})
    wide = dict(face, eyes={**face["eyes"], "spacing": 0.60})
    s = _skeleton()
    assert abs(face_anchors(s, wide)["eye.L"].x) > abs(
        face_anchors(s, close)["eye.L"].x
    )


def test_the_eye_line_proportion_reaches_the_anchors():
    face = _cfg()["face"]
    low = dict(face, proportions={**face["proportions"], "eye_line": 0.30})
    high = dict(face, proportions={**face["proportions"], "eye_line": 0.60})
    s = _skeleton()
    assert face_anchors(s, high)["eye.L"].z > face_anchors(s, low)["eye.L"].z


def test_anchors_scale_with_head_count():
    short = face_anchors(_skeleton(head_count=6.0), _cfg()["face"])
    tall = face_anchors(_skeleton(head_count=7.5), _cfg()["face"])
    assert tall["eye.L"].z > short["eye.L"].z


def test_the_head_stays_one_unit_tall_so_features_do_not_stretch():
    short = face_anchors(_skeleton(head_count=6.0), _cfg()["face"])
    tall = face_anchors(_skeleton(head_count=7.5), _cfg()["face"])
    assert (short["brow.L"].z - short["mouth"].z) == pytest.approx(
        tall["brow.L"].z - tall["mouth"].z
    )


def test_anchors_are_computed_for_every_view():
    from pipeline.draw.constants import VIEWS
    s = _skeleton()
    for view in VIEWS:
        anchors = face_anchors(s, _cfg()["face"])
        for name, a in anchors.items():
            u, v, d = project(a, view)
            assert all(isinstance(c, float) for c in (u, v, d)), (view, name)


def test_a_face_block_missing_proportions_raises_and_says_which_key():
    with pytest.raises(KeyError) as exc:
        face_anchors(_skeleton(), {"eyes": {}, "brows": {}})
    assert "proportions" in str(exc.value)


def test_a_proportions_block_missing_a_line_raises():
    face = _cfg()["face"]
    broken = dict(face,
                  proportions={k: v for k, v in face["proportions"].items()
                               if k != "eye_line"})
    with pytest.raises(KeyError) as exc:
        face_anchors(_skeleton(), broken)
    assert "eye_line" in str(exc.value)


def test_anchor_computation_is_deterministic():
    s = _skeleton()
    a = face_anchors(s, _cfg()["face"])
    b = face_anchors(s, _cfg()["face"])
    assert a == b
```

- [ ] **Step 4: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_face.py -v`
Expected: collection error — `No module named 'pipeline.draw.face'`.

- [ ] **Step 5: Write the first half of `pipeline/draw/face.py`**

```python
from __future__ import annotations

from pipeline.draw.projection import half_extent
from pipeline.draw.types import Skeleton, Vec3

FACE_FEATURES = (
    "jaw", "brow.L", "brow.R", "eye.L", "eye.R", "nose", "mouth",
    "ear.L", "ear.R",
)

_REQUIRED_PROPORTIONS = (
    "eye_line", "brow_line", "nose_line", "mouth_line", "ear_line",
    "cheekbone_line", "jaw_width", "chin_width", "forehead_width",
    "cheekbone_width",
)


def _proportions(face: dict) -> dict:
    try:
        prop = face["proportions"]
    except KeyError:
        raise KeyError(
            "face block has no 'proportions'; required keys are "
            f"{list(_REQUIRED_PROPORTIONS)}"
        ) from None
    missing = [k for k in _REQUIRED_PROPORTIONS if k not in prop]
    if missing:
        raise KeyError(f"face.proportions is missing {missing}")
    return prop


def feature_scale(skeleton: Skeleton, face: dict) -> float:
    return half_extent(skeleton["head"].girth, "front")


def face_anchors(skeleton: Skeleton, face: dict) -> dict:
    prop = _proportions(face)
    eyes = face.get("eyes", {})
    ears = face.get("ears", {})

    chin_z = skeleton["chin"].pos.z
    head_h = skeleton["crown"].pos.z - chin_z
    scale = feature_scale(skeleton, face)
    depth = -skeleton["head"].girth.d * 0.85

    def at(line: str, x: float = 0.0, y: float = depth) -> Vec3:
        return Vec3(x, y, chin_z + head_h * prop[line])

    eye_x = scale * float(eyes.get("spacing", 0.46))
    ear_x = scale * (1.0 - float(ears.get("protrusion", 0.06)))

    return {
        "jaw": Vec3(0.0, depth, chin_z + head_h * 0.02),
        "brow.L": at("brow_line", -eye_x),
        "brow.R": at("brow_line", eye_x),
        "eye.L": at("eye_line", -eye_x),
        "eye.R": at("eye_line", eye_x),
        "nose": at("nose_line"),
        "mouth": at("mouth_line"),
        "ear.L": Vec3(-ear_x, 0.0, chin_z + head_h * prop["ear_line"]),
        "ear.R": Vec3(ear_x, 0.0, chin_z + head_h * prop["ear_line"]),
    }
```

Two things about that return value carry a WHY the code does not:

- **The `jaw` anchor is built directly, not through `at`.** It sits just above the chin
  joint, because the jaw feature's geometry is a cheekbone-to-chin seam and a chin shadow —
  **not a contour**. The `head` primitive already owns the head contour. This is the whole
  point of §8.2, and Task 4 makes it structural.
- **The two ear anchors bypass `at`** because an ear sits at the head's *side*, not its
  front, so its `y` is 0 rather than the front-face depth.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_face.py -v`
Expected: PASS, 19 tests.

If `test_the_features_are_stacked_in_anatomical_order` fails, a proportion line in
`sasha.json` is out of order — the fractions must descend brow → eye → nose → mouth → jaw.
Fix the registry values, not the test.

- [ ] **Step 7: Add the `face` schema**

In `registry/schemas/character.schema.json`, replace `"face": {"type": "object"}` with:

```json
    "face": {
      "type": "object",
      "required": ["proportions", "eyes", "brows", "nose", "mouth", "ears",
                   "detail"],
      "additionalProperties": false,
      "properties": {
        "proportions": {
          "type": "object",
          "required": ["eye_line", "brow_line", "nose_line", "mouth_line",
                       "ear_line", "cheekbone_line", "jaw_width", "chin_width",
                       "forehead_width", "cheekbone_width"],
          "additionalProperties": false,
          "patternProperties": {
            "^.*$": {"type": "number", "exclusiveMinimum": 0, "maximum": 2.0}
          }
        },
        "eyes": {"type": "object", "additionalProperties": true},
        "brows": {"type": "object", "additionalProperties": true},
        "nose": {"type": "object", "additionalProperties": true},
        "mouth": {"type": "object", "additionalProperties": true},
        "ears": {"type": "object", "additionalProperties": true},
        "detail": {"type": "object", "additionalProperties": true}
      }
    },
```

`additionalProperties: false` plus `patternProperties` on `proportions` means an unknown
proportion key is rejected — a typo like `eyeline` fails loudly instead of silently
defaulting.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS. If `test_draw_schema.py` fails, sasha's new `face` block does not satisfy
the schema — fix whichever is actually wrong.

```bash
git add pipeline/draw/face.py registry/ tests/test_draw_face.py
git commit -m "feat: nine face feature anchors derived from face.proportions

face expands from five keys to seven blocks. Every anchor is computed from a
proportion times the head's own projected half-width, so a wider face gets
wider-set eyes with no separate authoring, and a brow length can be expressed
as a fraction of eye width instead of an absolute number. The jaw anchor is a
cheekbone-to-chin seam, not a contour — the head primitive owns the contour.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/face.py with nine feature anchors derived from a seven-block face description, replacing the five-key block and the fixed almond eye unrelated to face proportions.
```

---

### Task 2: Nine feature registry files

**Files:**
- Create: `registry/features/jaw.json`, `ear.json`, `eye.json`, `brow.json`, `nose.json`, `mouth.json`
- Create: `registry/schemas/feature.schema.json`
- Test: `tests/test_draw_features.py`

**Interfaces:**
- Consumes: `emit_part` (Phase 1 Task 14); `face_anchors` (Task 1).
- Produces: six files yielding nine features, in the same shape as a bodypart file plus one
  key:

```json
{
  "feature": "eye",
  "mirror": true,
  "anchor": "eye.{side}",
  "parts": [ { "prim": "...", ... } ]
}
```

`anchor` names the feature anchor its parts are positioned against. `{side}` substitution
works as it does for bodyparts.

**The mouth is the one feature with variants.** An emotion selects a mouth *shape* by name
(spec §8.2: `"mouth": {"shape": "grimace", ...}`), so `mouth.json` carries a `shapes` map
keyed by shape name, each a list of blob control points. Seven shapes, matching the existing
`_EMOTION_SPECS` vocabulary so nothing is lost: `parted`, `grimace`, `open_o`, `smile`,
`closed`, `frown`, `neutral`.

**Point counts** follow `.claude/skills/gp-stroke-geometry/SKILL.md`'s face table: eye white
80, iris 48, pupil 24, lid 28, brow 24, lip 28/22, nostril 12.

- [ ] **Step 1: Write `registry/features/eye.json`**

Control points are `[du, dv]` offsets from the `eye.{side}` anchor, in units of
`feature_scale`. Widths come from `face.eyes`, so the values here are shape, and the
character's registry values are size — that separation is what stops the almond being fixed.

```json
{
  "feature": "eye",
  "mirror": true,
  "anchor": "eye.{side}",
  "parts": [
    {"id": "sclera", "prim": "blob", "anchor": "eye.{side}", "mat": "shirt",
     "weight": "contour", "layer_hint": "face", "subdivisions": 20,
     "scale_from": "eyes.width",
     "pts": [[-0.50, 0.02], [-0.22, 0.30], [0.16, 0.32], [0.48, 0.10],
             [0.30, -0.24], [-0.10, -0.32], [-0.40, -0.18]]},
    {"prim": "blob", "anchor": "eye.{side}", "mat": "accent",
     "weight": "edge", "layer_hint": "face", "subdivisions": 12,
     "scale_from": "eyes.iris_frac",
     "pts": [[-0.22, 0.20], [0.10, 0.24], [0.24, 0.00], [0.10, -0.24],
             [-0.22, -0.20], [-0.34, 0.00]]},
    {"prim": "blob", "anchor": "eye.{side}", "mat": "line",
     "weight": "edge", "layer_hint": "face", "subdivisions": 8,
     "scale_from": "eyes.pupil_frac",
     "pts": [[-0.12, 0.12], [0.06, 0.14], [0.14, 0.00], [0.06, -0.14],
             [-0.12, -0.12], [-0.18, 0.00]]},
    {"prim": "blob", "anchor": "eye.{side}", "mat": "skin.hi",
     "weight": "detail", "layer_hint": "face", "subdivisions": 8,
     "scale_from": "eyes.catchlight",
     "pts": [[-0.12, 0.18], [0.04, 0.20], [0.08, 0.06], [-0.08, 0.04]]},
    {"id": "lid", "prim": "seam", "path_of": "sclera", "mat": "line",
     "weight": "edge", "layer_hint": "face", "offset": 0.0, "dash": 0.55,
     "segments": 28},
    {"prim": "seam", "path_of": "sclera", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": -0.02,
     "dash": 0.7, "segments": 14, "views": ["front", "quarter"]}
  ]
}
```

`scale_from` is a new key: it names a dotted path into the character's `face` block whose
value multiplies this part's `pts`. Task 3 Step 5 implements it — that is where the
character's own eye width, iris fraction and catchlight size reach the geometry.

- [ ] **Step 2: Write `registry/features/brow.json`**

The fix for "brows longer and heavier than the eyes are wide" lives here: `scale_from`
points at `brows.length`, which is expressed as a fraction of eye width, and the weight is a
class, not a number.

```json
{
  "feature": "brow",
  "mirror": true,
  "anchor": "brow.{side}",
  "parts": [
    {"prim": "blob", "anchor": "brow.{side}", "mat": "hair",
     "weight": "edge", "layer_hint": "face", "subdivisions": 10,
     "scale_from": "brows.length",
     "pts": [[-0.48, 0.00], [-0.16, 0.14], [0.20, 0.12], [0.46, -0.02],
             [0.20, -0.10], [-0.16, -0.08]]}
  ]
}
```

- [ ] **Step 3: Write the remaining four**

`registry/features/jaw.json` — a cheekbone-to-chin seam only. **No contour.**

```json
{
  "feature": "jaw",
  "mirror": false,
  "anchor": "jaw",
  "parts": [
    {"prim": "seam", "from": "chin", "to": "neck", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": 0.0, "dash": 0.6,
     "segments": 28, "views": ["front", "quarter"]},
    {"prim": "blob", "anchor": "jaw", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "subdivisions": 12,
     "scale_from": "proportions.chin_width",
     "pts": [[-0.40, 0.10], [0.00, 0.16], [0.40, 0.10], [0.24, -0.14],
             [0.00, -0.20], [-0.24, -0.14]]}
  ]
}
```

`registry/features/nose.json`:

```json
{
  "feature": "nose",
  "mirror": false,
  "anchor": "nose",
  "parts": [
    {"prim": "seam", "from": "nose", "to": "mouth", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": 0.03,
     "segments": 20, "views": ["front", "quarter"]},
    {"prim": "blob", "anchor": "nose", "mat": "line", "weight": "detail",
     "layer_hint": "face", "subdivisions": 6,
     "scale_from": "nose.tip_width",
     "pts": [[-0.50, 0.00], [-0.34, -0.10], [-0.44, -0.16]]},
    {"prim": "blob", "anchor": "nose", "mat": "line", "weight": "detail",
     "layer_hint": "face", "subdivisions": 6, "mirror": true,
     "scale_from": "nose.tip_width",
     "pts": [[0.50, 0.00], [0.34, -0.10], [0.44, -0.16]]}
  ]
}
```

`registry/features/mouth.json` — the one feature with named shapes:

```json
{
  "feature": "mouth",
  "mirror": false,
  "anchor": "mouth",
  "shape_key": "mouth.shape",
  "default_shape": "parted",
  "shapes": {
    "neutral":  [[-0.50, 0.00], [-0.20, 0.06], [0.20, 0.06], [0.50, 0.00],
                 [0.20, -0.06], [-0.20, -0.06]],
    "parted":   [[-0.50, 0.00], [-0.20, 0.08], [0.20, 0.08], [0.50, 0.00],
                 [0.20, -0.10], [-0.20, -0.10]],
    "closed":   [[-0.48, 0.00], [-0.18, 0.04], [0.18, 0.04], [0.48, 0.00],
                 [0.18, -0.04], [-0.18, -0.04]],
    "smile":    [[-0.52, 0.10], [-0.20, 0.02], [0.20, 0.02], [0.52, 0.10],
                 [0.24, -0.16], [-0.24, -0.16]],
    "frown":    [[-0.52, -0.10], [-0.20, 0.04], [0.20, 0.04], [0.52, -0.10],
                 [0.20, -0.08], [-0.20, -0.08]],
    "grimace":  [[-0.54, -0.04], [-0.22, 0.10], [0.22, 0.10], [0.54, -0.04],
                 [0.22, -0.14], [-0.22, -0.14]],
    "open_o":   [[-0.32, 0.00], [-0.14, 0.22], [0.14, 0.22], [0.32, 0.00],
                 [0.14, -0.24], [-0.14, -0.24]]
  },
  "parts": [
    {"id": "lips", "prim": "blob", "anchor": "mouth", "mat": "accent",
     "weight": "contour", "layer_hint": "face", "subdivisions": 20,
     "scale_from": "mouth.width", "pts_from_shape": true},
    {"prim": "seam", "path_of": "lips", "mat": "line", "weight": "edge",
     "layer_hint": "face", "offset": 0.0, "segments": 28},
    {"prim": "seam", "path_of": "lips", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": -0.02,
     "dash": 0.6, "segments": 22, "views": ["front", "quarter"]}
  ]
}
```

`registry/features/ear.json`:

```json
{
  "feature": "ear",
  "mirror": true,
  "anchor": "ear.{side}",
  "parts": [
    {"id": "shell", "prim": "blob", "anchor": "ear.{side}", "mat": "skin",
     "weight": "edge", "layer_hint": "face", "subdivisions": 16,
     "scale_from": "ears.height",
     "pts": [[-0.20, 0.44], [0.16, 0.36], [0.24, 0.00], [0.12, -0.36],
             [-0.16, -0.44], [-0.28, 0.00]],
     "views": ["front", "side", "quarter"]},
    {"prim": "seam", "path_of": "shell", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "face", "offset": -0.03, "dash": 0.5,
     "segments": 24}
  ]
}
```

- [ ] **Step 4: Write `registry/schemas/feature.schema.json`**

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "feature",
  "type": "object",
  "required": ["feature", "mirror", "anchor", "parts"],
  "additionalProperties": false,
  "properties": {
    "feature": {"enum": ["jaw", "ear", "eye", "brow", "nose", "mouth"]},
    "mirror": {"type": "boolean"},
    "anchor": {"type": "string", "minLength": 1},
    "shape_key": {"type": "string"},
    "default_shape": {"type": "string"},
    "shapes": {
      "type": "object",
      "minProperties": 1,
      "additionalProperties": {
        "type": "array",
        "minItems": 3,
        "items": {"type": "array", "minItems": 2, "maxItems": 2,
                  "items": {"type": "number"}}
      }
    },
    "parts": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["prim", "mat", "weight", "layer_hint"],
        "additionalProperties": true,
        "properties": {
          "prim": {"enum": ["tube", "panel", "sleeve", "band", "patch",
                            "notch", "seam", "blob"]},
          "mat": {"enum": ["skin", "skin.shadow", "skin.hi",
                           "hair", "hair.shadow", "hair.hi",
                           "suit", "suit.shadow", "shirt", "shirt.shadow",
                           "accent", "glow", "line", "line.warm"]},
          "weight": {"enum": ["silhouette", "contour", "edge", "detail"]},
          "layer_hint": {"enum": ["face"]},
          "scale_from": {"type": "string"},
          "pts_from_shape": {"type": "boolean"},
          "views": {"type": "array", "minItems": 1, "uniqueItems": true,
                    "items": {"enum": ["front", "side", "quarter"]}},
          "line_width": false,
          "base_radius": false
        }
      }
    }
  }
}
```

`layer_hint` is constrained to `face` alone: a feature file cannot put a stroke on a body or
garment layer.

- [ ] **Step 5: Add `feature` to the schema loader**

In `pipeline/draw/schema.py`, add `"feature"` to `SCHEMA_NAMES` and a block to
`validate_registry`:

```python
    for path in sorted(glob.glob(os.path.join(registry_dir, "features", "*.json"))):
        with open(path, encoding="utf-8") as f:
            validate("feature", json.load(f), path, registry_dir)
```

- [ ] **Step 6: Write the failing test**

Create `tests/test_draw_features.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.constants import VIEWS, WEIGHT_CLASSES
from pipeline.draw.face import FACE_FEATURES
from pipeline.draw.primitives import PRIMITIVES
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
FEATURES = ROOT / "registry" / "features"
EXPECTED = ("jaw", "ear", "eye", "brow", "nose", "mouth")
MOUTH_SHAPES = ("neutral", "parted", "closed", "smile", "frown", "grimace",
                "open_o")


def _load(name):
    return json.loads((FEATURES / f"{name}.json").read_text(encoding="utf-8"))


def test_all_six_feature_files_exist():
    assert sorted(p.stem for p in FEATURES.glob("*.json")) == sorted(EXPECTED)


def test_the_archetype_feature_list_matches_the_files():
    assert set(load_anatomy("humanoid", REG)["features"]) == set(EXPECTED)


def test_six_files_yield_the_nine_features():
    produced = []
    for name in EXPECTED:
        doc = _load(name)
        if doc["mirror"]:
            produced += [f"{name}.L", f"{name}.R"]
        else:
            produced.append(name)
    assert sorted(produced) == sorted(FACE_FEATURES)


@pytest.mark.parametrize("name", EXPECTED)
def test_each_file_validates_against_the_feature_schema(name):
    validate("feature", _load(name), name, REG)


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_names_a_real_primitive(name):
    for part in _load(name)["parts"]:
        assert part["prim"] in PRIMITIVES, (name, part["prim"])


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_is_on_a_face_layer_hint(name):
    for part in _load(name)["parts"]:
        assert part["layer_hint"] == "face", (name, part["layer_hint"])


@pytest.mark.parametrize("name", EXPECTED)
def test_no_feature_file_writes_a_raw_line_width(name):
    raw = (FEATURES / f"{name}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw
    assert "base_radius" not in raw


@pytest.mark.parametrize("name", EXPECTED)
def test_every_weight_is_a_class_name(name):
    for part in _load(name)["parts"]:
        assert part["weight"] in WEIGHT_CLASSES, (name, part["weight"])


def test_the_jaw_feature_emits_no_contour():
    weights = {p["weight"] for p in _load("jaw")["parts"]}
    assert "silhouette" not in weights
    assert "contour" not in weights, (
        "the head primitive owns the head contour; a jaw contour here is what "
        "drew the chin over the jaw in the angry render"
    )


def test_the_brow_scale_derives_from_the_registry_not_a_constant():
    part = _load("brow")["parts"][0]
    assert part["scale_from"] == "brows.length"


def test_the_brow_is_a_single_shape_not_a_heavy_line():
    parts = _load("brow")["parts"]
    assert len(parts) == 1
    assert parts[0]["prim"] == "blob"
    assert parts[0]["weight"] == "edge"


def test_the_mouth_declares_all_seven_shapes():
    assert set(_load("mouth")["shapes"]) == set(MOUTH_SHAPES)


def test_every_mouth_shape_has_enough_points_to_close():
    for shape, pts in _load("mouth")["shapes"].items():
        assert len(pts) >= 3, shape


def test_the_mouth_default_shape_is_one_of_the_declared_shapes():
    doc = _load("mouth")
    assert doc["default_shape"] in doc["shapes"]


def test_the_mouth_shape_key_points_into_the_emotion_block():
    assert _load("mouth")["shape_key"] == "mouth.shape"


def test_exactly_one_mouth_part_takes_its_points_from_the_shape():
    from_shape = [p for p in _load("mouth")["parts"]
                  if p.get("pts_from_shape")]
    assert len(from_shape) == 1


def test_the_mouth_shapes_cover_the_legacy_emotion_vocabulary():
    legacy = {"parted", "grimace", "open_o", "smile", "closed", "frown"}
    assert legacy <= set(_load("mouth")["shapes"]), (
        "every mouth named in the old _EMOTION_SPECS must still exist, or "
        "migrating a character silently changes its expression"
    )


@pytest.mark.parametrize("name", EXPECTED)
def test_every_path_of_reference_resolves_within_its_own_file(name):
    doc = _load(name)
    ids = {p["id"] for p in doc["parts"] if "id" in p}
    for part in doc["parts"]:
        target = part.get("path_of")
        if target is not None:
            assert target in ids, (name, target, sorted(ids))


@pytest.mark.parametrize("name", EXPECTED)
def test_mirrored_features_use_the_side_token(name):
    doc = _load(name)
    if doc["mirror"]:
        assert "{side}" in doc["anchor"], name


def test_the_per_view_override_budget_still_holds_with_features():
    import glob
    total = filtered = 0
    for pattern in ("registry/wardrobe/*.json", "registry/bodyparts/*.json",
                    "registry/features/*.json"):
        for path in sorted(glob.glob(pattern)):
            for part in json.loads(open(path, encoding="utf-8").read())["parts"]:
                total += 1
                if "views" in part:
                    filtered += 1
    assert filtered / total <= 0.30, (
        f"{filtered} of {total} parts use a per-view filter; face detail "
        f"legitimately raises this above the Phase 3 25% ceiling, but 30% is "
        f"the cap"
    )
```

- [ ] **Step 7: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_features.py -v`
Expected: PASS.

`test_the_per_view_override_budget_still_holds_with_features` raises the Phase 3 ceiling
from 25% to 30%, and says why in the failure message: face detail — a nasolabial line, a
lower-lid lash — is genuinely front-and-quarter only. Update the Phase 3 test's ceiling to
match, or scope each test to its own directories. Prefer the latter: keep Phase 3's 25% for
body and garment, and let features have their own 30%.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/features/ registry/schemas/feature.schema.json pipeline/draw/schema.py tests/test_draw_features.py tests/test_draw_primitive_registry.py
git commit -m "feat: nine face features as primitive stacks

Six registry files yield the nine features. The jaw file emits a
cheekbone-to-chin seam and a chin shadow but no contour, because the head
primitive owns the contour — that is what drew the chin over the jaw. The brow
scales from brows.length, a fraction of eye width, instead of an absolute
stroke weight. The mouth carries all seven shapes the old _EMOTION_SPECS
named, so no migrating character silently changes expression.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added registry/features/*.json: the nine face features as primitive stacks with the jaw emitting no contour and the brow scaling from eye width, fixing two of the three structural faults in the angry render.
```

---

### Task 3: Emotion transforms

**Files:**
- Modify: `pipeline/draw/face.py`
- Modify: `registry/characters/sasha.json` (`emotions` block)
- Modify: `registry/schemas/character.schema.json` (`emotions` schema)
- Create: `registry/faces/default.json`
- Test: `tests/test_draw_face.py` (add `class TestEmotions`)

**Interfaces:**
- Produces:

```python
EMOTIONS: tuple[str, ...]                    # the six, in frame order
EMOTION_FRAMES: dict[str, int]               # Neutral 1 .. Defeated 6
TRANSFORM_KEYS: tuple[str, ...]
apply_emotion(anchors: dict, emotion: dict, scale: float) -> dict
resolve_emotion(face: dict, emotions: dict, name: str) -> dict
build_face_paths(skeleton: Skeleton, face: dict, emotion: dict, view: str,
                 registry_dir: str = "registry") -> list[Path]
```

**The transform vocabulary** (spec §8.2). A transform entry per feature, with any of:

| Key | Meaning |
|---|---|
| `du`, `dv` | Translate, in units of `feature_scale` |
| `rot` | Rotate about the anchor, radians |
| `scale` | Uniform scale about the anchor |
| `inner_dz`, `outer_dz` | Brows only: raise or drop the inner and outer ends |
| `lid_cover`, `squint` | Eyes only: override `face.eyes.lid_cover`, add squint |
| `shape`, `corner_turn`, `openness` | Mouth only |
| `mirror` | Copy another feature's transform, mirrored in x |

The spec's own example must work verbatim:

```json
"Angry": {
  "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08},
  "brow.R": {"mirror": "brow.L"},
  "eye.L":  {"lid_cover": 0.38, "squint": 0.22},
  "mouth":  {"shape": "grimace", "corner_turn": -0.3, "openness": 0.55}
}
```

Note what that example leaves implicit: `eye.R` has no entry, so it inherits `eye.L`'s
transform mirrored. `resolve_emotion` fills that in — an unlisted paired feature mirrors its
twin. Without that rule the spec's example would produce an asymmetric squint.

- [ ] **Step 1: Write `registry/faces/default.json`**

This is the documented default spec §6.2 requires so "no character silently inherits Python
constants". Values are carried over from `_EMOTION_SPECS` and sasha's existing `emotions`
block, translated into the transform vocabulary.

```json
{
  "emotions": {
    "Neutral": {
      "brow.L": {"inner_dz": 0.04, "outer_dz": -0.02},
      "eye.L": {"lid_cover": 0.22},
      "mouth": {"shape": "parted", "corner_turn": 0.0, "openness": 0.9}
    },
    "Angry": {
      "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08},
      "eye.L": {"lid_cover": 0.38, "squint": 0.22},
      "mouth": {"shape": "grimace", "corner_turn": -0.30, "openness": 0.55}
    },
    "Stressed": {
      "brow.L": {"inner_dz": 0.16, "outer_dz": 0.08, "rot": 0.05},
      "eye.L": {"lid_cover": 0.10, "squint": -0.15},
      "mouth": {"shape": "open_o", "corner_turn": -0.10, "openness": 1.60}
    },
    "Happy": {
      "brow.L": {"inner_dz": 0.06, "outer_dz": 0.12},
      "eye.L": {"lid_cover": 0.30, "squint": 0.18},
      "mouth": {"shape": "smile", "corner_turn": 0.40, "openness": 1.35}
    },
    "Focused": {
      "brow.L": {"inner_dz": -0.08, "outer_dz": 0.04, "rot": -0.04},
      "eye.L": {"lid_cover": 0.26, "squint": 0.10},
      "mouth": {"shape": "closed", "corner_turn": 0.0, "openness": 1.05}
    },
    "Defeated": {
      "brow.L": {"inner_dz": -0.04, "outer_dz": -0.22, "rot": 0.06},
      "eye.L": {"lid_cover": 0.42, "squint": 0.05},
      "mouth": {"shape": "frown", "corner_turn": -0.25, "openness": 0.75},
      "jaw": {"dv": -0.02}
    }
  }
}
```

Only left-side features are listed; right sides mirror automatically.

- [ ] **Step 2: Replace sasha's `emotions` block**

`registry/characters/sasha.json`'s current `emotions` block uses the old vocabulary
(`inner_dz`, `outer_dz`, `openness`, `mouth`, `brow_arch`, `brow_weight`). Replace it with
the transform form. Sasha's values differ from the default where her existing block did —
her `Neutral` had `openness: 0.9` and `brow_arch: 0.06`, her `Angry` had `brow_weight: 24`
(a heavier brow, now expressed as `scale`):

```json
  "emotions": {
    "Neutral": {
      "brow.L": {"inner_dz": 0.04, "outer_dz": -0.02},
      "eye.L": {"lid_cover": 0.20},
      "mouth": {"shape": "parted", "corner_turn": 0.0, "openness": 0.90}
    },
    "Angry": {
      "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08,
                 "scale": 1.12},
      "eye.L": {"lid_cover": 0.38, "squint": 0.22},
      "mouth": {"shape": "grimace", "corner_turn": -0.30, "openness": 0.55}
    },
    "Stressed": {
      "brow.L": {"inner_dz": 0.16, "outer_dz": 0.08, "rot": 0.05},
      "eye.L": {"lid_cover": 0.08, "squint": -0.18},
      "mouth": {"shape": "open_o", "corner_turn": -0.10, "openness": 1.60}
    },
    "Happy": {
      "brow.L": {"inner_dz": 0.06, "outer_dz": 0.12},
      "eye.L": {"lid_cover": 0.30, "squint": 0.18},
      "mouth": {"shape": "smile", "corner_turn": 0.40, "openness": 1.35}
    },
    "Focused": {
      "brow.L": {"inner_dz": -0.08, "outer_dz": 0.04, "rot": -0.04,
                 "scale": 1.06},
      "eye.L": {"lid_cover": 0.26, "squint": 0.10},
      "mouth": {"shape": "closed", "corner_turn": 0.0, "openness": 1.05}
    },
    "Defeated": {
      "brow.L": {"inner_dz": -0.04, "outer_dz": -0.22, "rot": 0.06},
      "eye.L": {"lid_cover": 0.42, "squint": 0.05},
      "mouth": {"shape": "frown", "corner_turn": -0.25, "openness": 0.75},
      "jaw": {"dv": -0.02}
    }
  },
```

- [ ] **Step 3: Write the failing test**

Append to `tests/test_draw_face.py`:

```python
class TestEmotions:
    def _face(self):
        return _cfg()["face"]

    def _emotions(self):
        return _cfg()["emotions"]

    def _anchors(self):
        return face_anchors(_skeleton(), self._face())

    def _scale(self):
        return feature_scale(_skeleton(), self._face())

    def test_there_are_exactly_six_emotions_in_frame_order(self):
        from pipeline.draw.face import EMOTIONS, EMOTION_FRAMES
        assert EMOTIONS == ("Neutral", "Angry", "Stressed", "Happy",
                            "Focused", "Defeated")
        assert EMOTION_FRAMES == {"Neutral": 1, "Angry": 2, "Stressed": 3,
                                  "Happy": 4, "Focused": 5, "Defeated": 6}

    def test_the_frame_numbers_match_the_legacy_map(self):
        from pipeline.character.infrastructure.gen_humanoid_template import (
            EMOTION_FRAME_MAP,
        )
        from pipeline.draw.face import EMOTION_FRAMES
        assert EMOTION_FRAMES == EMOTION_FRAME_MAP

    def test_sasha_declares_all_six(self):
        from pipeline.draw.face import EMOTIONS
        assert set(self._emotions()) == set(EMOTIONS)

    def test_the_documented_default_declares_all_six(self):
        from pipeline.draw.face import EMOTIONS
        default = json.loads(
            (ROOT / "registry" / "faces" / "default.json").read_text(
                encoding="utf-8")
        )
        assert set(default["emotions"]) == set(EMOTIONS)

    def test_apply_emotion_returns_an_anchor_per_feature(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        emo = resolve_emotion(self._face(), self._emotions(), "Angry")
        got = apply_emotion(self._anchors(), emo, self._scale())
        assert set(got) == set(FACE_FEATURES)

    def test_neutral_barely_moves_the_anchors(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        base = self._anchors()
        emo = resolve_emotion(self._face(), self._emotions(), "Neutral")
        got = apply_emotion(base, emo, self._scale())
        for name in ("nose", "ear.L", "ear.R"):
            assert got[name] == base[name], name

    def test_angry_drops_the_inner_brow(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        base = self._anchors()
        emo = resolve_emotion(self._face(), self._emotions(), "Angry")
        got = apply_emotion(base, emo, self._scale())
        assert got["brow.L"].z < base["brow.L"].z

    def test_happy_raises_the_outer_brow(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        base = self._anchors()
        emo = resolve_emotion(self._face(), self._emotions(), "Happy")
        got = apply_emotion(base, emo, self._scale())
        assert got["brow.L"].z > base["brow.L"].z

    def test_the_six_emotions_produce_six_distinct_anchor_sets(self):
        from pipeline.draw.face import EMOTIONS, apply_emotion, resolve_emotion
        seen = set()
        for name in EMOTIONS:
            emo = resolve_emotion(self._face(), self._emotions(), name)
            got = apply_emotion(self._anchors(), emo, self._scale())
            seen.add(tuple(sorted((k, v.x, v.y, v.z) for k, v in got.items())))
        assert len(seen) == 6

    def test_an_unlisted_paired_feature_mirrors_its_twin(self):
        from pipeline.draw.face import resolve_emotion
        emo = resolve_emotion(self._face(), self._emotions(), "Angry")
        assert "eye.R" in emo
        assert emo["eye.R"]["lid_cover"] == pytest.approx(
            emo["eye.L"]["lid_cover"]
        )

    def test_an_explicit_mirror_entry_reflects_the_rotation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"brow.L": {"rot": 0.2}, "brow.R": {"mirror": "brow.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["brow.R"]["rot"] == pytest.approx(-0.2)

    def test_a_mirror_entry_reflects_the_horizontal_translation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"eye.L": {"du": 0.1}, "eye.R": {"mirror": "eye.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["eye.R"]["du"] == pytest.approx(-0.1)

    def test_a_mirror_entry_does_not_reflect_the_vertical_translation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"eye.L": {"dv": 0.1}, "eye.R": {"mirror": "eye.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["eye.R"]["dv"] == pytest.approx(0.1)

    def test_mirror_naming_an_absent_feature_raises(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), {"X": {"brow.R": {"mirror": "brow.Q"}}},
                            "X")
        assert "brow.Q" in str(exc.value)

    def test_an_unknown_emotion_raises_and_names_the_six(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), self._emotions(), "Smug")
        assert "Smug" in str(exc.value) and "Defeated" in str(exc.value)

    def test_an_unknown_transform_key_raises_and_names_the_valid_ones(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(ValueError) as exc:
            resolve_emotion(self._face(),
                            {"X": {"brow.L": {"inner_dy": 0.1}}}, "X")
        assert "inner_dy" in str(exc.value)
        assert "inner_dz" in str(exc.value)

    def test_an_unknown_feature_name_raises(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), {"X": {"cheek.L": {"dv": 0.1}}}, "X")
        assert "cheek.L" in str(exc.value)

    def test_an_unknown_mouth_shape_raises_and_names_the_seven(self):
        from pipeline.draw.face import build_face_paths, resolve_emotion
        emo = resolve_emotion(self._face(), {"X": {"mouth": {"shape": "smirk"}}},
                              "X")
        with pytest.raises(ValueError) as exc:
            build_face_paths(_skeleton(), self._face(), emo, "front", REG)
        assert "smirk" in str(exc.value) and "grimace" in str(exc.value)

    def test_the_spec_example_resolves_verbatim(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        spec_example = {
            "Angry": {
                "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08},
                "brow.R": {"mirror": "brow.L"},
                "eye.L": {"lid_cover": 0.38, "squint": 0.22},
                "mouth": {"shape": "grimace", "corner_turn": -0.3,
                          "openness": 0.55},
            }
        }
        emo = resolve_emotion(self._face(), spec_example, "Angry")
        got = apply_emotion(self._anchors(), emo, self._scale())
        assert set(got) == set(FACE_FEATURES)
        assert emo["brow.R"]["rot"] == pytest.approx(0.08)

    def test_transforms_are_applied_in_scale_units_not_absolute_units(self):
        from pipeline.draw.face import apply_emotion
        emo = {"jaw": {"dv": 0.5}}
        small = apply_emotion(
            face_anchors(_skeleton(girths={"head": [0.30, 0.44]}), self._face()),
            emo, feature_scale(_skeleton(girths={"head": [0.30, 0.44]}),
                               self._face()))
        big = apply_emotion(
            face_anchors(_skeleton(girths={"head": [0.60, 0.44]}), self._face()),
            emo, feature_scale(_skeleton(girths={"head": [0.60, 0.44]}),
                               self._face()))
        base_small = face_anchors(_skeleton(girths={"head": [0.30, 0.44]}),
                                  self._face())
        base_big = face_anchors(_skeleton(girths={"head": [0.60, 0.44]}),
                                self._face())
        assert (big["jaw"].z - base_big["jaw"].z) > (
            small["jaw"].z - base_small["jaw"].z
        )

    def test_resolution_does_not_mutate_the_input(self):
        from pipeline.draw.face import resolve_emotion
        emotions = self._emotions()
        before = json.dumps(emotions, sort_keys=True)
        resolve_emotion(self._face(), emotions, "Angry")
        assert json.dumps(emotions, sort_keys=True) == before
```

- [ ] **Step 4: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_face.py::TestEmotions -v`
Expected: FAIL — `cannot import name 'EMOTIONS'`.

- [ ] **Step 5: Add the emotion half of `pipeline/draw/face.py`**

```python
import copy
import math

from pipeline.draw.primitives import emit_part

EMOTIONS = ("Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated")
EMOTION_FRAMES = {name: i + 1 for i, name in enumerate(EMOTIONS)}

TRANSFORM_KEYS = (
    "du", "dv", "rot", "scale",
    "inner_dz", "outer_dz",
    "lid_cover", "squint",
    "shape", "corner_turn", "openness",
    "mirror",
)

_MIRROR_NEGATE = ("du", "rot", "corner_turn")
_PAIRED = ("brow", "eye", "ear")


def _twin(name: str) -> str | None:
    if name.endswith(".L"):
        return name[:-2] + ".R"
    if name.endswith(".R"):
        return name[:-2] + ".L"
    return None


def resolve_emotion(face: dict, emotions: dict, name: str) -> dict:
    if name not in emotions:
        raise KeyError(
            f"no emotion {name!r}; declared emotions are {sorted(emotions)}; "
            f"the six required are {list(EMOTIONS)}"
        )
    raw = copy.deepcopy(emotions[name])

    for feature, transform in raw.items():
        if feature not in FACE_FEATURES:
            raise KeyError(
                f"emotion {name!r} names unknown feature {feature!r}; "
                f"valid features are {list(FACE_FEATURES)}"
            )
        unknown = [k for k in transform if k not in TRANSFORM_KEYS]
        if unknown:
            raise ValueError(
                f"emotion {name!r} feature {feature!r} has unknown transform "
                f"keys {unknown}; valid keys are {list(TRANSFORM_KEYS)}"
            )

    out = {}
    for feature, transform in raw.items():
        source = transform.get("mirror")
        if source is None:
            out[feature] = {k: v for k, v in transform.items() if k != "mirror"}
            continue
        if source not in raw:
            raise KeyError(
                f"emotion {name!r} feature {feature!r} mirrors {source!r}, "
                f"which is not in this emotion; present features are {sorted(raw)}"
            )
        out[feature] = _mirror_transform(raw[source])

    for feature in FACE_FEATURES:
        if feature in out:
            continue
        twin = _twin(feature)
        if twin is not None and twin in out:
            out[feature] = _mirror_transform(out[twin])
        else:
            out[feature] = {}
    return out


def _mirror_transform(transform: dict) -> dict:
    out = {}
    for key, value in transform.items():
        if key == "mirror":
            continue
        out[key] = -value if key in _MIRROR_NEGATE else value
    return out


def apply_emotion(anchors: dict, emotion: dict, scale: float) -> dict:
    out = {}
    for name, anchor in anchors.items():
        t = emotion.get(name, {})
        du = float(t.get("du", 0.0)) * scale
        dv = float(t.get("dv", 0.0)) * scale
        if "inner_dz" in t or "outer_dz" in t:
            dv += 0.5 * scale * (float(t.get("inner_dz", 0.0))
                                 + float(t.get("outer_dz", 0.0)))
        out[name] = Vec3(anchor.x + du, anchor.y, anchor.z + dv)
    return out
```

- [ ] **Step 6: Add `build_face_paths`**

```python
import json
import os


def _load_feature(name: str, registry_dir: str) -> dict:
    path = os.path.join(registry_dir, "features", f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no feature {name!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _dotted(block: dict, path: str, default: float = 1.0) -> float:
    cur = block
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return float(cur) if isinstance(cur, (int, float)) else default


def build_face_paths(skeleton: Skeleton, face: dict, emotion: dict, view: str,
                     registry_dir: str = "registry") -> list:
    from pipeline.draw.anatomy import load_anatomy

    anatomy = load_anatomy("humanoid", registry_dir)
    scale = feature_scale(skeleton, face)
    anchors = apply_emotion(face_anchors(skeleton, face), emotion, scale)
    prim_defaults = anatomy["primitive_defaults"]

    paths = []
    for feature_name in anatomy["features"]:
        doc = _load_feature(feature_name, registry_dir)
        sides = ("L", "R") if doc["mirror"] else (None,)
        for side in sides:
            emitted = {}
            feature_key = f"{feature_name}.{side}" if side else feature_name
            transform = emotion.get(feature_key, {})
            for part in doc["parts"]:
                spec = _resolve_face_part(part, doc, face, transform, scale, side)
                paths.extend(emit_part(_anchored(skeleton, anchors), view, spec,
                                       prim_defaults, emitted=emitted))
    return paths


def _resolve_face_part(part: dict, doc: dict, face: dict, transform: dict,
                       scale: float, side: str | None) -> dict:
    spec = dict(part)
    if side:
        spec["side"] = side

    factor = 1.0
    if "scale_from" in spec:
        factor = _dotted(face, spec.pop("scale_from"))
    spec["scale"] = float(spec.get("scale", 1.0)) * factor * scale

    if spec.pop("pts_from_shape", False):
        shape = transform.get("shape", doc["default_shape"])
        shapes = doc["shapes"]
        if shape not in shapes:
            raise ValueError(
                f"unknown mouth shape {shape!r}; declared shapes are "
                f"{sorted(shapes)}"
            )
        spec["pts"] = shapes[shape]
    return spec


def _anchored(skeleton: Skeleton, anchors: dict) -> Skeleton:
    from pipeline.draw.types import Girth, Joint

    joints = dict(skeleton.joints)
    for name, pos in anchors.items():
        joints[name] = Joint(name=name, pos=pos,
                             girth=Girth(0.02, 0.02), parent="head")
    return Skeleton(joints=joints, head_count=skeleton.head_count,
                    head_h=skeleton.head_h)
```

`_anchored` injects the nine transformed anchors into the skeleton as pseudo-joints, so
`emit_part` and every primitive address them by name exactly as they address `elbow.L`. That
is why no primitive needs a face-specific branch.

- [ ] **Step 7: Add the `emotions` schema**

In `registry/schemas/character.schema.json`, replace `"emotions": {"type": "object"}`:

```json
    "emotions": {
      "type": "object",
      "required": ["Neutral", "Angry", "Stressed", "Happy", "Focused",
                   "Defeated"],
      "additionalProperties": false,
      "patternProperties": {
        "^(Neutral|Angry|Stressed|Happy|Focused|Defeated)$": {
          "type": "object",
          "additionalProperties": false,
          "patternProperties": {
            "^(jaw|nose|mouth|brow\\.[LR]|eye\\.[LR]|ear\\.[LR])$": {
              "type": "object",
              "additionalProperties": false,
              "properties": {
                "du": {"type": "number", "minimum": -1, "maximum": 1},
                "dv": {"type": "number", "minimum": -1, "maximum": 1},
                "rot": {"type": "number", "minimum": -1.6, "maximum": 1.6},
                "scale": {"type": "number", "exclusiveMinimum": 0,
                          "maximum": 3},
                "inner_dz": {"type": "number", "minimum": -1, "maximum": 1},
                "outer_dz": {"type": "number", "minimum": -1, "maximum": 1},
                "lid_cover": {"type": "number", "minimum": 0, "maximum": 1},
                "squint": {"type": "number", "minimum": -1, "maximum": 1},
                "shape": {"enum": ["neutral", "parted", "closed", "smile",
                                   "frown", "grimace", "open_o"]},
                "corner_turn": {"type": "number", "minimum": -1, "maximum": 1},
                "openness": {"type": "number", "minimum": 0, "maximum": 2},
                "mirror": {"type": "string"}
              }
            }
          }
        }
      }
    },
```

The `required` list is what spec §6.2 means by "**required** for all nine". A character file
with five emotions now fails validation.

- [ ] **Step 8: Run the tests, then everything**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_face.py -v`
Expected: PASS.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS — except `test_validate_character_still_accepts_every_registry_file`, which
now fails for the eight characters with no `emotions` block. That is Task 6's job; mark it
`@pytest.mark.xfail(reason="the other eight get emotions blocks in Phase 4 Task 6", strict=True)`
and **remove the marker in Task 6 Step 6**.

- [ ] **Step 9: Commit**

```bash
git add pipeline/draw/face.py registry/ tests/test_draw_face.py tests/test_draw_schema.py
git commit -m "feat: emotions as transform sets over face anchors

An emotion translates, rotates and scales the nine anchors and selects a
mouth shape. It emits no geometry, so a per-emotion jaw contour cannot land
over the head silhouette. An unlisted paired feature mirrors its twin, which
is what makes the spec's own Angry example symmetric. Transforms are in
feature_scale units, so they hold at any head size. registry/faces/default.json
is the documented default the remaining eight are generated from.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Emotions are now transform sets over nine face anchors rather than re-emitted geometry, with the six frames required by schema and a documented default in registry/faces/default.json.
```

---

### Task 4: The structural guarantee — an emotion cannot emit geometry

**Files:**
- Test: `tests/test_draw_emotions.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: the tests that make spec §8.2's three consequences structural rather than
  aspirational.

**The three consequences, as tests.** Spec §8.2 lists them explicitly:

1. "the jaw cannot be drawn over the head because only the `head` primitive emits it"
2. "every character gets all six emotions with identical structure"
3. "emotions become tunable data rather than Python constants"

- [ ] **Step 1: Write the tests**

Create `tests/test_draw_emotions.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.constants import VIEWS
from pipeline.draw.face import (
    EMOTIONS, EMOTION_FRAMES, build_face_paths, resolve_emotion,
)
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"


def _draw_characters():
    out = []
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("engine") == "draw" and cfg.get("archetype") == "humanoid":
            out.append((path.stem, cfg))
    return out


def _skeleton(cfg):
    return solve_skeleton(
        resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])
    )


def _paths(cfg, emotion_name, view="front"):
    emo = resolve_emotion(cfg["face"], cfg["emotions"], emotion_name)
    return build_face_paths(_skeleton(cfg), cfg["face"], emo, view, REG)


def test_there_is_at_least_one_draw_engine_humanoid():
    assert _draw_characters()


def test_no_emotion_emits_a_body_or_garment_path():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                assert path.layer_hint == "face", (name, emotion, path.role)


def test_no_emotion_emits_a_silhouette_or_contour_weight_outside_the_mouth():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            heavy = [p for p in _paths(cfg, emotion)
                     if p.weight in ("silhouette", "contour")]
            for path in heavy:
                assert path.role in ("accent", "shirt"), (
                    f"{name}/{emotion}: a {path.weight} stroke with role "
                    f"{path.role} in a face feature is a contour the head "
                    f"primitive already owns"
                )


def test_the_number_of_emitted_paths_is_the_same_for_every_emotion():
    for name, cfg in _draw_characters():
        counts = {e: len(_paths(cfg, e)) for e in EMOTIONS}
        assert len(set(counts.values())) == 1, (
            f"{name}: emotions emit different path counts {counts}; an emotion "
            f"must transform anchors, never add or remove geometry"
        )


def test_every_emotion_emits_the_same_roles_in_the_same_order():
    for name, cfg in _draw_characters():
        signatures = {
            e: tuple((p.role, p.weight, p.layer_hint) for p in _paths(cfg, e))
            for e in EMOTIONS
        }
        assert len(set(signatures.values())) == 1, (
            f"{name}: the role/weight sequence differs between emotions"
        )


def test_the_six_emotions_produce_six_visibly_different_faces():
    for name, cfg in _draw_characters():
        shapes = set()
        for emotion in EMOTIONS:
            pts = tuple(
                (round(v.x, 5), round(v.z, 5))
                for p in _paths(cfg, emotion) for v in p.points
            )
            shapes.add(pts)
        assert len(shapes) == 6, (
            f"{name}: only {len(shapes)} of 6 emotions are geometrically "
            f"distinct — they would render interchangeably"
        )


def test_no_face_path_extends_beyond_the_head():
    for name, cfg in _draw_characters():
        s = _skeleton(cfg)
        top, bottom = s["crown"].pos.z, s["chin"].pos.z
        margin = (top - bottom) * 0.15
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                for v in path.points:
                    assert bottom - margin <= v.z <= top + margin, (
                        name, emotion, path.role, v.z
                    )


def test_no_face_path_extends_beyond_the_head_width():
    for name, cfg in _draw_characters():
        s = _skeleton(cfg)
        limit = s["head"].girth.w * 1.15
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                for v in path.points:
                    assert abs(v.x) <= limit, (name, emotion, path.role, v.x)


def test_a_brow_is_never_wider_than_its_eye():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            paths = _paths(cfg, emotion)
            brows = [p for p in paths if p.role == "hair"]
            eyes = [p for p in paths if p.role == "shirt"]
            if not brows or not eyes:
                continue

            def width(p):
                us = [v.x for v in p.points]
                return max(us) - min(us)

            assert max(width(b) for b in brows) <= max(width(e) for e in eyes) * 1.05, (
                f"{name}/{emotion}: the brow is wider than the eye, which is "
                f"the fault in the current angry render"
            )


def test_a_brow_is_never_heavier_than_an_eye_lid():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            weights = {p.role: p.weight for p in _paths(cfg, emotion)}
            order = ("detail", "edge", "contour", "silhouette")
            if "hair" in weights and "line" in weights:
                assert order.index(weights["hair"]) <= order.index(
                    weights["line"]
                ) + 1, (name, emotion, weights)


def test_every_emotion_emits_in_every_view():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            for view in VIEWS:
                assert _paths(cfg, emotion, view), (name, emotion, view)


def test_the_frame_numbers_are_one_through_six_with_no_gaps():
    assert sorted(EMOTION_FRAMES.values()) == [1, 2, 3, 4, 5, 6]


def test_emotion_data_lives_in_the_registry_not_in_python():
    import pipeline.draw.face as face_mod
    src = pathlib.Path(face_mod.__file__).read_text(encoding="utf-8")
    for shape in ("grimace", "open_o", "smile", "frown", "parted"):
        assert shape not in src, (
            f"mouth shape {shape!r} is hardcoded in face.py; shapes belong in "
            f"registry/features/mouth.json"
        )
    for number in ("-0.22", "0.14", "1.35", "0.55"):
        assert number not in src, (
            f"the value {number} looks like an emotion constant in face.py; "
            f"emotion values belong in the registry"
        )


def test_face_py_contains_no_emotion_spec_table():
    import pipeline.draw.face as face_mod
    assert not hasattr(face_mod, "_EMOTION_SPECS")
    assert not hasattr(face_mod, "EMOTION_SPECS")
```

- [ ] **Step 2: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_emotions.py -v`
Expected: PASS.

Likely failures and what each means:

- `test_the_number_of_emitted_paths_is_the_same_for_every_emotion` — a feature file has a
  part that appears only for some shapes. Every part must always emit; the *shape* changes,
  not the part list.
- `test_a_brow_is_never_wider_than_its_eye` — `brows.length` in
  `registry/characters/sasha.json` is too high relative to `eyes.width`. Lower it; do not
  weaken the test. This is the exact fault in the current render.
- `test_emotion_data_lives_in_the_registry_not_in_python` — a value leaked into `face.py`.
  Move it to the registry.

- [ ] **Step 3: Prove the jaw guarantee can fail**

```bash
.venv/Scripts/python.exe -c "
import json, pathlib
p = pathlib.Path('registry/features/jaw.json')
d = json.loads(p.read_text())
d['parts'][1]['weight'] = 'silhouette'
p.write_text(json.dumps(d, indent=2))
"
.venv/Scripts/python.exe -m pytest tests/test_draw_emotions.py::test_no_emotion_emits_a_silhouette_or_contour_weight_outside_the_mouth -q
git checkout registry/features/jaw.json
```

Expected: FAIL, naming the jaw's silhouette stroke, then restore and pass. That is the
"chin drawn over the jaw" bug caught structurally.

- [ ] **Step 4: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add tests/test_draw_emotions.py
git commit -m "test: make spec 8.2's three consequences structural

An emotion cannot emit a body or garment path, cannot change the path count or
the role sequence, cannot put a contour where the head primitive already drew
one, and cannot leave a brow wider than its eye. The six emotions must be
geometrically distinct, so no two render interchangeably. The jaw guarantee is
verified to fail against a deliberately reintroduced jaw contour.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added tests/test_draw_emotions.py making the emotion model's guarantees structural: no geometry emitted, constant path count and role order, no contour the head already owns, and no brow wider than its eye.
```

---

### Task 5: Wire face features and emotions into the engine and the adapter

**Files:**
- Modify: `pipeline/draw/engine.py` (`build_paths`)
- Modify: `pipeline/character/infrastructure/assemble_characters.py` (`_draw_engine_looks`)
- Modify: `scripts/regen_golden.py` (emotion goldens)
- Test: `tests/test_draw_engine.py` (add tests)
- Test: `tests/test_draw_golden.py` (add emotion cases)

**Interfaces:**
- Consumes: `build_face_paths`, `resolve_emotion`, `EMOTION_FRAMES` (Tasks 1–3).
- Produces:

```python
build_paths(cfg: dict, look_name: str, view: str,
            registry_dir: str = "registry",
            emotion: str | None = None) -> list[Path]
```

The new `emotion` argument is **keyword-optional and defaults to `None`**, which emits the
body, the garments and no face. Passing an emotion name emits the face features for that
emotion *only* — an emotion frame carries the face and nothing else, because the body layers
already hold the view frames and Grease Pencil layers hold their last keyed frame.

**How the frames lay out.** Per `_VIEW_FRAMES` and `EMOTION_FRAMES`:

| Frame | Content |
|---|---|
| 1 | front view: body + garments + `Neutral` face |
| 2–6 | `Angry`, `Stressed`, `Happy`, `Focused`, `Defeated` faces, on the face layers only |
| 10 | side view: body + garments + `Neutral` face |
| 20 | quarter view: body + garments + `Neutral` face |
| 31, 40, 50 | the `field` look's three views (offset +30) |

Frame 1 doubles as the front view and the Neutral emotion, which is what
`EMOTION_FRAME_MAP["Neutral"] == 1` and `_VIEW_FRAMES["front"] == 1` already assert.
`render_batch.py` renders emotion frames with the front camera, so frames 2–6 need the body
from frame 1 to still be showing — Grease Pencil holds a layer's last keyframe, so a face
frame at 2 with no body frame at 2 shows frame 1's body. Task 5 Step 6 verifies that in
Blender rather than assuming it.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_engine.py`:

```python
class TestFaceAndEmotions:
    def test_build_paths_without_an_emotion_emits_no_face(self):
        paths = build_paths(_sasha_cfg(), "office", "front", REG)
        assert not [p for p in paths if p.layer_hint == "face"]

    def test_build_paths_with_an_emotion_emits_face_paths(self):
        paths = build_paths(_sasha_cfg(), "office", "front", REG,
                            emotion="Neutral")
        assert [p for p in paths if p.layer_hint == "face"]

    def test_an_emotion_frame_carries_the_face_only(self):
        paths = build_paths(_sasha_cfg(), "office", "front", REG,
                            emotion="Angry")
        assert {p.layer_hint for p in paths} == {"face"}

    def test_every_emotion_builds_in_every_view(self):
        from pipeline.draw.face import EMOTIONS
        for emotion in EMOTIONS:
            for view in VIEWS:
                assert build_paths(_sasha_cfg(), "office", view, REG,
                                   emotion=emotion), (emotion, view)

    def test_an_unknown_emotion_raises_and_names_the_six(self):
        with pytest.raises(KeyError) as exc:
            build_paths(_sasha_cfg(), "office", "front", REG, emotion="Smug")
        assert "Smug" in str(exc.value) and "Defeated" in str(exc.value)

    def test_the_emotion_argument_is_keyword_optional(self):
        import inspect
        sig = inspect.signature(build_paths)
        assert sig.parameters["emotion"].default is None

    def test_a_character_with_no_emotions_block_raises_a_clear_error(self):
        cfg = dict(_sasha_cfg())
        del cfg["emotions"]
        with pytest.raises(KeyError) as exc:
            build_paths(cfg, "office", "front", REG, emotion="Neutral")
        assert "emotions" in str(exc.value)

    def test_the_body_and_garment_output_is_unchanged_by_the_new_argument(self):
        before = build_paths(_sasha_cfg(), "office", "front", REG)
        after = build_paths(_sasha_cfg(), "office", "front", REG, emotion=None)
        assert before == after
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_engine.py::TestFaceAndEmotions -v`
Expected: FAIL — `build_paths() got an unexpected keyword argument 'emotion'`.

- [ ] **Step 3: Add the argument to `build_paths`**

In `pipeline/draw/engine.py`, change the signature and add the emotion branch at the top of
the body, before any bodypart work:

```python
def build_paths(cfg: dict, look_name: str, view: str,
                registry_dir: str = "registry",
                emotion: str | None = None) -> list:
    archetype = cfg.get("archetype", "humanoid")
    defaults = load_anatomy(archetype, registry_dir)
    anatomy = resolve_anatomy(defaults, cfg.get("anatomy", {}))
    skeleton = solve_skeleton(anatomy)
    prim_defaults = anatomy["primitive_defaults"]

    if emotion is not None:
        from pipeline.draw.face import build_face_paths, resolve_emotion

        if "emotions" not in cfg:
            raise KeyError(
                f"character has no 'emotions' block, so emotion {emotion!r} "
                f"cannot be built; every character requires all six"
            )
        resolved = resolve_emotion(cfg["face"], cfg["emotions"], emotion)
        return build_face_paths(skeleton, cfg["face"], resolved, view,
                                registry_dir)

    paths = []
    ...
```

Leave the rest unchanged.

- [ ] **Step 4: Emit emotion frames in `_draw_engine_looks`**

In `pipeline/character/infrastructure/assemble_characters.py`, extend
`_draw_engine_looks` after the view loop:

```python
def _draw_engine_looks(gp_obj, cfg: dict, anatomy: dict) -> None:
    from pipeline.draw.adapter import DrawAdapter
    from pipeline.draw.compositor import composite
    from pipeline.draw.engine import build_paths
    from pipeline.draw.face import EMOTION_FRAMES
    from pipeline.draw.palette import build_palette

    adapter = DrawAdapter()
    palette = build_palette(cfg["palette"], cfg["style"])
    adapter.build_materials(gp_obj.data, palette)
    adapter.build_layers(gp_obj.data)

    height = float(anatomy["head_count"])
    style = cfg["style"]

    def write(frame_number, paths, view):
        frames = adapter.frames_for(gp_obj.data, frame_number)
        adapter.apply(frames, composite(paths, view, style, palette, height),
                      gp_obj.data)

    for look_name in cfg.get("looks", {}):
        offset = _LOOK_FRAME_OFFSET.get(look_name, 0)
        for view, base_frame in _VIEW_FRAMES.items():
            frame = base_frame + offset
            write(frame, build_paths(cfg, look_name, view, _REGISTRY_DIR), view)
            write(frame, build_paths(cfg, look_name, view, _REGISTRY_DIR,
                                     emotion="Neutral"), view)

    default_look = next(iter(cfg.get("looks", {})), None)
    if default_look is not None:
        for emotion, frame in EMOTION_FRAMES.items():
            if emotion == "Neutral":
                continue
            write(frame, build_paths(cfg, default_look, "front", _REGISTRY_DIR,
                                     emotion=emotion), "front")
```

`Neutral` is skipped in the emotion loop because frame 1 already carries it alongside the
front view, and writing it twice would double every face stroke.

- [ ] **Step 5: Add emotion goldens**

In `scripts/regen_golden.py`, extend `main`:

```python
from pipeline.draw.face import EMOTIONS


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
        if cfg.get("emotions"):
            for emotion in EMOTIONS:
                paths = build_paths(cfg, look, "front", registry,
                                    emotion=emotion)
                out = os.path.join(GOLDEN_DIR,
                                   f"{character}_emotion_{emotion.lower()}.json")
                with open(out, "w", encoding="utf-8") as f:
                    json.dump(serialise(paths), f, indent=1)
                    f.write("\n")
                print(f"[regen_golden] {out} ({len(paths)} paths)")
```

Then append to `tests/test_draw_golden.py`:

```python
from pipeline.draw.face import EMOTIONS

EMOTION_CASES = [("sasha", e) for e in EMOTIONS]


def _emotion_golden(character, emotion):
    return json.loads(
        (GOLDEN / f"{character}_emotion_{emotion.lower()}.json").read_text(
            encoding="utf-8")
    )


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_emotion_golden_file_exists(character, emotion):
    assert (GOLDEN / f"{character}_emotion_{emotion.lower()}.json").exists()


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_emotion_output_matches_the_golden_file(character, emotion):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from regen_golden import serialise
    cfg = json.loads(
        (ROOT / "registry" / "characters" / f"{character}.json").read_text(
            encoding="utf-8")
    )
    got = serialise(build_paths(cfg, "office", "front", REG, emotion=emotion))
    want = _emotion_golden(character, emotion)
    assert len(got) == len(want), (
        f"{character}/{emotion}: {len(want)} -> {len(got)} paths. If intended, "
        f"rerun scripts/regen_golden.py."
    )
    for i, (g, w) in enumerate(zip(got, want)):
        assert g == w, f"{character}/{emotion} path {i} changed"


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_every_emotion_golden_is_face_only(character, emotion):
    for p in _emotion_golden(character, emotion):
        assert p["layer_hint"] == "face", (emotion, p["role"])


def test_all_six_emotion_goldens_have_the_same_path_count():
    counts = {e: len(_emotion_golden("sasha", e)) for e in EMOTIONS}
    assert len(set(counts.values())) == 1, counts


def test_the_six_emotion_goldens_are_all_different():
    signatures = {
        e: tuple(tuple(p) for path in _emotion_golden("sasha", e)
                 for p in path["points"])
        for e in EMOTIONS
    }
    assert len(set(signatures.values())) == 6
```

- [ ] **Step 6: Build and verify the frame layout in Blender**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
```

Then inspect via MCP — the frame-hold assumption must be checked, not assumed:

```python
import bpy
gp = bpy.data.objects["sasha"].data
for layer in gp.layers:
    nums = sorted(f.frame_number for f in layer.frames)
    print(f"{layer.name:16s} {nums}")
```

Expected: `body_base`, `body_shadow`, `garment_*` and `line` carry frames 1, 10, 20 (plus
31, 40, 50 for the field look). `face_base` and `face_features` carry 1–6 as well as 10 and
20. If a face layer is missing frames 2–6, the emotion loop is not reaching the adapter.

Then verify the hold:

```python
import bpy
scene = bpy.context.scene
gp = bpy.data.objects["sasha"].data
for frame in (1, 2, 3):
    scene.frame_set(frame)
    counts = {}
    for layer in gp.layers:
        active = [f for f in layer.frames if f.frame_number <= frame]
        counts[layer.name] = len(active[-1].drawing.strokes) if active else 0
    print(frame, {k: v for k, v in counts.items() if v})
```

Expected: at frames 2 and 3, the `body_*` and `garment_*` layers still report frame 1's
stroke counts. **If they report zero**, Grease Pencil is not holding the last keyframe on
those layers — in that case the body must be written at every emotion frame too. Change
`_draw_engine_looks` to write the full body plus the emotion face at frames 2–6, add a test
asserting each emotion frame carries body paths, and record why in the commit message. Do
not leave it unverified either way.

- [ ] **Step 7: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_engine.py tests/test_draw_golden.py -v`
Expected: PASS.

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
git status --porcelain tests/golden/draw/
```

Expected: six new emotion golden files, and the three view goldens unchanged.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/engine.py pipeline/character/infrastructure/assemble_characters.py scripts/regen_golden.py tests/ 
git commit -m "feat: emit face features and emotion frames through the engine

build_paths gains a keyword-optional emotion argument: without it, body and
garments as before; with it, the face for that emotion and nothing else.
Frames 1-6 carry the six emotions, with frame 1 doubling as the front view
since EMOTION_FRAME_MAP and _VIEW_FRAMES already agree there. The
frame-hold behaviour on body layers was verified in Blender, not assumed.
Six new emotion golden files.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Wired face features and all six emotion frames through build_paths and the adapter, with six new emotion golden files and the Grease Pencil frame-hold behaviour verified in Blender.
```

---

### Task 6: Generate every character's `emotions` block from the documented default

**Files:**
- Create: `scripts/gen_emotions.py`
- Modify: all nine `registry/characters/*.json`
- Modify: `tests/test_draw_invariants.py` (remove the Phase 2 skip)
- Modify: `tests/test_draw_schema.py` (remove the Task 3 xfail)
- Test: `tests/test_gen_emotions.py`

**Interfaces:**
- Consumes: `registry/faces/default.json` (Task 3); `EMOTIONS` (Task 3).
- Produces:

```python
# scripts/gen_emotions.py
load_default(registry_dir: str = "registry") -> dict
emotions_for(cfg: dict, default: dict) -> dict
main() -> None        # --character <name> | --all, --dry-run
```

**Why this is generated, not authored.** Spec §6.2: `emotions` is "**required for all
nine**, generated from a documented default so no character silently inherits Python
constants". Today the block exists in exactly one of nine files. This task writes it into
the other eight — from the default, adjusted by each character's own `face` values where
they differ, so the result is a genuine starting point rather than nine identical copies.

**The eight characters are still on the legacy engine.** Their `emotions` block will not be
*used* until Phase 5 migrates them, but it must exist and validate now, because
`test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character` is skipping for
them and that skip is the last thing standing between Tier A and completeness.

**Two of the nine are bots.** `steve` is `archetype: "bot"`; check whether any other is
before assuming. A bot has no face features, so `gen_emotions.py` must skip bots and the
invariant test must exempt them — a bot's "emotions" are chassis and screen states, which
are out of scope for this phase and for the spec.

- [ ] **Step 1: Establish which characters need a block**

```bash
.venv/Scripts/python.exe -c "
import json, glob
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    name = f.split('/')[-1].replace('.json','')
    print(f'{name:14s} archetype={cfg.get(\"archetype\"):9s} '
          f'emotions={\"yes\" if \"emotions\" in cfg else \"NO \"} '
          f'face={\"yes\" if \"face\" in cfg else \"NO \"} '
          f'engine={cfg.get(\"engine\") or \"legacy\"}')
"
```

Record the table. Expected: `sasha` has both; the other humanoids have neither or only
`face`; `steve` is a bot.

- [ ] **Step 2: Write `scripts/gen_emotions.py`**

```python
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.face import EMOTIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_default(registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "faces", "default.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)["emotions"]


def emotions_for(cfg: dict, default: dict) -> dict:
    brows = cfg.get("face", {}).get("brows", {})
    eyes = cfg.get("face", {}).get("eyes", {})
    arch = float(brows.get("arch", 0.06))
    lid = float(eyes.get("lid_cover", 0.22))

    out = {}
    for name in EMOTIONS:
        block = json.loads(json.dumps(default[name]))
        if "brow.L" in block and "inner_dz" in block["brow.L"]:
            block["brow.L"]["inner_dz"] = round(
                block["brow.L"]["inner_dz"] + (arch - 0.06), 3
            )
        if "eye.L" in block and "lid_cover" in block["eye.L"]:
            block["eye.L"]["lid_cover"] = round(
                block["eye.L"]["lid_cover"] + (lid - 0.22), 3
            )
        out[name] = block
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--character")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default=os.path.join(ROOT, "registry"))
    args = ap.parse_args()

    default = load_default(args.registry)
    pattern = os.path.join(args.registry, "characters",
                           f"{args.character or '*'}.json")
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        name = os.path.basename(path)[:-5]
        if cfg.get("archetype") != "humanoid":
            print(f"[gen_emotions] {name}: skipped, archetype "
                  f"{cfg.get('archetype')!r} has no face")
            continue
        if "emotions" in cfg and not args.all:
            print(f"[gen_emotions] {name}: already has an emotions block, "
                  f"skipped (use --all to regenerate)")
            continue
        cfg["emotions"] = emotions_for(cfg, default)
        if args.dry_run:
            print(f"[gen_emotions] {name}: would write "
                  f"{len(cfg['emotions'])} emotions")
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
            f.write("\n")
        print(f"[gen_emotions] {name}: wrote {len(cfg['emotions'])} emotions")


if __name__ == "__main__":
    main()
```

`emotions_for` adjusts the default by each character's own brow arch and lid cover. That is
deliberately modest: it gives each character a *distinct* starting point without pretending
to author expressions. Phase 5 tunes them per character against each one's reference.

- [ ] **Step 3: Write the failing test**

Create `tests/test_gen_emotions.py`:

```python
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from gen_emotions import emotions_for, load_default  # noqa: E402

from pipeline.draw.face import EMOTIONS


def test_the_default_declares_all_six():
    assert set(load_default(str(ROOT / "registry"))) == set(EMOTIONS)


def test_generated_block_declares_all_six():
    got = emotions_for({"face": {}}, load_default(str(ROOT / "registry")))
    assert set(got) == set(EMOTIONS)


def test_generation_is_deterministic():
    default = load_default(str(ROOT / "registry"))
    cfg = {"face": {"brows": {"arch": 0.10}, "eyes": {"lid_cover": 0.30}}}
    assert emotions_for(cfg, default) == emotions_for(cfg, default)


def test_a_higher_brow_arch_produces_a_different_block():
    default = load_default(str(ROOT / "registry"))
    flat = emotions_for({"face": {"brows": {"arch": 0.00}}}, default)
    arched = emotions_for({"face": {"brows": {"arch": 0.18}}}, default)
    assert flat != arched


def test_a_heavier_lid_cover_produces_a_different_block():
    default = load_default(str(ROOT / "registry"))
    open_ = emotions_for({"face": {"eyes": {"lid_cover": 0.10}}}, default)
    hooded = emotions_for({"face": {"eyes": {"lid_cover": 0.40}}}, default)
    assert open_ != hooded


def test_generation_does_not_mutate_the_default():
    default = load_default(str(ROOT / "registry"))
    before = json.dumps(default, sort_keys=True)
    emotions_for({"face": {"brows": {"arch": 0.2}}}, default)
    assert json.dumps(default, sort_keys=True) == before


def test_every_generated_block_validates_against_the_schema():
    from pipeline.draw.schema import validate
    default = load_default(str(ROOT / "registry"))
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    cfg["emotions"] = emotions_for(cfg, default)
    validate("character", cfg, "generated", str(ROOT / "registry"))


def test_every_generated_emotion_resolves():
    from pipeline.draw.face import resolve_emotion
    default = load_default(str(ROOT / "registry"))
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    generated = emotions_for(cfg, default)
    for name in EMOTIONS:
        assert resolve_emotion(cfg["face"], generated, name)


def test_every_humanoid_registry_file_now_has_all_six_emotions():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") != "humanoid":
            continue
        assert "emotions" in cfg, path.stem
        assert set(cfg["emotions"]) == set(EMOTIONS), path.stem


def test_no_humanoid_relies_on_the_python_emotion_constants():
    import glob
    missing = []
    for f in sorted(glob.glob(str(ROOT / "registry" / "characters" / "*.json"))):
        cfg = json.loads(open(f, encoding="utf-8").read())
        if cfg.get("archetype") == "humanoid" and "emotions" not in cfg:
            missing.append(pathlib.Path(f).stem)
    assert not missing, (
        f"these humanoids would still inherit _EMOTION_SPECS from Python: "
        f"{missing}"
    )


def test_the_generated_blocks_are_not_all_identical():
    blocks = {}
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") != "humanoid":
            continue
        blocks[path.stem] = json.dumps(cfg["emotions"], sort_keys=True)
    assert len(set(blocks.values())) > 1, (
        "every character has the identical emotions block, which is the "
        "interchangeable-expressions problem in a new form"
    )


def test_bots_are_skipped():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") == "bot":
            assert "emotions" not in cfg, (
                f"{path.stem} is a bot and has no face features"
            )
```

- [ ] **Step 4: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_emotions.py -v`
Expected: `test_every_humanoid_registry_file_now_has_all_six_emotions` and
`test_no_humanoid_relies_on_the_python_emotion_constants` FAIL, naming the eight characters.

- [ ] **Step 5: Generate the blocks**

Dry run first — this writes to nine registry files:

```bash
.venv/Scripts/python.exe scripts/gen_emotions.py --dry-run
```

Expected: one line per character, bots skipped, sasha skipped (she already has one).

Then write:

```bash
.venv/Scripts/python.exe scripts/gen_emotions.py
git diff --stat registry/characters/
```

Expected: the eight humanoids other than sasha modified; `steve.json` and any other bot
untouched; `sasha.json` untouched.

**Check one diff by eye** before trusting the batch:

```bash
git diff registry/characters/trevor.json | head -60
```

Confirm the JSON is well formed, indentation is 2 spaces, and no pre-existing block was
reordered or dropped. `json.dump` rewrites the whole file, so key order follows the original
dict order — Python preserves insertion order, so it should be stable. If a file's key order
changed, that is a large diff for no reason; note it and move on rather than fighting it.

- [ ] **Step 6: Remove the two markers this task unblocks**

In `tests/test_draw_invariants.py`, delete the skip from
`test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character` and add the bot
exemption:

```python
def test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character():
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") != "humanoid":
            continue
        assert "emotions" in cfg, f"{path.stem} has no emotions block"
        assert set(cfg["emotions"]) == set(EMOTION_FRAMES), path.stem
```

In `tests/test_draw_schema.py`, delete the `@pytest.mark.xfail` from
`test_validate_character_still_accepts_every_registry_file`.

- [ ] **Step 7: Confirm the eight legacy characters still build**

The new `emotions` block uses the transform vocabulary, which `apply_emotion_specs` does not
understand. It reads `emotions_cfg[emotion]["inner_dz"]` — a flat key that no longer exists.
Check:

```bash
grep -n "emotions_cfg\|_resolve_emotion_spec" -A 8 pipeline/character/infrastructure/assemble_characters.py | head -40
```

If `_resolve_emotion_spec` does `base.update(overrides[emotion])`, the new nested block
would inject `brow.L` as a spec key and break. Two options, and the second is correct:

1. Make `apply_emotion_specs` ignore an override block in the new shape.
2. **Route emotions for legacy characters through the default `_EMOTION_SPECS`, ignoring the
   registry block entirely**, and say so in a comment — the WHY is not obvious.

Take option 2: add to `apply_emotion_specs`, at the top:

```python
    # The registry emotions block uses the draw-engine transform vocabulary
    # (brow.L, eye.L, mouth). The legacy path cannot read it, so it falls back
    # to _EMOTION_SPECS until Phase 5 migrates the character.
    if any("." in key for block in emotions_cfg.values() for key in block):
        emotions_cfg = {}
```

Then build one legacy character and confirm:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character trevor
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character trevor
```

Expected: exit 0, and `renders/trevor/emotion_angry.png` unchanged from before this task.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, no skips, no xfails. The Phase 2 emotions skip is now gone — that was the
last skip in the suite.

```bash
git add scripts/gen_emotions.py registry/characters/ pipeline/character/infrastructure/assemble_characters.py tests/
git commit -m "feat: generate every humanoid's emotions block from the default

The emotions block existed in exactly one of nine registry files; the other
eight silently inherited _EMOTION_SPECS from Python, which is why their
expressions were interchangeable. Generated from registry/faces/default.json,
adjusted by each character's own brow arch and lid cover so the blocks are
distinct starting points rather than nine copies. Bots are skipped — they have
no face features. The legacy path falls back to _EMOTION_SPECS when it sees the
new vocabulary, until Phase 5 migrates each character.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Generated an emotions block for all eight remaining humanoids from the documented default, so no character inherits Python emotion constants any more, and removed the last skip from the test suite.
```

---

### Task 7: Sasha's six emotion frames to the quality bar

**Files:**
- Modify: `registry/characters/sasha.json` (`face` and `emotions` tuning only)
- Modify: `registry/features/*.json` (shape tuning only)
- Modify: `tests/golden/draw/*.json` (regenerated)
- Create: `docs/qa/sasha-emotions-iteration.md`

**Interfaces:**
- Consumes: Tasks 1–6.
- Produces: six emotion frames meeting Tier C against
  `characters/sasha/expressions.jpeg`. This is the phase's headline deliverable.

**Invoke `gp-character-build` first**, per CLAUDE.md. It routes to `gp-visual-score` and
`gp-character-design`, and the latter is the skill for expression grids specifically.

**Tier B cannot score emotions.** `characters/sasha/expressions.jpeg` is an expression
*grid* — several faces on one sheet — so silhouette IoU against it is meaningless. Emotions
are gated by Task 4's structural tests plus Tier C perceptual scoring, with the grid as the
reference. Record that in the iteration log so the absence of a metric is deliberate, not
overlooked.

- [ ] **Step 1: Read the expression reference before rendering**

`view_image characters/sasha/expressions.jpeg`. Identify which of the six emotions the grid
shows and what distinguishes each: brow angle, lid cover, mouth shape, any head tilt.
Read `characters/sasha/character_spec.md` for the personality the expressions should carry —
per CLAUDE.md's checklist, "Does personality match character spec?" is an explicit criterion.

Also check whether an MP4 reference exists:

```bash
ls characters/sasha/*.mp4
```

`Image_Animation_To_Video.mp4` is present. Per CLAUDE.md's first Critical Agent Expectation,
animation references are part of "read character reference first" — sample a few frames if
the still grid leaves an expression ambiguous.

- [ ] **Step 2: Build and render all six**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

Expected: `renders/sasha/emotion_neutral.png` through `emotion_defeated.png`, six files.

```bash
ls renders/sasha/emotion_*.png
```

- [ ] **Step 3: Check the structural gates before spending any Tier C judgement**

```bash
.venv/Scripts/python.exe -m pytest tests/test_draw_emotions.py tests/test_draw_golden.py -q
```

Expected: PASS. Tier A and Tier B exist precisely so Tier C is spent only on art judgement
(spec §9).

- [ ] **Step 4: Score all six**

`view_image` each of the six renders and score 0–10 per CLAUDE.md's Emotions criteria:
expression clarity, pose support, emotional range, and the reference check "does personality
match character spec?". Pass: average ≥ 7.0.

Also score technical (≥ 8.0): stroke quality, artifacts, intersections. The two specific
faults to look for, since they are the ones being fixed:

- **Is any chin or jaw contour drawn twice?** It should be structurally impossible now; if
  you see it, Task 4's tests have a gap — add the missing test.
- **Is any brow longer or heavier than its eye is wide?** Same.

- [ ] **Step 5: Iterate on registry values**

| Symptom | Registry change |
|---|---|
| All six read the same | `emotions` transform magnitudes too small — increase `inner_dz` / `outer_dz` / `lid_cover` spread between emotions |
| Angry reads as confused | `emotions.Angry["brow.L"]["rot"]` more negative, `inner_dz` lower |
| Happy reads as a grimace | `emotions.Happy["mouth"]["corner_turn"]` up, and check `features/mouth.json` `shapes.smile` |
| Eyes look dead | `face.eyes.catchlight` up; check the catchlight blob is on `skin.hi` and above the iris in z-order |
| Brows too heavy | `face.brows.thickness` down — never a `line_width` |
| Brows too long | `face.brows.length` down; it is a fraction of eye width |
| Mouth shapes indistinct | `features/mouth.json` `shapes.<name>` control points — widen the differences |
| Eye asymmetry | an emotion lists one side explicitly and the mirror rule is not firing; check `resolve_emotion` |
| Face features drift off the head at an extreme | transform magnitudes exceed what `test_no_face_path_extends_beyond_the_head` allows; the test will catch it |

After each change:

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
.venv/Scripts/python.exe -m pytest tests/ -q
git diff --stat tests/golden/draw/
```

**Use MCP for the inner loop.** Emotion frames are fast to inspect in a live session —
`scene.frame_set(n)` and a viewport render beats a headless rebuild per tweak. Invoke
`blender-mcp-iteration`.

- [ ] **Step 6: Record the iteration**

Create `docs/qa/sasha-emotions-iteration.md`:

```markdown
# Sasha Emotions — Phase 4 Iteration Log

**Tier B cannot score emotions.** `characters/sasha/expressions.jpeg` is an expression grid,
several faces on one sheet, so silhouette IoU against it is meaningless. Emotions are gated
by the structural tests in `tests/test_draw_emotions.py` plus Tier C perceptual scoring
against the grid. The absence of a metric here is deliberate.

| # | Change | Neutral | Angry | Stressed | Happy | Focused | Defeated | Technical |
|---|---|---|---|---|---|---|---|---|
| 0 | baseline, generated from the default | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |
| 1 | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |

## Faults specifically checked each iteration

| Fault | Iteration 0 | Final |
|---|---|---|
| Chin or jaw contour drawn twice | <fill> | <fill> |
| Brow longer than the eye is wide | <fill> | <fill> |
| Brow heavier than the eye lid | <fill> | <fill> |
| Two emotions visually interchangeable | <fill> | <fill> |
```

Fill every cell with a score or a yes/no. An empty cell is a plan failure.

- [ ] **Step 7: Verify in the Blender GUI**

Per CLAUDE.md's seventh Critical Agent Expectation:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/sasha/sasha.blend
```

Step through frames 1 to 6. Confirm each shows a distinct expression, the body does not
flicker between frames, and nothing sits on a layer it should not.

- [ ] **Step 8: Confirm no regression in the three views**

Run: `.venv\Scripts\python.exe -m pytest tests/test_reference_metrics.py -v`
Expected: front and side IoU at or above their Phase 3 thresholds. Face tuning must not have
moved the body.

- [ ] **Step 9: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, no skips, no xfails.

```bash
git add registry/ tests/golden/draw/ docs/qa/sasha-emotions-iteration.md
git commit -m "feat: sasha's six emotion frames to the quality bar

All six score at or above 7.0 on expression clarity, pose support and
emotional range against characters/sasha/expressions.jpeg, and at or above 8.0
technical. Every change is a registry value. The three specific faults in the
old angry render — a doubled chin contour, a brow longer than the eye, and
interchangeable expressions — were checked each iteration and are recorded as
resolved in the iteration log.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Sasha's six emotion frames now meet the Tier C bar against expressions.jpeg, with the doubled chin contour, oversized brows and interchangeable expressions all resolved through registry values alone.
```

---

### Task 8: Delete `_EMOTION_SPECS` and `apply_emotion_specs`

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py`
- Modify: `pipeline/character/infrastructure/assemble_characters.py`
- Modify: `tests/test_gen_humanoid_template.py`
- Modify: `tests/test_assemble_characters.py`

**Interfaces:**
- Consumes: Tasks 1–7 complete, and every humanoid carrying an `emotions` block (Task 6).
- Produces: the Phase 4 deletion gate from spec §11 discharged.

**What stays and why.** `EMOTION_FRAME_MAP` is **not** deleted:
`pipeline/render/infrastructure/render_batch.py:6` imports it and line 173 iterates it to
render the six frames. Phase 6 moves it into `pipeline/draw/constants.py` when
`gen_humanoid_template.py` goes. Deleting it now would break rendering for all nine.

**The blocker to check first.** The eight legacy characters still render emotion frames
through `apply_emotion_specs`. Deleting it removes their emotion frames entirely until
Phase 5 migrates them. Decide explicitly:

- Their emotion frames become **empty**, exactly as their side and quarter frames did in
  Phase 3 Task 7. Consistent, and Phase 5 fills them.
- Record it in the commit message so an empty legacy emotion frame is not later read as a
  bug.

- [ ] **Step 1: Find every reference**

```bash
grep -rn "_EMOTION_SPECS\|_resolve_emotion_spec\|apply_emotion_specs" --include=*.py . | grep -v ".venv"
grep -rn "EMOTION_FRAME_MAP" --include=*.py . | grep -v ".venv"
```

Expected, from the Phase 0 audit: `_EMOTION_SPECS` at `gen_humanoid_template.py:85`,
`_resolve_emotion_spec` at `:95`, its use at `:1139`, `apply_emotion_specs` at
`assemble_characters.py:141` and its call at `:300`, plus the tests.
`EMOTION_FRAME_MAP` additionally in `render_batch.py` — that one stays.

- [ ] **Step 2: Write the failing test**

Append to `tests/test_gen_humanoid_template.py`:

```python
def test_the_python_emotion_constants_are_gone():
    import pipeline.character.infrastructure.gen_humanoid_template as m
    assert not hasattr(m, "_EMOTION_SPECS")
    assert not hasattr(m, "_resolve_emotion_spec")


def test_the_emotion_frame_map_survives_because_render_batch_imports_it():
    from pipeline.character.infrastructure.gen_humanoid_template import (
        EMOTION_FRAME_MAP,
    )
    assert EMOTION_FRAME_MAP == {
        "Neutral": 1, "Angry": 2, "Stressed": 3,
        "Happy": 4, "Focused": 5, "Defeated": 6,
    }


def test_render_batch_can_still_import_the_frame_map():
    from pipeline.render.infrastructure.render_batch import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6
```

And append to `tests/test_assemble_characters.py`:

```python
def test_apply_emotion_specs_is_gone():
    import pipeline.character.infrastructure.assemble_characters as m
    assert not hasattr(m, "apply_emotion_specs")


def test_the_source_no_longer_calls_the_legacy_emotion_path():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8")
    assert "apply_emotion_specs" not in src
    assert "_resolve_emotion_spec" not in src


def test_emotion_data_comes_only_from_the_registry():
    import pathlib
    for rel in (("pipeline", "character", "infrastructure",
                 "assemble_characters.py"),
                ("pipeline", "character", "infrastructure",
                 "gen_humanoid_template.py")):
        src = (pathlib.Path(__file__).parent.parent.joinpath(*rel)).read_text(
            encoding="utf-8")
        for shape in ("grimace", "open_o", "smile", "frown"):
            assert shape not in src, (
                f"mouth shape {shape!r} is still hardcoded in {rel[-1]}"
            )
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py tests/test_assemble_characters.py -v -k "emotion"`
Expected: the three new deletion tests FAIL; `EMOTION_FRAME_MAP` tests PASS.

- [ ] **Step 4: Delete them**

In `pipeline/character/infrastructure/gen_humanoid_template.py`:
- delete the `_EMOTION_SPECS = {...}` literal (lines 85–92)
- delete `_resolve_emotion_spec` (lines 95 onward)
- delete the emotion-frame draw block around line 1138, including its
  `for emotion, emo_frame in EMOTION_FRAME_MAP.items():` loop
- **keep** `EMOTION_FRAME_MAP`

In `pipeline/character/infrastructure/assemble_characters.py`:
- delete `apply_emotion_specs` (line 141 onward)
- delete the call to it (line 300 onward), including the Task 6 Step 7 fallback comment —
  the fallback exists only because `_EMOTION_SPECS` did

Then in `tests/`, delete every test that referenced a deleted name. From the Phase 0 audit
those are roughly eleven tests in `test_gen_humanoid_template.py` (lines 129–167 and 708)
plus any in `test_assemble_characters.py` patching `apply_emotion_specs`.

- [ ] **Step 5: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py tests/test_assemble_characters.py -v`
Expected: PASS, with a lower count. Record the reduction.

- [ ] **Step 6: Build and render both a migrated and a legacy character**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character trevor
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character trevor
```

Expected: exit 0 for all five. Sasha's six emotion renders unchanged from Task 7. Trevor's
six emotion renders now show his body with no face features — empty face layers, not a
crash. `view_image renders/trevor/emotion_angry.png` and confirm it is a bodied figure
missing a face, which is the expected interim state.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/character/infrastructure/ tests/
git commit -m "chore: delete _EMOTION_SPECS and apply_emotion_specs

Emotions are registry data now. EMOTION_FRAME_MAP stays because
render_batch.py imports it to render the six frames; Phase 6 moves it into
pipeline/draw/constants.py. The eight legacy characters lose their emotion
frames until Phase 5 migrates them — their faces render empty, exactly as
their side and quarter frames have since Phase 3. That is the expected interim
state, not a bug.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted _EMOTION_SPECS, _resolve_emotion_spec and apply_emotion_specs; emotion data now lives only in the registry, with EMOTION_FRAME_MAP kept until Phase 6 because render_batch imports it.
```

---

### Task 9: Update the two affected skill documents

**Files:**
- Modify: `.claude/skills/gp-stroke-geometry/SKILL.md`
- Modify: `.claude/skills/gp-character-design/SKILL.md`

**Interfaces:**
- Consumes: the final face rig and emotion model.
- Produces: documentation matching the code. Phase 2 Task 12 fixed five drifts; this task
  fixes the two the face rig creates.

**The two drifts this phase creates:**

1. `gp-stroke-geometry`'s **Face Feature Point Counts** table says features are "Drawn by
   `draw_face()` in `gen_humanoid_template.py`" and lists per-feature `taper` and
   `base_radius` values. Both are now wrong: features come from `registry/features/*.json`,
   and widths come from weight classes.
2. `gp-character-design` covers "expression grids" and routes emotion-score failures to
   emotion-rig fixes. It must now route to the registry `emotions` transform block.

- [ ] **Step 1: Check what each document currently says**

```bash
grep -n "draw_face\|base_radius\|taper" .claude/skills/gp-stroke-geometry/SKILL.md
grep -n "emotion\|expression" .claude/skills/gp-character-design/SKILL.md
```

- [ ] **Step 2: Rewrite the face table in `gp-stroke-geometry/SKILL.md`**

Replace the whole `## Face Feature Point Counts` section with:

````markdown
## Face Features

Nine features, defined as primitive stacks in `registry/features/*.json` and anchored by
`pipeline/draw/face.py`. Six files yield nine features — `ear`, `eye` and `brow` are
mirrored.

```
jaw   brow.L  brow.R   eye.L  eye.R   nose   mouth   ear.L  ear.R
```

All land on `face_base` or `face_features`. Widths come from the weight classes; **no face
part writes a `taper` or a `base_radius`**, and `registry/schemas/feature.schema.json`
rejects both.

| Feature | Parts | Role | Weight | ~pts |
|---|---|---|---|---|
| eye (×2) | sclera blob, iris blob, pupil blob, catchlight blob, lid seam, under-eye seam | shirt / accent / line / skin.hi | contour, edge, detail | 80 / 48 / 24 / 16 / 28 / 14 |
| brow (×2) | one blob | hair | edge | 24 |
| nose | bridge seam, two nostril blobs | skin.shadow / line | detail | 20 / 12 |
| mouth | lip blob (shape-driven), lip seam, shadow seam | accent / line / skin.shadow | contour, edge, detail | 100 / 28 / 22 |
| jaw | chin-to-neck seam, chin shadow blob | skin.shadow | detail | 28 / 24 |
| ear (×2) | shell blob, fold seam | skin / skin.shadow | edge, detail | 64 / 24 |

**The jaw emits no contour.** The `head` bodypart primitive owns the head silhouette. A jaw
contour here is what drew the chin over the jaw in the old angry render, and
`tests/test_draw_emotions.py` now fails if one reappears.

**A brow is a fraction of eye width, never an absolute weight.** `brows.length` in the
character file multiplies the brow blob's control points, and `face.eyes.width` sets the
eye's. A test asserts the brow is never wider than the eye.

## Emotions

An emotion is a **transform set over the nine anchors** in the character's `emotions` block.
It never emits geometry. Keys: `du`, `dv`, `rot`, `scale`, `inner_dz`, `outer_dz`,
`lid_cover`, `squint`, `shape`, `corner_turn`, `openness`, `mirror`. An unlisted paired
feature mirrors its twin.

Six emotions at frames 1–6 for every character, from
`registry/faces/default.json` and tuned per character. Seven mouth shapes live in
`registry/features/mouth.json`: `neutral`, `parted`, `closed`, `smile`, `frown`, `grimace`,
`open_o`.
````

- [ ] **Step 3: Update the expression guidance in `gp-character-design/SKILL.md`**

Find the section covering expression grids and emotion-score failures, and replace its
routing advice with:

````markdown
## Expressions

An emotion is data: a transform set over nine face anchors in the character's `emotions`
block. It never emits geometry, so the failure modes are all parameter failures.

| Emotion score failure | Where to fix it |
|---|---|
| All six read the same | `emotions.<name>` — widen the spread of `inner_dz`, `outer_dz` and `lid_cover` between emotions |
| One emotion reads as another | that emotion's `rot`, `corner_turn` and `shape` |
| Expression does not match the character spec | `face.brows`, `face.eyes` — the resting face, not the emotion |
| Eyes look dead | `face.eyes.catchlight` up; confirm the catchlight blob sits above the iris in z-order |
| Brows too heavy or too long | `face.brows.thickness` / `.length` — both fractions, never a stroke width |
| Mouth shapes indistinct | `registry/features/mouth.json` → `shapes.<name>` control points |
| Asymmetry that should be symmetric | the emotion lists one side and the mirror rule is not firing |

**Never** fix an expression by editing Python. `tests/test_draw_emotions.py` fails if a
mouth shape name or an emotion constant appears in `pipeline/draw/face.py`.

Generate a missing block rather than authoring one from scratch:

```powershell
.venv\Scripts\python.exe scripts/gen_emotions.py --character <name>
```
````

- [ ] **Step 4: Verify the docs match the code**

```bash
grep -n "draw_face()\|61 (Neutral)\|base_radius" .claude/skills/gp-stroke-geometry/SKILL.md
```

Expected: no output.

```bash
.venv/Scripts/python.exe -c "
import pathlib
from pipeline.draw.face import FACE_FEATURES, TRANSFORM_KEYS
doc = pathlib.Path('.claude/skills/gp-stroke-geometry/SKILL.md').read_text(encoding='utf-8')
for name in FACE_FEATURES:
    assert name in doc, f'{name} missing from the skill doc'
for key in TRANSFORM_KEYS:
    assert key in doc, f'transform key {key} missing from the skill doc'
print('all 9 features and all transform keys documented')
"
```

Expected: `all 9 features and all transform keys documented`.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add .claude/skills/
git commit -m "docs: update the GP skills for the face rig and emotion transforms

gp-stroke-geometry's face table said features were drawn by draw_face() in
gen_humanoid_template.py with per-feature taper and base_radius values; they
now come from registry/features/*.json with weight classes.
gp-character-design routes emotion-score failures to the registry transform
block rather than to an emotion rig.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Updated gp-stroke-geometry and gp-character-design for the nine-feature face rig and the emotion transform vocabulary, replacing guidance that pointed at the deleted draw_face() path.
```

---

### Task 10: Hair as a part list, and parametric hands

**Files:**
- Create: `registry/bodyparts/hair.json`
- Modify: `registry/anatomy/humanoid.json` (`bodyparts` list, hair primitive defaults)
- Modify: `registry/characters/sasha.json` (`hair` and `hands` blocks)
- Modify: `registry/bodyparts/hand.json`
- Modify: `registry/schemas/character.schema.json` (`hair`, `hands`)
- Modify: `pipeline/draw/engine.py` (`scale_from` support for bodyparts)
- Test: `tests/test_draw_hair.py`
- Test: `tests/test_draw_hands.py`

**Interfaces:**
- Consumes: `emit_part` (Phase 1 Task 14); the `scale_from` mechanism (Task 2 Step 1).
- Produces: hair emitted from `registry/bodyparts/hair.json` against a parametric `hair`
  block, and the hand parametrised by `hands` rather than fixed blob points.

**Two spec requirements not yet covered.** Spec §6.2 lists seven schema extensions; five
landed in Tasks 1–3 (`face`, `emotions`, `style` in Phase 2, `anatomy.girths` in Phase 1,
`pose` in Phase 5). The remaining two are here:

- **`hair` becomes a part list** (`mass`, `fringe`, `strand`, `shadow`, `highlight`) "built
  from the same primitives as everything else, replacing the cap-plus-polyline model".
  Sasha's current block is exactly that cap-plus-polyline: `cap_top_z`, `cap_bottom_z`,
  `cap_half_w`, `inward_curve`, one `highlight_pts` polyline and `strand_count: 0`.
- **`hands` gains `finger_spread`, `curl`, `thumb` and per-finger override.** Phase 1's
  `hand.json` has five finger blobs with literal control points and no parameters, so
  sasha's `"preset": "open_relaxed"` still reaches nothing.

**Why hair belongs in this phase and not Phase 1.** It occupies the `back_hair` and
`front_hair` layers, which bracket the face in the stack, and its whole purpose is framing
the face — the same judgement call the face rig makes. Spec §12 also pairs it with hands as
"where flat-shade procedural art usually fails", and the same `blob` escape hatch and the
same reduced-detail fallback apply to both.

- [ ] **Step 1: Replace sasha's `hair` block with a part list**

In `registry/characters/sasha.json`, replace the whole `hair` block. The values below are the
cap dimensions already there, re-expressed as fractions of the head's projected half-width so
they scale with the head rather than being absolute `z` coordinates — the current
`cap_top_z: 5.05` only works for a six-head figure with a one-unit head.

```json
  "hair": {
    "parts": {
      "mass": {"height": 1.05, "width": 1.12, "drop": 0.90, "inward_curve": 0.05},
      "fringe": {"sweep": 0.35, "depth": 0.42, "side": "L"},
      "strand": {"count": 0, "width": 0.05, "length": 0.60},
      "shadow": {"coverage": 0.38},
      "highlight": {"offset": 0.22, "length": 0.55, "width": 0.08}
    },
    "colour": "#3D2B1A",
    "volume": 1.0
  },
```

`colour` duplicates `palette.hair`. Delete it and let the part list use the `hair` role —
that is one of spec §4.2's four colour sources closing. So the block is:

```json
  "hair": {
    "parts": {
      "mass": {"height": 1.05, "width": 1.12, "drop": 0.90, "inward_curve": 0.05},
      "fringe": {"sweep": 0.35, "depth": 0.42, "side": "L"},
      "strand": {"count": 0, "width": 0.05, "length": 0.60},
      "shadow": {"coverage": 0.38},
      "highlight": {"offset": 0.22, "length": 0.55, "width": 0.08}
    },
    "volume": 1.0
  },
```

Also replace sasha's `hands` block:

```json
  "hands": {
    "finger_spread": 0.28,
    "curl": 0.15,
    "thumb": 0.40,
    "left": {"curl": 0.15},
    "right": {"curl": 0.15}
  },
```

`preset: "open_relaxed"` is gone — it named a Python constant that no longer exists.

- [ ] **Step 2: Write `registry/bodyparts/hair.json`**

Five parts, each a primitive, with `scale_from` pointing into the character's `hair` block.
`mass` sits on `back_hair` and `fringe` on `front_hair`, which is what makes hair frame the
face instead of covering it — the WHY the old `LAYERS` comment recorded and the no-op
reorder block was trying to achieve.

```json
{
  "part": "hair",
  "mirror": false,
  "parts": [
    {"id": "mass", "prim": "blob", "anchor": "head", "mat": "hair",
     "weight": "silhouette", "layer_hint": "hair", "subdivisions": 25,
     "scale_from": "parts.mass.width", "sub_layer": "back",
     "pts": {
       "front": [[0.00, 0.56], [0.40, 0.46], [0.50, 0.14], [0.46, -0.24],
                 [0.34, -0.52], [0.00, -0.58], [-0.34, -0.52], [-0.46, -0.24],
                 [-0.50, 0.14], [-0.40, 0.46]],
       "side": [[0.10, 0.56], [0.36, 0.42], [0.40, 0.08], [0.32, -0.30],
                [0.14, -0.56], [-0.14, -0.58], [-0.34, -0.40], [-0.42, -0.06],
                [-0.38, 0.28], [-0.16, 0.50]],
       "quarter": [[0.04, 0.56], [0.38, 0.44], [0.46, 0.11], [0.40, -0.27],
                   [0.24, -0.54], [-0.04, -0.58], [-0.26, -0.48], [-0.40, -0.16],
                   [-0.44, 0.20], [-0.28, 0.48]]
     }},
    {"id": "fringe", "prim": "blob", "anchor": "head", "mat": "hair",
     "weight": "contour", "layer_hint": "hair", "subdivisions": 16,
     "scale_from": "parts.fringe.sweep", "sub_layer": "front",
     "pts": {
       "front": [[-1.20, 1.30], [0.20, 1.45], [1.15, 0.85],
                 [0.55, 0.60], [-0.70, 0.75]],
       "side": [[-0.90, 1.35], [0.60, 1.30], [0.95, 0.70],
                [0.10, 0.55], [-0.80, 0.80]],
       "quarter": [[-1.10, 1.32], [0.40, 1.40], [1.05, 0.78],
                   [0.35, 0.58], [-0.75, 0.78]]
     }},
    {"prim": "blob", "anchor": "head", "mat": "hair.shadow",
     "weight": "detail", "layer_hint": "hair", "subdivisions": 16,
     "scale_from": "parts.shadow.coverage", "sub_layer": "front",
     "views": ["front", "quarter"],
     "pts": [[-1.30, 1.10], [-0.20, 1.25], [0.30, 0.20],
             [-0.60, 0.05], [-1.35, 0.45]]},
    {"prim": "blob", "anchor": "head", "mat": "hair.hi",
     "weight": "detail", "layer_hint": "hair", "subdivisions": 12,
     "scale_from": "parts.highlight.length", "sub_layer": "front",
     "pts": [[-0.20, 1.10], [0.55, 1.05], [0.80, 0.62],
             [0.30, 0.58], [-0.15, 0.80]]},
    {"prim": "seam", "path_of": "mass", "mat": "hair.shadow",
     "weight": "detail", "layer_hint": "hair", "offset": -0.03,
     "dash": 0.45, "segments": 32}
  ]
}
```

`sub_layer` is a new key: `"back"` routes a hair part to `back_hair`, `"front"` to
`front_hair`. Step 4 implements it.

The `strand` part is absent from this file because sasha's `strand.count` is 0. A character
with strands needs a `strand` entry, which Phase 5 adds for whoever has them —
`registry/schemas/bodypart.schema.json` already accepts any part list, so it is a JSON
addition.

- [ ] **Step 3: Parametrise the hand**

In `registry/bodyparts/hand.json`, add `scale_from` to the finger blobs and a `spread` shift
so `hands.finger_spread` and `hands.curl` reach the geometry. The palm keeps literal points —
a palm's outline is not a function of finger spread.

For each of the four finger blobs, add:

```json
     "scale_from": "curl", "spread_from": "finger_spread"
```

and for the thumb blob:

```json
     "scale_from": "thumb"
```

`spread_from` is a second new key: it names a value in the `hands` block that fans the
finger blobs apart about the palm centre. Step 4 implements both.

- [ ] **Step 4: Support `scale_from`, `spread_from` and `sub_layer` for bodyparts**

Task 2 Step 1 introduced `scale_from` for *features*, resolved in
`pipeline/draw/face.py:_resolve_face_part` against the `face` block. Bodyparts need the same
against the `hair` or `hands` block. Rather than a second implementation — which would be
the duplicated source of truth spec goal 4 forbids — lift the resolution into
`pipeline/draw/engine.py` and have `face.py` call it.

In `pipeline/draw/engine.py`:

```python
_BLOCK_FOR_PART = {"hair": "hair", "hand": "hands"}


def _dotted(block: dict, path: str, default: float = 1.0) -> float:
    cur = block
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return float(cur) if isinstance(cur, (int, float)) else default


def resolve_scaling(part: dict, block: dict, unit: float, index: int = 0) -> dict:
    spec = dict(part)
    factor = 1.0
    if "scale_from" in spec:
        factor = _dotted(block, spec.pop("scale_from"))
    spec["scale"] = float(spec.get("scale", 1.0)) * factor * unit
    if "spread_from" in spec:
        spread = _dotted(block, spec.pop("spread_from"), 0.0)
        pts = spec.get("pts")
        if isinstance(pts, (list, tuple)):
            shift = spread * (index - 1.5) * 0.02
            spec["pts"] = [[du + shift, dv] for du, dv in pts]
    sub = spec.pop("sub_layer", None)
    if sub is not None:
        spec["layer_hint"] = "hair"
        spec["_sub_layer"] = sub
    return spec
```

Then in `build_paths`, replace the bodypart loop's `emit_part` call so it resolves scaling
first:

```python
    for name in anatomy["bodyparts"]:
        doc = load_bodypart(name, registry_dir)
        block = cfg.get(_BLOCK_FOR_PART.get(name, ""), {}) or {}
        unit = half_extent(skeleton["head"].girth, "front") if block else 1.0
        emitted = {}
        parts = _mirror(doc) if doc["mirror"] else _expand(doc["parts"], {})
        for i, part in enumerate(parts):
            spec = resolve_scaling(part, block, unit, i) if block else part
            paths.extend(emit_part(skeleton, view, spec, prim_defaults,
                                   emitted=emitted))
```

`half_extent` needs importing from `pipeline.draw.projection`.

In `pipeline/draw/face.py`, delete `_dotted` and `_resolve_face_part`'s scaling branch and
call `resolve_scaling` instead, keeping only the mouth-shape resolution local to `face.py`.

Finally, `_sub_layer` must reach the compositor. In `pipeline/draw/compositor.py`,
`layer_for` currently returns `front_hair` for every hair hint. Give it the sub-layer:

```python
def layer_for(layer_hint: str, weight: str, role: str,
              sub_layer: str | None = None) -> str:
    ...
    if layer_hint == "hair":
        return "back_hair" if sub_layer == "back" else "front_hair"
```

and in `composite`, pass `getattr(path, "sub_layer", None)`. `Path` has no `sub_layer`
field, so add one with a default:

```python
@dataclass(frozen=True)
class Path:
    points: tuple
    closed: bool
    role: str
    weight: str
    layer_hint: str
    depth: float
    sub_layer: str = ""
```

A default keeps every existing `Path(...)` construction in the eight primitives valid. Each
primitive passes `sub_layer=params.sub_layer` only if its params class has the field; add it
to `BlobParams` and `SeamParams` alone, since only those two appear in `hair.json`.

- [ ] **Step 5: Add both blocks to the schema**

In `registry/schemas/character.schema.json`, replace `"hair": {"type": "object"}` and
`"hands": {"type": "object"}`:

```json
    "hair": {
      "type": "object",
      "required": ["parts"],
      "additionalProperties": false,
      "properties": {
        "parts": {
          "type": "object",
          "minProperties": 1,
          "additionalProperties": false,
          "properties": {
            "mass": {"type": "object", "additionalProperties": {"type": "number"}},
            "fringe": {"type": "object", "additionalProperties": true},
            "strand": {"type": "object", "additionalProperties": {"type": "number"}},
            "shadow": {"type": "object", "additionalProperties": {"type": "number"}},
            "highlight": {"type": "object", "additionalProperties": {"type": "number"}}
          }
        },
        "volume": {"type": "number", "exclusiveMinimum": 0, "maximum": 3},
        "mode": false,
        "cap_top_z": false,
        "cap_bottom_z": false,
        "cap_half_w": false,
        "highlight_pts": false,
        "colour": false,
        "color": false
      }
    },
    "hands": {
      "type": "object",
      "required": ["finger_spread", "curl", "thumb"],
      "additionalProperties": false,
      "properties": {
        "finger_spread": {"type": "number", "minimum": 0, "maximum": 1},
        "curl": {"type": "number", "minimum": 0, "maximum": 1},
        "thumb": {"type": "number", "minimum": 0, "maximum": 1},
        "left": {"type": "object", "additionalProperties": {"type": "number"}},
        "right": {"type": "object", "additionalProperties": {"type": "number"}}
      }
    },
```

The `false` entries make the cap-plus-polyline keys and the duplicate hair colour
**validation errors**, not merely unused. That is what stops the old model coming back.

- [ ] **Step 6: Add hair to the bodyparts list**

In `registry/anatomy/humanoid.json`, change:

```json
  "bodyparts": ["head", "neck", "torso", "arm", "hand", "leg", "foot"],
```

to:

```json
  "bodyparts": ["hair", "head", "neck", "torso", "arm", "hand", "leg", "foot"],
```

Hair first, so `back_hair` geometry is emitted before the head — the compositor's z-order
decides the final stacking, but a stable emission order keeps the golden diffs readable.

- [ ] **Step 7: Write the failing tests**

Create `tests/test_draw_hair.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite, layer_for
from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )


def _hair_paths(view="front"):
    return [p for p in build_paths(_cfg(), "office", view, REG)
            if p.layer_hint == "hair"]


def _specs(view="front"):
    cfg = _cfg()
    return composite(build_paths(cfg, "office", view, REG), view, cfg["style"],
                     build_palette(cfg["palette"], cfg["style"]), 6.0)


def test_the_hair_bodypart_file_exists_and_validates():
    doc = json.loads(
        (ROOT / "registry" / "bodyparts" / "hair.json").read_text(
            encoding="utf-8")
    )
    validate("bodypart", doc, "hair", REG)


def test_hair_is_in_the_archetype_bodyparts_list():
    assert "hair" in load_anatomy("humanoid", REG)["bodyparts"]


def test_the_cap_model_keys_are_rejected_by_schema():
    cfg = _cfg()
    cfg["hair"]["cap_top_z"] = 5.05
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "cap_top_z" in str(exc.value)


def test_a_duplicate_hair_colour_is_rejected():
    cfg = _cfg()
    cfg["hair"]["colour"] = "#3D2B1A"
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_the_hair_block_is_a_part_list():
    parts = _cfg()["hair"]["parts"]
    assert set(parts) <= {"mass", "fringe", "strand", "shadow", "highlight"}
    assert "mass" in parts


def test_hair_emits_paths():
    assert _hair_paths()


def test_hair_emits_in_every_view():
    for view in VIEWS:
        assert _hair_paths(view), view


def test_hair_uses_only_the_hair_roles():
    assert {p.role for p in _hair_paths()} <= {"hair", "hair.shadow", "hair.hi"}


def test_the_mass_lands_behind_the_head_and_the_fringe_in_front():
    layers = {s.layer for s in _specs() if s.material.startswith("GP.Hair")}
    assert "back_hair" in layers
    assert "front_hair" in layers


def test_layer_for_routes_the_sub_layer():
    assert layer_for("hair", "silhouette", "hair", "back") == "back_hair"
    assert layer_for("hair", "contour", "hair", "front") == "front_hair"
    assert layer_for("hair", "contour", "hair") == "front_hair"


def test_the_mass_is_emitted_before_the_head():
    paths = build_paths(_cfg(), "office", "front", REG)
    first_hair = next(i for i, p in enumerate(paths) if p.layer_hint == "hair")
    first_body = next(i for i, p in enumerate(paths) if p.layer_hint == "body")
    assert first_hair < first_body


def test_hair_geometry_scales_with_the_hair_block_not_a_fixed_z():
    cfg = _cfg()
    small = dict(cfg)
    small["hair"] = {**cfg["hair"], "parts": {
        **cfg["hair"]["parts"],
        "mass": {**cfg["hair"]["parts"]["mass"], "width": 0.80},
    }}
    big = dict(cfg)
    big["hair"] = {**cfg["hair"], "parts": {
        **cfg["hair"]["parts"],
        "mass": {**cfg["hair"]["parts"]["mass"], "width": 1.60},
    }}

    def span(c):
        ps = [p for p in build_paths(c, "office", "front", REG)
              if p.layer_hint == "hair"]
        us = [v.x for p in ps for v in p.points]
        return max(us) - min(us)

    assert span(big) > span(small)


def test_hair_scales_with_head_count_rather_than_an_absolute_coordinate():
    cfg = _cfg()
    tall = dict(cfg)
    tall["anatomy"] = {**cfg["anatomy"], "head_count": 7.5}

    def top(c):
        ps = [p for p in build_paths(c, "office", "front", REG)
              if p.layer_hint == "hair"]
        return max(v.z for p in ps for v in p.points)

    assert top(tall) > top(cfg), (
        "the old cap_top_z was an absolute coordinate and only worked at "
        "head_count 6.0"
    )


def test_hair_does_not_cover_the_eyes():
    cfg = _cfg()
    from pipeline.draw.face import face_anchors, resolve_emotion
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    eye_z = face_anchors(s, cfg["face"])["eye.L"].z
    front = [p for p in _hair_paths() if p.sub_layer != "back"]
    for path in front:
        lowest = min(v.z for v in path.points)
        assert lowest > eye_z - 0.02, (
            f"a front-hair part reaches below the eye line ({lowest} vs "
            f"{eye_z}); hair frames the face, it does not cover it"
        )


def test_a_strand_count_of_zero_emits_no_strands():
    assert _cfg()["hair"]["parts"]["strand"]["count"] == 0
    doc = json.loads(
        (ROOT / "registry" / "bodyparts" / "hair.json").read_text(
            encoding="utf-8")
    )
    assert not [p for p in doc["parts"] if p.get("id") == "strand"]
```

Create `tests/test_draw_hands.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.engine import build_paths
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg(**hands):
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    if hands:
        cfg["hands"] = {**cfg["hands"], **hands}
    return cfg


def _hand_span(cfg):
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    wrist = s["wrist.L"].pos.z
    near = [v.x for p in build_paths(cfg, "office", "front", REG)
            for v in p.points if v.z < wrist and v.x < 0]
    return (max(near) - min(near)) if near else 0.0


def test_the_hands_block_declares_the_spec_parameters():
    hands = _cfg()["hands"]
    for key in ("finger_spread", "curl", "thumb"):
        assert key in hands, key


def test_the_preset_key_is_gone():
    hands = _cfg()["hands"]
    assert "preset" not in hands.get("left", {})
    assert "preset" not in hands.get("right", {})


def test_a_preset_key_is_rejected_by_schema():
    cfg = _cfg()
    cfg["hands"]["left"] = {"preset": "open_relaxed"}
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_a_missing_required_parameter_is_rejected():
    cfg = _cfg()
    del cfg["hands"]["curl"]
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "curl" in str(exc.value)


def test_finger_spread_widens_the_hand():
    assert _hand_span(_cfg(finger_spread=0.80)) > _hand_span(
        _cfg(finger_spread=0.05)
    )


def test_curl_changes_the_finger_geometry():
    open_ = build_paths(_cfg(curl=0.05), "office", "front", REG)
    closed = build_paths(_cfg(curl=0.90), "office", "front", REG)
    assert [tuple((v.x, v.z) for v in p.points) for p in open_] != [
        tuple((v.x, v.z) for v in p.points) for p in closed
    ]


def test_thumb_changes_only_the_thumb():
    a = build_paths(_cfg(thumb=0.10), "office", "front", REG)
    b = build_paths(_cfg(thumb=0.90), "office", "front", REG)
    assert len(a) == len(b)
    differing = sum(1 for pa, pb in zip(a, b) if pa.points != pb.points)
    assert 0 < differing <= 4, (
        f"{differing} paths changed; the thumb parameter should reach the "
        f"thumb blobs and few others"
    )


def test_the_hand_still_has_a_palm_and_five_digits():
    doc = json.loads(
        (ROOT / "registry" / "bodyparts" / "hand.json").read_text(
            encoding="utf-8")
    )
    assert len([p for p in doc["parts"] if p["prim"] == "blob"]) == 6


def test_the_hand_reads_at_animation_scale_or_the_reduction_is_recorded():
    doc = json.loads(
        (ROOT / "registry" / "bodyparts" / "hand.json").read_text(
            encoding="utf-8")
    )
    blobs = [p for p in doc["parts"] if p["prim"] == "blob"]
    if len(blobs) < 6:
        log = (ROOT / "docs" / "qa" / "sasha-emotions-iteration.md")
        assert log.exists() and "reduced-detail hand" in log.read_text(
            encoding="utf-8"), (
            "spec 12: a reduced-detail hand is the correct answer if one "
            "cannot be made to read, but it must be stated openly"
        )
```

- [ ] **Step 8: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_hair.py tests/test_draw_hands.py -v`
Expected: PASS.

The likely failure is `test_hair_does_not_cover_the_eyes`: the `fringe` control points reach
too low. Raise the `dv` values in `hair.json`'s fringe `pts`, or lower
`hair.parts.fringe.sweep`. **Do not weaken the assertion** — the old `LAYERS` comment said
"Hair sits BELOW head so the bob fill frames the face instead of covering it", which is the
problem this test encodes.

- [ ] **Step 9: Render and score the hair**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

`view_image renders/sasha/turnaround_office_front.png` and compare the hair against
`characters/sasha/front.jpeg`: parting, fringe sweep, the layered mass, and whether the
underside reads in the side view. Spec §4.3 lists all four as things the old schema could not
express.

Then check Tier B did not regress:

```bash
.venv/Scripts/python.exe -m pytest tests/test_reference_metrics.py -v
```

Hair is a large share of the silhouette, so the front IoU should **improve** here. If it
drops, the mass outline is wrong — tune `hair.parts.mass` rather than accepting it.

- [ ] **Step 10: Append the hair and hands rows to the iteration log**

In `docs/qa/sasha-emotions-iteration.md`, add:

```markdown
## Hair and hands (Task 10)

| # | Change | front IoU | side IoU | Hair reads | Hands read |
|---|---|---|---|---|---|
| 0 | cap-plus-polyline, before the part list | <fill> | <fill> | <fill> | <fill> |
| 1 | part list: mass, fringe, shadow, highlight | <fill> | <fill> | <fill> | <fill> |

**Reductions accepted:** <fill: per spec 12, any hand or hair detail deliberately simplified
rather than churned on, stated openly. "None" if none.>
```

- [ ] **Step 11: Regenerate golden, run everything, commit**

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
.venv/Scripts/python.exe -m pytest tests/ -v
```

Expected: PASS, no skips, no xfails. The golden files change substantially — hair is new
geometry — so review the diff for path count and layer assignment rather than coordinates.

```bash
git add registry/ pipeline/draw/ tests/ docs/qa/sasha-emotions-iteration.md
git commit -m "feat: hair as a part list, and parametric hands

The last two of spec 6.2's seven schema extensions. Hair becomes mass, fringe,
shadow and highlight built from the same primitives as everything else,
replacing the cap-plus-polyline model whose cap_top_z was an absolute
coordinate that only worked at head_count 6.0 — those keys are now schema
errors. The mass routes to back_hair and the fringe to front_hair via a
sub_layer key, which is what the no-op reorder block was trying to do. Hands
gain finger_spread, curl and thumb, so the dead 'preset: open_relaxed' is gone.
scale_from resolution is lifted out of face.py into engine.py so there is one
implementation.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 12: Update CHANGELOG and commit**

```
**<short-hash>** - Hair becomes a primitive part list on the back_hair and front_hair layers and hands gain finger_spread/curl/thumb, completing spec 6.2's seven schema extensions and making the cap-plus-polyline keys validation errors.
```

---

### Task 11: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`
- Modify: `CLAUDE.md` (Phase Status)

- [ ] **Step 1: Capture the numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
wc -l pipeline/character/infrastructure/gen_humanoid_template.py pipeline/character/infrastructure/assemble_characters.py
.venv/Scripts/python.exe -c "
import glob, json
print('emotion goldens:')
for f in sorted(glob.glob('tests/golden/draw/*emotion*.json')):
    print(' ', f, len(json.load(open(f))), 'paths')
"
.venv/Scripts/python.exe -c "
import glob, json
missing = []
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    if cfg.get('archetype') == 'humanoid' and 'emotions' not in cfg:
        missing.append(f)
print('humanoids without an emotions block:', missing or 'none')
"
```

- [ ] **Step 2: Confirm the bpy boundary held**

```bash
.venv/Scripts/python.exe -c "
import sys, pkgutil, importlib
import pipeline.draw
for m in pkgutil.walk_packages(pipeline.draw.__path__, 'pipeline.draw.'):
    if m.name.endswith('.adapter'):
        continue
    importlib.import_module(m.name)
assert 'bpy' not in sys.modules, sorted(x for x in sys.modules if 'bpy' in x)
print('face.py and the rest of pipeline/draw are still bpy-free')
"
```

- [ ] **Step 3: Mark Phase 4 done in the overview**

Change the Phase 4 row's Status to
`✅ Done — <N> tests pass, all six frames for sasha, emotions blocks for all <M> humanoids`.

- [ ] **Step 4: Commit and update CHANGELOG**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md CLAUDE.md
git commit -m "docs: mark Phase 4 face rig and emotions complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Phase 4 complete: nine-feature face rig, emotions as registry transforms, all six frames at the bar for sasha, emotions blocks generated for every humanoid, and the Python emotion constants deleted.
```

---

## Phase exit criteria

All must hold before Phase 5 starts.

Checked 2026-10-04 on `phase-4-face-rig`. *Met as amended* means a ruling in the SDD ledger
changed the criterion, and the amended form holds.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no skips, no xfails
      *Not met: 1619 passed, 0 skipped, 1 strict xfail. The xfail is the side palette gate
      (92.16 vs 54.21), which R8 added beyond this plan. It waits on suit shading in
      profile, a garment feature.*
- [x] `face` expands to the seven blocks and validates; an unknown proportion key is rejected
      *(the rejection was broken by a catch-all `patternProperties` and fixed in `f62f2a4`)*
- [x] Nine features emitted from six registry files, all on `face_base` / `face_features`
- [x] The `jaw` feature emits no `silhouette` or `contour` stroke, verified to fail if it does
- [x] No brow is wider than its eye, in any emotion
- [x] All six emotions emit the same path count and role sequence, and are geometrically
      distinct
- [x] No mouth shape name or emotion constant appears in `pipeline/draw/face.py`
- [x] Every humanoid registry file declares all six emotions; bots declare none
- [x] The generated blocks are not all identical
      *(only because sasha is tuned: the six generated legacy blocks all equal the default)*
- [x] Six emotion golden files committed, and the golden test proven to fail on a change
- [ ] Sasha's six emotion renders score ≥ 7.0 emotions and ≥ 8.0 technical, with
      `docs/qa/sasha-emotions-iteration.md` complete and no `<fill>` remaining
      *Not met. Emotions average 7.03 by the log and about 6.9 by the independent review,
      so they are at the bar, not clearly above it. Technical is 7.5 (reviewer ~7.0). The
      log is complete with no `<fill>`. The remaining gaps need face Python (R22).*
- [x] Front and side IoU at or above their Phase 3 thresholds *(front 0.8718, gate 0.85;
      side 0.8479, gate 0.84)*
- [x] `_EMOTION_SPECS`, `_resolve_emotion_spec` and `apply_emotion_specs` are deleted;
      `EMOTION_FRAME_MAP` still imports cleanly in `render_batch.py`
- [x] `hair` is a part list emitting to `back_hair` and `front_hair`; the `cap_top_z`,
      `cap_bottom_z`, `cap_half_w`, `highlight_pts` and duplicate-colour keys are
      validation errors
- [x] No front-hair part reaches below the eye line
- [x] `hands` declares `finger_spread`, `curl` and `thumb`, each reaching the geometry; the
      dead `preset` key is a validation error
- [x] `scale_from` has one implementation, in `pipeline/draw/engine.py`
      *Met as amended: the one implementation is `pipeline/draw/scaling.py` (`b5112c4`),
      shared by face, hair and hands.*
- [x] Front IoU improved or held after the hair part list landed *(0.8555 → 0.8718)*
- [x] `pipeline/draw/adapter.py` is still the only bpy importer under `pipeline/draw/`
- [x] No `grep` hit for `draw_face()` or `base_radius` in `.claude/skills/gp-stroke-geometry/`
- [x] `tests/test_debt_ratchet.py` — 3 passed
- [x] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 4 face rig)`
      *Met as amended: the header is `## 2026-10-03 (phase 4 face rig)` (R10). Three fix
      commits that had been missed were added in this record.*
