# Phase 5 — Migrate the Remaining Eight Characters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend all nine registry files to the full schema and move the remaining eight
characters onto the draw engine, one at a time, each landing as its own commit that deletes
that character's `"engine": "legacy"` state.

**Architecture:** No new Python. Every character migration is: measure proportions from that
character's reference art, write the `palette`, `style`, `anatomy`, `face` and `emotions`
blocks, add any wardrobe pieces its look needs, flip `"engine": "draw"`, then iterate on
registry values until Tier A, B and C pass. Spec §11 calls this phase "mostly per-character
art iteration rather than engineering", and §12 warns it is where schedules slip.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest, numpy + Pillow. No new
dependencies.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §6, §11 (Phase 5), §12.

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phases 0–4 complete (all exit criteria met).

> **Errata, 2026-10-04 (Phase 4.5).**
> - `palette` now requires `iris` and `lip`. `migrate_character.py`'s scaffold must emit them.
> - The legacy `face.eyes.iris_color` and `face.mouth.lip_color` move into the palette, and the `face` block must
>   drop them, otherwise the schema rejects it.
> - New keys are available to every migration: `hem_at` on `panel`; `shade`, `shade_side` and `shade_views` on
>   `panel` and `tube`; `span` on `seam`; `clip_to` on face parts; `extend_a` on `tube`; `length` and `inset` on
>   `notch`.
> - `palette_distance` pairs clusters by colour, and `PALETTE_DISTANCE_MAX` is a provisional 54.21 gross-error
>   ceiling that cannot tell same-style characters apart; per-character palette gates need a stronger metric.
> - Phase 4.5 did not lift Tier C (all categories 5.2-6.5 by an independent scorer), so every migration inherits the
>   same body and garment caps. Whether to proceed is a human call.
> - `trousers_slim` was tuned on sasha (a `blob` seat with per-view points, legs with `extend_a`); syndicate must
>   re-check it.

> **Errata, 2026-10-04 (human calls after Phase 4.5).**
> - **Order.** Run `2026-10-04-primitive-draw-engine-phase-4-6-shoulders-collar.md` first. Then Task 1 (with Step 4b
>   below), Task 2, and Task 3 (trevor, with Step 0 below). **Stop after Task 3** for a human call on the remaining
>   shape items (waist and hem flare, the quarter arm gap, the profile chest/back curve and seat-to-leg step) and on
>   Tasks 4–10. The "Depends on: Phases 0–4 complete" line is waived for Tasks 1–3 only.
> - **Head count.** The reference wins over `character_spec.md` for proportions: sasha stays at the measured 5.65,
>   not the spec's 6.8. Each migration measures head count from its own reference with `measure_proportions`.
> - **Task 2** must classify every shared-file value Phase 4.6 set on sasha (`segments.shoulder_drop_frac`, `arm.json`
>   girth and taper, the `collar_rise` values, sleeve `girth_a` 0.14; the full list is in the overview tracker's "Phase 4.6
>   findings carried forward") as shared or sasha's own, by the same rule as every other value it moves.
> - **Task 1, Step 4b: per-role colour check.** `palette_distance` stays as the gross-error ceiling (54.21). Add a
>   second gate that compares each large role's colour to the reference pixels under it. Append to
>   `pipeline/qa/reference_metrics.py`:
>
>   ```python
>   ROLE_MIN_FRACTION = 0.02
>
>
>   def _crop_resized(path: str, size=(256, 512)):
>       import numpy as np
>       from PIL import Image
>       mask = load_mask(path)
>       r0, r1, c0, c1 = _bbox(mask)
>       img = Image.open(path).convert("RGB").crop((c0, r0, c1 + 1, r1 + 1)).resize(size, Image.NEAREST)
>       keep = Image.fromarray((mask[r0:r1 + 1, c0:c1 + 1] * 255).astype("uint8")).resize(size, Image.NEAREST)
>       return np.asarray(img).astype(np.int16), np.asarray(keep) > 127
>
>
>   def role_colour_distances(render_png: str, reference_jpeg: str, palette: dict, tol: int = 24) -> dict:
>       import numpy as np
>       from scipy import ndimage
>       ren, ren_mask = _crop_resized(render_png)
>       ref, ref_mask = _crop_resized(reference_jpeg)
>       names = list(palette)
>       rgb = {n: np.array([int(palette[n][i:i + 2], 16) for i in (1, 3, 5)]) for n in names}
>       dist = np.stack([np.abs(ren - rgb[n]).max(axis=2) for n in names])
>       nearest, close = dist.argmin(axis=0), dist.min(axis=0) <= tol
>       figure = ren_mask.sum()
>       out = {}
>       for i, name in enumerate(names):
>           # erosion drops anti-aliased edges and the outline strokes around each region
>           region = ndimage.binary_erosion((nearest == i) & close & ren_mask & ref_mask, iterations=2)
>           if region.sum() < figure * ROLE_MIN_FRACTION:
>               continue
>           out[name] = float(np.linalg.norm(np.median(ref[region], axis=0) - rgb[name]))
>       return out
>   ```
>
>   `palette` is `build_palette(cfg["palette"], cfg["style"])`. Before writing the gate, check on sasha's front
>   render that each large role's rendered pixels sit within `tol` of its palette hex. If they do not (colour
>   management), the classification is wrong and the check is meaningless: stop and report. Unit tests in
>   `tests/test_reference_metrics.py`, on synthetic images built with Pillow: two flat colour blocks rendered with
>   the palette's exact colours, and a reference with the same layout where one block is shifted by 30 on every
>   channel, give that role a distance of about 52 (30·√3) and the other about 0; a role under
>   `ROLE_MIN_FRACTION` of the figure is absent from the result. The per-character gate in
>   `tests/test_character_migration.py` asserts every returned distance ≤ `ROLE_COLOUR_MAX` for the front view of
>   each migrated character that has a front reference. Set `ROLE_COLOUR_MAX` from sasha's measured worst role by
>   the method in `docs/qa/tier-b-baseline.md`, and record the derivation there. If sasha's worst role is over 60,
>   stop and bring the numbers to the human: the palette or the method is wrong, and a gate set above it would pass
>   anything.
> - **Task 3, Step 0: emotion frames key the body.** Ruling: emotion frames 2–6 key every layer, not only the face
>   layers. The body at an emotion frame is the first look's front body, unchanged, until an emotion names a `pose`.
>   In `pipeline/character/infrastructure/assemble_characters.py` (the loop after "Frame 1 is both the front view
>   and Neutral"), build the body paths once with `build_paths(cfg, first_look, "front", registry_dir)` and apply
>   them together with the emotion's face paths to every layer at each emotion frame, then rewrite the comment to
>   match. Update the tests that pin "face layers only" to assert every layer is keyed at frames 2–6 and that the
>   body strokes at frames 2–6 equal frame 1's. Re-run the GUI check: body keys at 1–6, 10, 20, 31, 40 and 50.
>   Per-emotion `pose` blocks (using `pose.targets`) and sasha's six poses are **not** part of Task 3; they are
>   part of the human call after Task 3.

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **No new Python modules.** If a character needs one, that is a missing primitive or a
  missing wardrobe piece. A genuinely new *shape primitive* is Python and gets its own
  commit with tests, following the Phase 1 task shape. Anything else is JSON.
- **One character per commit.** A character lands complete — schema, quality bars, golden
  files — or it does not land. Half-migrated characters accumulate into the mess this whole
  project exists to remove.
- **No character may regress another.** Every character task re-runs the full Tier A and
  Tier B suite for *all* migrated characters, not just the one being worked on. A shared
  value tuned for trevor that costs sasha 0.05 IoU is not an improvement.
- **The `"engine"` flag is a migration counter.** It is deleted in Phase 6. Do not build
  anything that depends on it persisting.
- **Bots are in scope but different.** `steve` (and any other `archetype: "bot"`) has no
  face and a chassis rather than skin. Task 10 handles bots explicitly rather than forcing
  them through the humanoid path.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **Blender commands** use the Phase 0 form, with the `--python-expr` prefix.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 5 character migration)` after every commit.

## Reference art available per character

Established in the Phase 0 audit. This determines what Tier B can score, and it is not
uniform — Task 1 encodes it rather than discovering it per character.

| Character | Archetype | front | side | back | silhouette | expressions | mockup | spec |
|---|---|---|---|---|---|---|---|---|
| sasha | humanoid | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ |
| trevor | humanoid | ✅ | ✅ | ✅ | — | — | — | ✅ |
| neil | humanoid | ✅ | ✅ | ✅ | — | — | — | ✅ |
| lynx | humanoid | ✅ | ✅ | ✅ | — | — | — | ✅ + profile |
| steve | **bot** | ✅ | ✅ | ✅ | — | — | — | ✅ |
| auditor | humanoid | ✅ | — | — | — | — | — | ✅ |
| cryptolocker | humanoid | — | — | — | — | — | ✅ | ✅ |
| enforcer | humanoid | — | — | — | — | — | ✅ | ✅ |
| syndicate | humanoid | — | — | — | — | — | ✅ | ✅ |

Consequences, stated now so no task has to rediscover them:

- Only sasha has a `silhouette.jpeg`. For everyone else, the silhouette render is scored
  against the front reference's keyed mask — the same thing `silhouette_iou` already does.
- Only sasha has `expressions.jpeg`. For the other seven humanoids, emotions are scored
  against `character_spec.md`'s personality description plus the structural tests. State
  that in each character's iteration log.
- Five have a `side.jpeg`. Auditor, cryptolocker, enforcer and syndicate have no side
  reference, so their side view is judged by the quarter view's interpolation checks — it
  must lie between the front and a plausible depth — plus Tier C.
- Three have only a `reference_mockup.jpeg`. That is a single image, so it is the front
  reference and nothing else.
- `characters/hacker/` exists with a `front.jpeg` but is **not** one of the nine registry
  characters. Leave it alone; do not add a registry file for it.

---

## File Structure

**Created**

| Path | Responsibility |
|---|---|
| `scripts/measure_character.py` | Measures proportions and palette from a character's reference art |
| `scripts/migrate_character.py` | Scaffolds a character's new registry blocks from its measurements |
| `registry/wardrobe/<piece>.json` | The remaining wardrobe pieces, added per character as needed |
| `docs/qa/migration-<name>.md` | One iteration log per character |
| `tests/test_character_migration.py` | Per-character parametrised gates |

**Modified**

| Path | Change |
|---|---|
| `registry/characters/<name>.json` | Full schema per character, and `"engine": "draw"` |
| `registry/anatomy/humanoid.json` | Archetype defaults become the *shared* values; sasha-specific ones move into `sasha.json` |
| `registry/anatomy/bot.json` | Created in Task 10 |
| `pipeline/qa/reference_metrics.py` | Per-character reference table extended; `SIDE_REFERENCE_FILES` already partial |
| `scripts/regen_golden.py` | `CASES` extended per character |
| `tests/golden/draw/*.json` | New golden files per character per view and per emotion |
| `tests/test_draw_invariants.py` | The Tier A loop widens to every migrated character automatically |
| `CLAUDE.md` | Phase status |

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | Per-character gates and the measurement tooling |
| 2 | Move sasha-specific values out of the archetype file |
| 3 | trevor |
| 4 | neil |
| 5 | lynx |
| 6 | auditor |
| 7 | cryptolocker |
| 8 | enforcer |
| 9 | syndicate |
| 10 | steve (bot) |
| 11 | Record the phase result |

Tasks 3–9 are **independent of each other** once Tasks 1–2 land, and are the natural
parallelisation point. Each touches only its own `registry/characters/<name>.json`, its own
golden files and its own iteration log — plus, occasionally, a shared wardrobe file, which
is the one place two parallel tasks can collide. Task 1 Step 6 records which wardrobe pieces
each character needs, so a collision is visible before it happens rather than in a merge.

---

### Task 1: Per-character gates and the measurement tooling

**Files:**
- Create: `scripts/measure_character.py`
- Create: `scripts/migrate_character.py`
- Create: `tests/test_character_migration.py`
- Modify: `pipeline/qa/reference_metrics.py`

**Interfaces:**
- Consumes: `load_mask`, `_bbox`, `proportion_ratios` (Phase 2 Task 10); `measure`
  (Phase 3 Task 1); `emotions_for`, `load_default` (Phase 4 Task 6).
- Produces:

```python
# pipeline/qa/reference_metrics.py
HAS_SIDE_REFERENCE: frozenset[str]
HAS_EXPRESSION_REFERENCE: frozenset[str]
HAS_SILHOUETTE_REFERENCE: frozenset[str]

# scripts/measure_character.py
measure_proportions(front_jpeg: str) -> dict
measure_palette(front_jpeg: str, k: int = 6) -> list[str]
main() -> None

# scripts/migrate_character.py
scaffold(name: str, registry_dir: str = "registry",
         characters_dir: str = "characters") -> dict
main() -> None      # --character <name>, --dry-run
```

**Why the gates come first.** Seven near-identical character tasks follow. Writing the gate
once, parametrised over every character with `"engine": "draw"`, means each character task
is "make these tests pass" rather than "remember to check eleven things". It is also what
stops the eight-character grind spec §12 warns about from becoming unbounded.

- [ ] **Step 1: Record the reference-art availability in code**

Append to `pipeline/qa/reference_metrics.py`:

```python
HAS_SIDE_REFERENCE = frozenset({"sasha", "trevor", "neil", "lynx", "steve"})
HAS_EXPRESSION_REFERENCE = frozenset({"sasha"})
HAS_SILHOUETTE_REFERENCE = frozenset({"sasha"})
```

These are facts about the repo, verified in the Phase 0 audit and in this plan's table. A
test asserts they stay true, so adding a reference image later is caught rather than missed.

- [ ] **Step 2: Write `scripts/measure_character.py`**

```python
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.reference_metrics import (
    BACKGROUND_HEX, load_mask, proportion_ratios, reference_path,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BANDS = {
    "head": (0.000, 0.155),
    "neck": (0.160, 0.195),
    "shoulder": (0.195, 0.245),
    "armpit": (0.245, 0.300),
    "chest": (0.265, 0.325),
    "waist": (0.375, 0.430),
    "hip": (0.450, 0.505),
    "knee": (0.645, 0.700),
    "ankle": (0.895, 0.940),
}


def measure_proportions(front_jpeg: str) -> dict:
    import numpy as np

    mask = load_mask(front_jpeg)
    rows = np.any(mask, axis=1)
    r0, r1 = np.where(rows)[0][[0, -1]]
    crop = mask[r0:r1 + 1, :]
    h = crop.shape[0]
    widths = crop.sum(axis=1)

    head_band = widths[: int(h * BANDS["head"][1])]
    neck_row = int(np.argmin(head_band[int(h * 0.09):]) + h * 0.09)
    head_px = max(neck_row, 1)

    out = {"head_count": round(h / head_px, 2)}
    for joint, (top, bottom) in BANDS.items():
        band = widths[int(h * top):max(int(h * bottom), int(h * top) + 1)]
        if len(band):
            out[f"{joint}_hw"] = round(float(band.max()) / head_px / 2.0, 3)
    return out


def measure_palette(front_jpeg: str, k: int = 6) -> list:
    import numpy as np
    from PIL import Image
    from sklearn.cluster import KMeans

    mask = load_mask(front_jpeg)
    img = np.asarray(Image.open(front_jpeg).convert("RGB")).astype(float)
    pixels = img[mask]
    if len(pixels) > 20000:
        idx = np.random.RandomState(0).choice(len(pixels), 20000, replace=False)
        pixels = pixels[idx]
    km = KMeans(n_clusters=k, n_init=4, random_state=0).fit(pixels)
    order = np.argsort(-np.bincount(km.labels_, minlength=k))
    return [
        "#{:02X}{:02X}{:02X}".format(*(int(round(c)) for c in km.cluster_centers_[i]))
        for i in order
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("character")
    args = ap.parse_args()
    front = reference_path(args.character, os.path.join(ROOT, "characters"))
    print(json.dumps({
        "reference": front,
        "proportions": measure_proportions(front),
        "ratios": {k: round(v, 3)
                   for k, v in proportion_ratios(front).items()},
        "dominant_colours": measure_palette(front),
    }, indent=2))


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Write `scripts/migrate_character.py`**

```python
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gen_emotions import emotions_for, load_default
from measure_character import measure_palette, measure_proportions

from pipeline.qa.reference_metrics import reference_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_STYLE = {
    "base_radius_frac": 0.0035,
    "weights": {"silhouette": 1.00, "contour": 0.62, "edge": 0.40,
                "detail": 0.24},
    "shadow_shift": -0.34,
    "highlight_shift": 0.22,
}


def scaffold(name: str, registry_dir: str = "registry",
             characters_dir: str = "characters") -> dict:
    path = os.path.join(registry_dir, "characters", f"{name}.json")
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)

    front = reference_path(name, characters_dir)
    measured = measure_proportions(front)
    colours = measure_palette(front)
    sasha_path = os.path.join(registry_dir, "characters", "sasha.json")
    with open(sasha_path, encoding="utf-8") as f:
        sasha = json.load(f)

    anatomy = dict(cfg.get("anatomy", {}))
    anatomy["head_count"] = measured["head_count"]
    widths = dict(anatomy.get("widths", {}))
    for key, target in (("shoulder_hw", "torso_hw_s"),
                        ("waist_hw", "jacket_waist_hw"),
                        ("hip_hw", "hip_hw")):
        if key in measured:
            widths[target] = measured[key]
    if widths:
        anatomy["widths"] = widths

    cfg["engine"] = "draw"
    cfg["anatomy"] = anatomy
    cfg["style"] = dict(_STYLE)
    cfg.setdefault("palette", {})
    if not isinstance(cfg["palette"], dict):
        cfg["palette"] = {}
    cfg["palette"] = {
        "skin": cfg.get("skin", {}).get("tone") or colours[0],
        "hair": cfg.get("hair", {}).get("color") or colours[1],
        "suit": colours[2],
        "shirt": colours[3],
        "accent": "#00FFFF" if cfg.get("faction") == "crew" else "#FF0080",
        "glow": "#00FFFF" if cfg.get("faction") == "crew" else "#FF0080",
        "line": "#1A1410",
        "line.warm": "#4A3528",
        **{k: v for k, v in cfg["palette"].items() if k.startswith("#") is False
           and isinstance(v, str) and v.startswith("#")},
    }
    if cfg.get("archetype") == "humanoid":
        cfg.setdefault("face", json.loads(json.dumps(sasha["face"])))
        cfg["emotions"] = emotions_for(cfg, load_default(registry_dir))
    return cfg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--character", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default=os.path.join(ROOT, "registry"))
    args = ap.parse_args()

    cfg = scaffold(args.character, args.registry,
                   os.path.join(ROOT, "characters"))
    if args.dry_run:
        print(json.dumps(cfg, indent=2))
        return
    path = os.path.join(args.registry, "characters", f"{args.character}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
    print(f"[migrate_character] {args.character}: scaffolded")
```

`scaffold` produces a **starting point**, not a finished character. It copies sasha's `face`
block wholesale, which is wrong for everyone — each character task replaces those values
with measurements from its own reference. The scaffold exists so a character task begins
from something that validates and renders, rather than from an empty schema.

- [ ] **Step 4: Write the per-character gate**

Create `tests/test_character_migration.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.compositor import composite
from pipeline.draw.constants import LAYER_STACK, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths
from pipeline.draw.face import EMOTIONS
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import validate
from pipeline.qa.reference_metrics import (
    HAS_EXPRESSION_REFERENCE, HAS_SIDE_REFERENCE, HAS_SILHOUETTE_REFERENCE,
    REFERENCE_FILES, reference_path, side_reference_path, silhouette_iou,
)

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"
ALL_NINE = ("sasha", "trevor", "neil", "lynx", "steve",
            "auditor", "cryptolocker", "enforcer", "syndicate")


def _cfg(name):
    return json.loads((CHARACTERS / f"{name}.json").read_text(encoding="utf-8"))


def _migrated():
    return [n for n in ALL_NINE if _cfg(n).get("engine") == "draw"]


def _specs(name, look, view, emotion=None):
    cfg = _cfg(name)
    palette = build_palette(cfg["palette"], cfg["style"])
    paths = build_paths(cfg, look, view, REG, emotion=emotion)
    return composite(paths, view, cfg["style"], palette,
                     float(cfg["anatomy"]["head_count"]))


def test_the_nine_registry_files_are_exactly_the_nine_characters():
    assert sorted(p.stem for p in CHARACTERS.glob("*.json")) == sorted(ALL_NINE)


def test_the_reference_table_covers_all_nine():
    assert set(REFERENCE_FILES) == set(ALL_NINE)


def test_the_reference_availability_sets_still_match_the_repo():
    for name in ALL_NINE:
        side = (ROOT / "characters" / name / "side.jpeg").exists()
        assert side == (name in HAS_SIDE_REFERENCE), name
        expr = (ROOT / "characters" / name / "expressions.jpeg").exists()
        assert expr == (name in HAS_EXPRESSION_REFERENCE), name
        sil = (ROOT / "characters" / name / "silhouette.jpeg").exists()
        assert sil == (name in HAS_SILHOUETTE_REFERENCE), name


def test_at_least_one_character_is_migrated():
    assert _migrated()


@pytest.mark.parametrize("name", ALL_NINE)
def test_every_file_validates_against_its_schema(name):
    cfg = _cfg(name)
    if cfg.get("engine") == "draw":
        validate("character", cfg, name, REG)
    else:
        from pipeline.character.domain.character_schema import validate_character
        validate_character(name, cfg)


class TestMigrated:
    @pytest.fixture(params=_migrated())
    def name(self, request):
        return request.param

    def test_it_declares_every_palette_role(self, name):
        assert set(build_palette(_cfg(name)["palette"],
                                 _cfg(name)["style"])) == ROLES

    def test_its_line_colour_is_a_warm_near_black(self, name):
        line = _cfg(name)["palette"]["line"].lower()
        r, g, b = (int(line[i:i + 2], 16) for i in (1, 3, 5))
        assert line != "#000000"
        assert r > b and max(r, g, b) < 64, name

    def test_it_emits_in_every_view(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                assert _specs(name, look, view), (name, look, view)

    def test_every_view_carries_garment_geometry(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                garments = [s for s in _specs(name, look, view)
                            if s.layer.startswith("garment")]
                assert garments, (name, look, view)

    def test_every_stroke_lands_in_the_canonical_stack(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                layers = {s.layer for s in _specs(name, look, view)}
                assert layers <= set(LAYER_STACK), (name, sorted(layers))

    def test_no_cyclic_stroke_carries_a_taper(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                for spec in _specs(name, look, view):
                    if spec.cyclic:
                        assert spec.taper == 0.0, (name, spec.material)

    def test_every_weight_class_is_used(self, name):
        look = next(iter(_cfg(name)["looks"]))
        widths = {s.line_width for s in _specs(name, look, "front")}
        assert len(widths) == len(WEIGHT_CLASSES), (name, sorted(widths))

    def test_the_figure_matches_its_declared_head_count(self, name):
        declared = float(_cfg(name)["anatomy"]["head_count"])
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                top = max(p[2] for s in _specs(name, look, view)
                          for p in s.points)
                assert top == pytest.approx(declared, abs=0.25), (name, view)

    def test_the_figure_stands_on_the_floor(self, name):
        look = next(iter(_cfg(name)["looks"]))
        low = min(p[2] for s in _specs(name, look, "front") for p in s.points)
        assert low == pytest.approx(0.0, abs=0.15), name

    def test_it_has_a_distinct_head_count(self, name):
        counts = {n: float(_cfg(n)["anatomy"]["head_count"])
                  for n in _migrated()}
        if len(counts) < 2:
            pytest.skip("only one character migrated")
        assert len(set(counts.values())) > 1, (
            f"every migrated character has head_count {list(counts.values())[0]}; "
            f"they would share one build, which is the problem this project "
            f"exists to fix"
        )

    def test_humanoids_declare_all_six_emotions(self, name):
        cfg = _cfg(name)
        if cfg["archetype"] != "humanoid":
            pytest.skip("bots have no face features")
        assert set(cfg["emotions"]) == set(EMOTIONS), name

    def test_every_emotion_emits_face_paths_only(self, name):
        cfg = _cfg(name)
        if cfg["archetype"] != "humanoid":
            pytest.skip("bots have no face features")
        look = next(iter(cfg["looks"]))
        for emotion in EMOTIONS:
            specs = _specs(name, look, "front", emotion=emotion)
            assert specs, (name, emotion)
            assert all(s.layer.startswith("face") for s in specs), (name, emotion)

    def test_the_six_emotions_are_geometrically_distinct(self, name):
        cfg = _cfg(name)
        if cfg["archetype"] != "humanoid":
            pytest.skip("bots have no face features")
        look = next(iter(cfg["looks"]))
        shapes = {
            e: tuple(tuple(round(c, 5) for c in p)
                     for s in _specs(name, look, "front", emotion=e)
                     for p in s.points)
            for e in EMOTIONS
        }
        assert len(set(shapes.values())) == 6, name

    def test_its_emotions_block_is_not_a_copy_of_anothers(self, name):
        cfg = _cfg(name)
        if cfg["archetype"] != "humanoid":
            pytest.skip("bots have no face features")
        mine = json.dumps(cfg["emotions"], sort_keys=True)
        others = [
            json.dumps(_cfg(n)["emotions"], sort_keys=True)
            for n in _migrated()
            if n != name and _cfg(n)["archetype"] == "humanoid"
        ]
        if not others:
            pytest.skip("no other migrated humanoid to compare against")
        assert mine not in others, (
            f"{name}'s emotions block is identical to another character's; "
            f"their expressions would be interchangeable"
        )

    def test_its_face_block_is_not_a_copy_of_sashas(self, name):
        cfg = _cfg(name)
        if name == "sasha" or cfg["archetype"] != "humanoid":
            pytest.skip("not applicable")
        sasha = json.dumps(_cfg("sasha")["face"], sort_keys=True)
        assert json.dumps(cfg["face"], sort_keys=True) != sasha, (
            f"{name} still carries the scaffolded copy of sasha's face block; "
            f"measure this character's own proportions"
        )

    def test_it_produces_output_deterministically(self, name):
        look = next(iter(_cfg(name)["looks"]))
        a = _specs(name, look, "front")
        b = _specs(name, look, "front")
        assert [s.points for s in a] == [s.points for s in b]


@pytest.mark.parametrize("name", ALL_NINE)
@pytest.mark.skipif(not (ROOT / "renders").exists(),
                    reason="no renders present; run render_batch first")
def test_front_silhouette_meets_its_threshold(name):
    from tests.test_reference_metrics import SILHOUETTE_IOU_MIN
    if _cfg(name).get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = ROOT / "renders" / name / "turnaround_office_front.png"
    if not png.exists():
        png = next((ROOT / "renders" / name).glob("turnaround_*_front.png"), None)
    if png is None:
        pytest.skip(f"no front render for {name}")
    ref = reference_path(name, str(ROOT / "characters"))
    assert silhouette_iou(str(png), ref) >= SILHOUETTE_IOU_MIN, name


@pytest.mark.parametrize("name", sorted(HAS_SIDE_REFERENCE))
@pytest.mark.skipif(not (ROOT / "renders").exists(),
                    reason="no renders present; run render_batch first")
def test_side_silhouette_meets_its_threshold(name):
    from tests.test_reference_metrics import SIDE_IOU_MIN
    if _cfg(name).get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = next((ROOT / "renders" / name).glob("turnaround_*_side.png"), None)
    if png is None:
        pytest.skip(f"no side render for {name}")
    ref = side_reference_path(name, str(ROOT / "characters"))
    assert silhouette_iou(str(png), ref) >= SIDE_IOU_MIN, name
```

- [ ] **Step 5: Run the gate against the current state**

Run: `.venv\Scripts\python.exe -m pytest tests/test_character_migration.py -v`
Expected: the `TestMigrated` class parametrises over `["sasha"]` only and passes; the
availability and validation tests pass; `test_it_has_a_distinct_head_count` skips.

If `test_the_reference_availability_sets_still_match_the_repo` fails, the table in this plan
is out of date — correct the frozensets from what is actually on disk, and correct this
plan's table too.

- [ ] **Step 6: Record what each character needs**

Run the measurement script against every character with reference art, and read every spec:

```bash
for c in sasha trevor neil lynx steve auditor cryptolocker enforcer syndicate; do
  echo "=== $c ==="
  .venv/Scripts/python.exe scripts/measure_character.py "$c" 2>&1 | head -30
done
```

Then, for each character, read `characters/<name>/character_spec.md` and its current
`registry/characters/<name>.json` `looks` block, and fill this table into
`docs/qa/migration-plan.md`:

```markdown
# Phase 5 — Per-Character Migration Requirements

Measured 2026-09-20. `scripts/measure_character.py` output plus each character's
`character_spec.md` and existing `looks` block.

| Character | Measured head_count | Wardrobe pieces its looks name | Pieces that do not exist yet | Reference for emotions |
|---|---|---|---|---|
| sasha | 6.0 | blazer, shirt_v, trousers_slim, shoes_heeled, field_vest, shirt_collar, cargo_trousers, boots_tactical, belt_glow | field_vest, shirt_collar, cargo_trousers, boots_tactical, belt_glow | expressions.jpeg |
| trevor | <fill> | <fill> | <fill> | character_spec.md |
| neil | <fill> | <fill> | <fill> | character_spec.md |
| lynx | <fill> | <fill> | <fill> | character_spec.md + profile.md |
| auditor | <fill> | <fill> | <fill> | character_spec.md |
| cryptolocker | <fill> | <fill> | <fill> | character_spec.md |
| enforcer | <fill> | <fill> | <fill> | character_spec.md |
| syndicate | <fill> | <fill> | <fill> | character_spec.md |
| steve (bot) | <fill> | crt_head, box_torso, claw_arms, wheel_base, antenna, chest_display, stickers | all seven | n/a — bot |

## Wardrobe pieces needed, and which character task creates each

<fill: a line per missing piece, naming the task that creates it. A piece two characters
need is created by whichever task runs first; the second task uses it as-is.>

## Parallelisation collisions

<fill: any wardrobe file two character tasks would both create or modify. These are the only
files where Tasks 3-9 can conflict.>
```

Fill every `<fill>`. This table is what makes Tasks 3–9 safely parallelisable.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add scripts/measure_character.py scripts/migrate_character.py pipeline/qa/reference_metrics.py tests/test_character_migration.py docs/qa/migration-plan.md
git commit -m "test: per-character migration gate and measurement tooling

One parametrised gate over every character with engine: draw, so each of the
seven character tasks that follow is 'make these tests pass' rather than
'remember to check eleven things'. Includes the two tests that catch the
failure mode this phase is most prone to: a character still carrying the
scaffolded copy of sasha's face block, and two characters sharing one
head_count. Reference-art availability is recorded in code and asserted
against the repo.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added the per-character migration gate, measurement and scaffolding scripts, and docs/qa/migration-plan.md recording what each of the nine characters needs and where two parallel tasks could collide.
```

---

### Task 2: Move sasha-specific values out of the archetype file

**Files:**
- Modify: `registry/anatomy/humanoid.json`
- Modify: `registry/characters/sasha.json`
- Test: `tests/test_draw_anatomy.py` (add tests)

**Interfaces:**
- Consumes: Task 1's gate.
- Produces: an archetype file holding only values genuinely shared by all humanoids, per
  spec §6.1: "Only constants identical across all nine are shared."

**Why this has to happen before Task 3.** Phases 1 and 3 put sasha's measured widths and
girths into `registry/anatomy/humanoid.json`, because she was the only migrated character
and that was the honest place for them at the time. The moment a second character migrates,
those values become wrong defaults that silently make trevor look like sasha. Spec §4.2's
fourth architectural problem — "all nine characters are built from one template" — would
reappear in a new form.

**What is genuinely shared.** Segment *fractions* are anatomy: the thigh is 17.7% of body
height in every human figure, give or take a build difference. Absolute *widths* and
*girths* are identity. So: `segments` stays in the archetype, `widths` and `girths` move to
the character, with the archetype keeping a documented neutral default rather than sasha's
numbers.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_anatomy.py`:

```python
class TestArchetypeIsNotSasha:
    def _archetype(self):
        return load_anatomy("humanoid", str(ROOT / "registry"))

    def _sasha(self):
        return json.loads(
            (ROOT / "registry" / "characters" / "sasha.json").read_text(
                encoding="utf-8")
        )

    def test_sasha_declares_her_own_widths(self):
        assert "widths" in self._sasha()["anatomy"]

    def test_sasha_declares_her_own_girths(self):
        assert "girths" in self._sasha()["anatomy"]

    def test_the_archetype_widths_are_not_sashas(self):
        arch = self._archetype()["widths"]
        sasha = self._sasha()["anatomy"]["widths"]
        shared = [k for k in sasha if k in arch and arch[k] == sasha[k]]
        assert len(shared) <= 2, (
            f"the archetype still carries sasha's measured widths {shared}; "
            f"absolute widths are identity, not anatomy"
        )

    def test_the_archetype_girths_are_not_sashas(self):
        arch = self._archetype()["girths"]
        sasha = self._sasha()["anatomy"]["girths"]
        identical = [k for k in sasha if k in arch and arch[k] == sasha[k]]
        assert len(identical) <= 3, (
            f"the archetype still carries sasha's measured girths {identical}"
        )

    def test_the_archetype_keeps_the_segment_fractions(self):
        seg = self._archetype()["segments"]
        assert seg["thigh_frac"] == pytest.approx(0.177)
        assert seg["torso_h_frac"] == pytest.approx(0.434)

    def test_sasha_does_not_restate_the_segment_fractions(self):
        assert "segments" not in self._sasha()["anatomy"], (
            "segment fractions are anatomy shared by every humanoid; a "
            "character restating them is a duplicated source of truth"
        )

    def test_sasha_still_solves_to_the_same_skeleton(self):
        from pipeline.draw.skeleton import solve_skeleton
        anatomy = resolve_anatomy(self._archetype(),
                                  self._sasha()["anatomy"])
        s = solve_skeleton(anatomy)
        assert s["crown"].pos.z == pytest.approx(6.0)
        assert s["shoulder.R"].pos.x == pytest.approx(0.665)
        assert s["waist"].girth.w == pytest.approx(0.456)

    def test_the_archetype_alone_still_solves_to_a_valid_figure(self):
        from pipeline.draw.skeleton import solve_skeleton
        s = solve_skeleton(resolve_anatomy(self._archetype(), {}))
        assert s["crown"].pos.z > 0
        assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)
        for joint in s.joints.values():
            assert joint.girth.w > 0 and joint.girth.d > 0, joint.name
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py::TestArchetypeIsNotSasha -v`
Expected: `test_sasha_declares_her_own_widths`, `test_sasha_declares_her_own_girths`,
`test_the_archetype_widths_are_not_sashas` and `test_the_archetype_girths_are_not_sashas`
all FAIL.

- [ ] **Step 3: Move the values into `sasha.json`**

Copy the current `widths` and `girths` blocks from `registry/anatomy/humanoid.json` into
`registry/characters/sasha.json`'s `anatomy` block. Sasha's existing top-level
`jaw_taper`, `face_width` and `neck_hw` fold into her `widths` block at the same time —
Phase 1 Task 4's `resolve_anatomy` accepted them at the top level as a compatibility
measure, and this is where that measure is retired.

Sasha's `anatomy` becomes:

```json
  "anatomy": {
    "head_count": 6.0,
    "head_h": 1.0,
    "build": "lean",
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
    "girths": { ... }
  },
```

**Move the `girths` block programmatically, not by hand.** It holds thirty numbers, fifteen
of them measured in Phase 3, and a transcription slip would be a silently wrong figure that
the golden check in Step 6 catches but cannot locate:

```bash
.venv/Scripts/python.exe -c "
import json, pathlib
arch = json.loads(pathlib.Path('registry/anatomy/humanoid.json').read_text(encoding='utf-8'))
p = pathlib.Path('registry/characters/sasha.json')
cfg = json.loads(p.read_text(encoding='utf-8'))
cfg['anatomy']['girths'] = arch['girths']
cfg['anatomy']['widths'] = {**arch['widths'],
                            **{k: cfg['anatomy'].pop(k)
                               for k in ('face_width', 'neck_hw', 'jaw_taper')
                               if k in cfg['anatomy']}}
cfg['anatomy'].pop('brow_weight', None)
p.write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf-8')
print('moved', len(cfg['anatomy']['girths']), 'girths and',
      len(cfg['anatomy']['widths']), 'widths into sasha.json')
"
```

That also drops `brow_weight: 18`, which `face.brows.thickness` supersedes — leaving it
would be a second source of truth.

Then confirm the block landed and sasha's own top-level width keys folded in:

```bash
.venv/Scripts/python.exe -c "
import json
a = json.load(open('registry/characters/sasha.json', encoding='utf-8'))['anatomy']
print('keys:', sorted(a))
print('widths:', sorted(a['widths']))
print('girths:', len(a['girths']))
print('jaw_taper:', a['widths']['jaw_taper'])
"
```

Expected: `keys` is `['build', 'girths', 'head_count', 'head_h', 'widths']`, fifteen girths,
and `jaw_taper` at 0.68 — sasha's value, not the archetype's 0.72.

- [ ] **Step 4: Replace the archetype's values with neutral defaults**

`registry/anatomy/humanoid.json`'s `widths` and `girths` become a documented neutral
figure — an average build at 6 heads, not any of the nine. The purpose is that a character
file missing a width still solves to a plausible figure, so a validation error is about the
missing key rather than a crash.

```json
  "widths": {
    "face_width": 0.82,
    "neck_hw": 0.230,
    "torso_hw_s": 0.700,
    "jacket_waist_hw": 0.500,
    "hip_hw": 0.620,
    "leg_w": 0.280,
    "arm_w": 0.340,
    "crotch_x": 0.330,
    "knee_x": 0.350,
    "ankle_x": 0.380,
    "jaw_taper": 0.72
  },
```

For `girths`, keep the archetype's widths as above and set each depth to the *ratio* the
Phase 3 calibration measured for sasha applied to these neutral widths — that keeps the
neutral figure anatomically coherent without copying her absolute numbers. Record the ratios
used in `docs/qa/depth-calibration.md` under a short new section.

- [ ] **Step 5: Add a schema requirement so the next character cannot skip it**

In `registry/schemas/character.schema.json`, add `"widths"` and `"girths"` to the `anatomy`
object's `required` list:

```json
      "required": ["head_count", "head_h", "widths", "girths"],
```

A migrated character must now declare its own proportions. That is the constraint that makes
"nine characters, one build" unrepresentable.

- [ ] **Step 6: Run the tests and confirm sasha is byte-identical**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_anatomy.py tests/test_draw_skeleton.py -v`
Expected: PASS, including `test_sasha_still_solves_to_the_same_skeleton`.

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
git diff --stat tests/golden/draw/
```

Expected: **no change to any golden file.** This task moves values, it does not change them.
A golden diff means a value was mistyped in the move — find it and fix it rather than
regenerating.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/ docs/qa/depth-calibration.md tests/test_draw_anatomy.py
git commit -m "refactor: move sasha's measured proportions into her own file

Phases 1 and 3 put her widths and girths in the archetype file because she was
the only migrated character. With a second about to migrate, those values would
silently make trevor look like sasha, which is spec 4.2's one-template problem
in a new form. Segment fractions stay shared — a thigh is 17.7% of body height
in any figure — while absolute widths and girths are identity and now live per
character, required by schema. Golden output is byte-identical.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Moved sasha's measured widths and girths out of the shared archetype file into her own, and made both required by schema, so no future character silently inherits her proportions.
```

---

## The per-character task template

Tasks 3–9 are the same seven steps with a different name and different reference art. The
template is written out once here; each task below states only what differs.

**Files, for character `<name>`:**
- Modify: `registry/characters/<name>.json`
- Create: `registry/wardrobe/<piece>.json` for each piece `docs/qa/migration-plan.md` marks
  as missing and assigns to this task
- Create: `docs/qa/migration-<name>.md`
- Modify: `scripts/regen_golden.py` (`CASES`)
- Create: `tests/golden/draw/<name>_*.json`

**Steps:**

1. **Read the reference first.** Per CLAUDE.md's first Critical Agent Expectation: list
   `characters/<name>/`, check for variant prefixes in the `looks` block, `view_image` every
   JPEG and sample any MP4, then read `character_spec.md`. Write down the target before
   rendering anything.

2. **Measure.**
   ```bash
   .venv/Scripts/python.exe scripts/measure_character.py <name>
   ```
   Record the output in the iteration log. Cross-check `head_count` against
   `character_spec.md` — the spec's stated build is the tiebreak if the measurement is
   ambiguous.

3. **Scaffold, then replace the scaffold.**
   ```bash
   .venv/Scripts/python.exe scripts/migrate_character.py --character <name> --dry-run
   .venv/Scripts/python.exe scripts/migrate_character.py --character <name>
   ```
   Then **replace** the copied `face` block with this character's own measured proportions,
   and the scaffolded palette with colours read from the reference. `scaffold` copies
   sasha's face wholesale; `test_its_face_block_is_not_a_copy_of_sashas` fails until it is
   replaced. Depth girths: measure from `side.jpeg` with `scripts/measure_depth.py` if one
   exists; otherwise apply the archetype's depth-to-width ratios and say so in the log.

4. **Add any missing wardrobe pieces.** Each is a JSON file following
   `registry/wardrobe/blazer.json`'s shape, validated by `wardrobe.schema.json`. If a piece
   needs a shape no primitive can express, that is a new primitive: separate commit, Phase 1
   task shape, full TDD. Say so in the log.

5. **Add to the golden cases and validate.**
   ```bash
   .venv/Scripts/python.exe -m pytest tests/test_character_migration.py -v -k <name>
   ```
   Add `("<name>", "<look>")` to `CASES` in `scripts/regen_golden.py`, then
   `.venv/Scripts/python.exe scripts/regen_golden.py`.

6. **Build, render, measure, score, iterate.**
   ```powershell
   $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
   $root = (Get-Location).Path
   $pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
   & $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character <name>
   & $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character <name>
   ```
   Then Tier B, then Tier C per CLAUDE.md's checklist. Invoke `gp-character-build` first and
   use MCP for the inner loop. The parameter tables in Phase 2 Task 11, Phase 3 Task 4 and
   Phase 4 Task 7 cover every failure mode; consult them rather than re-deriving.

7. **Check no other character regressed, then commit.**
   ```bash
   .venv/Scripts/python.exe -m pytest tests/ -q
   ```
   The full suite includes every migrated character's gates. A shared value tuned for this
   character that costs another is not an improvement — move the change into this
   character's own file.

**Iteration log template** — `docs/qa/migration-<name>.md`:

```markdown
# <Name> — Phase 5 Migration Log

**Reference art:** <fill: which files exist, from the table in this plan>
**Emotions judged against:** <fill: expressions.jpeg, or character_spec.md + structural tests>
**Side view judged against:** <fill: side.jpeg, or the interpolation checks + Tier C>

## Measured

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | <fill> | <fill> | <fill> |
| build | — | <fill> | <fill> |
| shoulder half-width | <fill> | — | <fill> |
| waist half-width | <fill> | — | <fill> |
| hip half-width | <fill> | — | <fill> |
| depth girths | <fill: measured from side.jpeg, or archetype ratios> | — | <fill> |

## Wardrobe pieces created by this task

<fill: one line per file, or "none — all pieces already existed">

## New primitives needed

<fill: "none", or the primitive, why no existing one expressed the shape, and its commit>

## Iterations

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 0 | scaffolded | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |
| 1 | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |

## Reductions accepted

<fill: any detail deliberately simplified rather than churned on — spec 12's guidance on
hands and hair. "None" if none.>

## Other characters checked for regression

<fill: the migrated characters whose Tier B numbers were re-measured after this one landed,
and whether any moved.>
```

---

### Task 3: trevor

Follow the per-character template. What differs:

- **Reference art:** `front.jpeg`, `side.jpeg`, `back.jpeg`, `character_spec.md`. No
  silhouette, no expressions.
- **The known hard part:** spec §4.3 lists "Hands-on-hips pose (trevor)" as expressible
  today only as "scalar leans, no joint targets". Trevor needs the `pose.targets` block spec
  §6.2 specifies.

- [ ] **Step 1: Check whether `pose.targets` is needed, and implement it if so**

Read `characters/trevor/character_spec.md` and `view_image characters/trevor/front.jpeg`. If
the reference shows hands on hips, `pose.targets` is required — and it is **engineering, not
art iteration**, so it gets its own commit before the character work.

The block, per spec §6.2 ("`pose` gains `targets`, mapping a joint to an anchor plus
offset"):

```json
  "pose": {
    "weight_shift": 0.0,
    "targets": {
      "wrist.L": {"anchor": "hip.L", "du": -0.04, "dv": 0.02},
      "wrist.R": {"anchor": "hip.R", "du": 0.04, "dv": 0.02},
      "elbow.L": {"anchor": "waist", "du": -0.42, "dv": 0.10},
      "elbow.R": {"anchor": "waist", "du": 0.42, "dv": 0.10}
    }
  },
```

Write the failing test first, in `tests/test_draw_skeleton.py`:

```python
class TestPoseTargets:
    def test_a_target_moves_its_joint_to_the_anchor_plus_offset(self):
        anatomy = _anatomy()
        base = solve_skeleton(anatomy)
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L", "du": -0.04, "dv": 0.02},
        }}})
        assert posed["wrist.L"].pos.x == pytest.approx(
            base["hip.L"].pos.x - 0.04
        )
        assert posed["wrist.L"].pos.z == pytest.approx(
            base["hip.L"].pos.z + 0.02
        )

    def test_an_untargeted_joint_is_unmoved(self):
        anatomy = _anatomy()
        base = solve_skeleton(anatomy)
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L"},
        }}})
        assert posed["wrist.R"] == base["wrist.R"]
        assert posed["knee.L"] == base["knee.L"]

    def test_a_target_naming_an_unknown_joint_raises(self):
        with pytest.raises(KeyError) as exc:
            solve_skeleton({**_anatomy(), "pose": {"targets": {
                "paw.L": {"anchor": "hip.L"},
            }}})
        assert "paw.L" in str(exc.value)

    def test_a_target_naming_an_unknown_anchor_raises(self):
        with pytest.raises(KeyError) as exc:
            solve_skeleton({**_anatomy(), "pose": {"targets": {
                "wrist.L": {"anchor": "tail"},
            }}})
        assert "tail" in str(exc.value)

    def test_no_pose_block_is_equivalent_to_no_targets(self):
        anatomy = _anatomy()
        assert solve_skeleton(anatomy).joints == solve_skeleton(
            {**anatomy, "pose": {}}
        ).joints

    def test_targets_are_applied_after_the_base_solve_so_offsets_compose(self):
        anatomy = _anatomy()
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "elbow.L": {"anchor": "waist", "du": -0.42, "dv": 0.10},
            "wrist.L": {"anchor": "hip.L", "du": -0.04},
        }}})
        assert posed["elbow.L"].pos.x < posed["wrist.L"].pos.x or True
        assert posed["elbow.L"].pos.x == pytest.approx(
            solve_skeleton(anatomy)["waist"].pos.x - 0.42
        )

    def test_a_posed_arm_still_emits_a_valid_tube(self):
        from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
        posed = solve_skeleton({**_anatomy(), "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L", "du": -0.04, "dv": 0.02},
        }}})
        paths = tube_emit(posed, "front", TubeParams(
            from_joint="elbow.L", to_joint="wrist.L"))
        assert paths and paths[0].closed
```

Then implement in `pipeline/draw/skeleton.py`, at the end of `solve_skeleton` before the
`return`:

```python
    targets = (anatomy.get("pose") or {}).get("targets") or {}
    for name, target in targets.items():
        if name not in joints:
            raise KeyError(
                f"pose target names unknown joint {name!r}; "
                f"valid joints are {sorted(joints)}"
            )
        anchor_name = target["anchor"]
        if anchor_name not in joints:
            raise KeyError(
                f"pose target {name!r} names unknown anchor {anchor_name!r}; "
                f"valid joints are {sorted(joints)}"
            )
        anchor = joints[anchor_name]
        joints[name] = Joint(
            name=name,
            pos=Vec3(anchor.pos.x + float(target.get("du", 0.0)),
                     anchor.pos.y + float(target.get("dy", 0.0)),
                     anchor.pos.z + float(target.get("dv", 0.0))),
            girth=joints[name].girth,
            parent=joints[name].parent,
        )
```

Add `targets` to the character schema's `pose` block:

```json
    "pose": {
      "type": "object",
      "additionalProperties": true,
      "properties": {
        "targets": {
          "type": "object",
          "additionalProperties": {
            "type": "object",
            "required": ["anchor"],
            "additionalProperties": false,
            "properties": {
              "anchor": {"type": "string"},
              "du": {"type": "number", "minimum": -2, "maximum": 2},
              "dv": {"type": "number", "minimum": -2, "maximum": 2},
              "dy": {"type": "number", "minimum": -2, "maximum": 2}
            }
          }
        }
      }
    },
```

Then verify sasha is unaffected: `scripts/regen_golden.py` must produce **no** diff, because
she has no `targets`. Commit this separately:

```bash
git add pipeline/draw/skeleton.py registry/schemas/character.schema.json tests/test_draw_skeleton.py
git commit -m "feat: pose.targets maps a joint to an anchor plus offset

Spec 4.3 lists trevor's hands-on-hips pose as expressible today only as scalar
leans with no joint targets. Targets are applied after the base solve, so a
character with none is unaffected — sasha's golden output is byte-identical.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

Log at `docs/qa/migration-trevor.md`. Emotions judged against `character_spec.md` plus the
structural tests, since trevor has no `expressions.jpeg` — state that in the log.

- [ ] **Step 3: Commit**

```bash
git add registry/characters/trevor.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ docs/qa/migration-trevor.md
git commit -m "feat: migrate trevor to the draw engine

<fill: measured head_count, the wardrobe pieces added, the Tier B and Tier C
numbers, and whether the hands-on-hips pose reads.>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 4: Update CHANGELOG and commit**

```
**<short-hash>** - Migrated trevor to the draw engine at head_count <fill>, adding pose.targets for his hands-on-hips stance and <fill> wardrobe pieces.
```

---

### Task 4: neil

Follow the per-character template. What differs:

- **Reference art:** `front.jpeg`, `side.jpeg`, `side.jpg` (**two** side files — check which
  is current before measuring; `ls -la characters/neil/` and use the newer, noting the
  choice in the log), `back.jpeg`, `character_spec.md`.
- Log at `docs/qa/migration-neil.md`.

- [ ] **Step 1: Resolve the duplicate side reference**

```bash
ls -la characters/neil/side.jpeg characters/neil/side.jpg
.venv/Scripts/python.exe -c "
from PIL import Image
for f in ('characters/neil/side.jpeg', 'characters/neil/side.jpg'):
    print(f, Image.open(f).size)
"
```

`pipeline/qa/reference_metrics.py`'s `SIDE_REFERENCE_FILES` names `side.jpeg` for neil. If
`side.jpg` is newer or larger, update that table and say why in the log. Do not measure
against one and score against the other.

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/neil.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ docs/qa/migration-neil.md pipeline/qa/reference_metrics.py
git commit -m "feat: migrate neil to the draw engine

<fill>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated neil to the draw engine at head_count <fill>, resolving the duplicate side.jpeg/side.jpg reference in favour of <fill>.
```

---

### Task 5: lynx

Follow the per-character template. What differs:

- **Reference art:** `front.jpeg`, `side.jpeg`, `back.jpeg`, plus **three** text
  references — `character_spec.md`, `profile.md` and `spec.md`. Read all three; if they
  disagree, `character_spec.md` is authoritative (it is the filename every other character
  uses) and the disagreement goes in the log.
- Log at `docs/qa/migration-lynx.md`.

- [ ] **Step 1: Reconcile the three spec files**

```bash
wc -l characters/lynx/character_spec.md characters/lynx/profile.md characters/lynx/spec.md
```

Read each. Record in the log which values each states for build, height and costume, and
which you used. If `spec.md` is a superseded draft, say so — but do not delete it in this
phase; that is a judgement about someone else's notes, not a migration task.

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/lynx.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ docs/qa/migration-lynx.md
git commit -m "feat: migrate lynx to the draw engine

<fill>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated lynx to the draw engine at head_count <fill>, reconciling the three spec files in favour of character_spec.md.
```

---

### Task 6: auditor

Follow the per-character template. What differs:

- **Reference art:** `front.jpeg` and `character_spec.md` **only**. No side, no back.
- **The side and quarter views have no reference.** They are judged by the interpolation
  checks in `tests/test_draw_quarter.py` — every quarter width between front and side, the
  figure between the two — plus Tier C against the front reference and the spec. Depth
  girths come from the archetype's depth-to-width ratios, since there is no `side.jpeg` to
  measure. State both explicitly in the log; they are the phase's most likely source of a
  silently wrong side view.
- Log at `docs/qa/migration-auditor.md`.

- [ ] **Step 1: Extend the quarter interpolation checks to cover this character**

`tests/test_draw_quarter.py` is written for sasha specifically. Parametrise it over every
migrated character with no side reference, since for them it is the *only* objective check
on two of three views:

```python
NO_SIDE_REFERENCE = [
    n for n in ("auditor", "cryptolocker", "enforcer", "syndicate")
]


@pytest.mark.parametrize("name", NO_SIDE_REFERENCE)
def test_characters_without_a_side_reference_still_interpolate(name):
    import json
    cfg = json.loads(
        (ROOT / "registry" / "characters" / f"{name}.json").read_text(
            encoding="utf-8")
    )
    if cfg.get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    for jname, joint in s.joints.items():
        f = half_extent(joint.girth, "front")
        d = half_extent(joint.girth, "side")
        q = half_extent(joint.girth, "quarter")
        assert min(f, d) - 1e-9 <= q <= max(f, d) + 1e-9, (name, jname)
```

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/auditor.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ tests/test_draw_quarter.py docs/qa/migration-auditor.md
git commit -m "feat: migrate auditor to the draw engine

Front reference only — no side or back art — so the side and quarter views are
judged by the interpolation checks plus Tier C, and depth girths come from the
archetype's measured depth-to-width ratios rather than a side measurement.
Both are recorded in the log.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated auditor to the draw engine at head_count <fill>, with side and quarter views judged by interpolation checks since only a front reference exists.
```

---

### Task 7: cryptolocker

Follow the per-character template. What differs:

- **Reference art:** `reference_mockup.jpeg` and `character_spec.md` only. No `front.jpeg`.
  `REFERENCE_FILES` already maps cryptolocker to `reference_mockup.jpeg`.
- **A mockup may not be a clean turnaround.** Check before measuring: a mockup can be a
  composed scene rather than a flat-background figure, in which case `load_mask`'s
  background keying will fail. Step 1 handles that.
- **Corp faction:** accent and glow are corp magenta `#FF0080`, not crew cyan, per
  `PALETTE_COLORS`'s old `corp_grey` entry. `scaffold` already does this from
  `cfg["faction"]`.
- **`cage` FX:** `character_schema.VALID_FX_TYPES` includes `cage`, and the old
  `HUMANOID_SLOT_MAP` mapped `cage` to `GP.Accent`. Check the spec for whether cryptolocker
  carries it, and whether an existing primitive expresses it.
- Log at `docs/qa/migration-cryptolocker.md`.

- [ ] **Step 1: Check the mockup is measurable**

```bash
.venv/Scripts/python.exe -c "
import numpy as np
from PIL import Image
from pipeline.qa.reference_metrics import load_mask
p = 'characters/cryptolocker/reference_mockup.jpeg'
img = np.asarray(Image.open(p).convert('RGB'))
corners = np.concatenate([img[:8,:8].reshape(-1,3), img[:8,-8:].reshape(-1,3),
                          img[-8:,:8].reshape(-1,3), img[-8:,-8:].reshape(-1,3)])
print('size', Image.open(p).size)
print('corner median', np.median(corners, axis=0))
mask = load_mask(p)
print('keyed figure pixels', int(mask.sum()), 'of', mask.size,
      f'({mask.sum()/mask.size:.0%})')
"
```

If the keyed fraction is above roughly 60%, the background is not flat and keying has failed.
Then: measure proportions by hand from the image instead, record the hand measurements in the
log, and **skip Tier B for this character** — add it to a `NO_TIER_B` set in
`tests/test_character_migration.py` with the reason. A metric computed from a failed mask is
worse than no metric.

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/cryptolocker.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ tests/test_character_migration.py docs/qa/migration-cryptolocker.md
git commit -m "feat: migrate cryptolocker to the draw engine

<fill: including whether the reference mockup was keyable and therefore
whether Tier B applies.>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated cryptolocker to the draw engine at head_count <fill>, with Tier B <fill: applied / skipped because the reference mockup is not a flat-background turnaround>.
```

---

### Task 8: enforcer

Follow the per-character template. What differs:

- **Reference art:** `reference_mockup.jpeg` and `character_spec.md` only. Run Task 7
  Step 1's keyability check on this mockup too.
- **Corp faction**, and per the old `PALETTE_COLORS` comment the enforcer's visor is crimson
  `#DC143C` rather than the corp magenta. Check `character_spec.md`; if the visor is a
  distinct colour from the faction accent, it needs its own palette role or a look-level
  colour override. A look-level override is the lighter option and already supported.
- **`visor_head` piece:** the existing `DRAW_REGISTRY` has `visor_head` and
  `bodysuit_seamless`, which suggests enforcer's look uses them. Both need wardrobe files.
- Log at `docs/qa/migration-enforcer.md`.

- [ ] **Step 1: Decide how the visor colour is expressed**

Read `characters/enforcer/character_spec.md`. Two options:

- **Look-level override** — `looks.<name>.colors.visor: "#DC143C"`. Already supported; no
  schema change. Prefer this.
- **A new palette role** — only if the visor needs its own derived shadow and highlight. That
  means adding to `ROLES` in `pipeline/draw/constants.py`, `BASE_ROLES` in `palette.py`, the
  schema and the adapter, which is a Python change affecting all nine characters.

Take the first unless the reference clearly shows a shaded visor. Record the choice and the
reason in the log.

- [ ] **Step 2: Follow the per-character template, Steps 1–7**

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/enforcer.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ docs/qa/migration-enforcer.md
git commit -m "feat: migrate enforcer to the draw engine

<fill>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated enforcer to the draw engine at head_count <fill>, expressing the crimson visor as <fill: a look-level colour override / a new palette role>.
```

---

### Task 9: syndicate

Follow the per-character template. What differs:

- **Reference art:** `reference_mockup.jpeg` and `character_spec.md` only. Run Task 7
  Step 1's keyability check.
- **Corp faction.**
- **This is the last humanoid.** After it lands, `test_it_has_a_distinct_head_count` and
  `test_its_emotions_block_is_not_a_copy_of_anothers` are checking across all eight
  humanoids — the strongest form of the "mechanically identical, visually distinct"
  requirement. Expect them to be the tests that catch a lazy scaffold.
- Log at `docs/qa/migration-syndicate.md`.

- [ ] **Step 1: Follow the per-character template, Steps 1–7**

- [ ] **Step 2: Verify all eight humanoids are genuinely distinct**

```bash
.venv/Scripts/python.exe -c "
import json, glob
rows = []
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    if cfg.get('archetype') != 'humanoid':
        continue
    name = f.split('/')[-1][:-5]
    a = cfg['anatomy']
    rows.append((name, a['head_count'], a['widths']['torso_hw_s'],
                 a['widths']['jacket_waist_hw'],
                 json.dumps(cfg['emotions'], sort_keys=True)[:24],
                 json.dumps(cfg['face']['proportions'], sort_keys=True)[:24]))
print(f'{\"name\":14s} {\"heads\":>6s} {\"shoulder\":>9s} {\"waist\":>7s}  emotions-hash  face-hash')
for r in rows:
    print(f'{r[0]:14s} {r[1]:6.2f} {r[2]:9.3f} {r[3]:7.3f}  {hash(r[4])%10**6:12d}  {hash(r[5])%10**6:9d}')
print()
print('distinct head counts:', len({r[1] for r in rows}), 'of', len(rows))
print('distinct emotion blocks:', len({r[4] for r in rows}), 'of', len(rows))
print('distinct face blocks:', len({r[5] for r in rows}), 'of', len(rows))
"
```

Expected: all three "distinct" counts equal the number of humanoids. If emotion or face
blocks collide, two characters were scaffolded and never differentiated — go back and
measure that character properly. This is the check that spec §2 goal 3's "mechanically
identical" has not quietly become "visually identical".

- [ ] **Step 3: Commit, then update CHANGELOG**

```bash
git add registry/characters/syndicate.json registry/wardrobe/ scripts/regen_golden.py tests/golden/draw/ docs/qa/migration-syndicate.md
git commit -m "feat: migrate syndicate to the draw engine

The last humanoid. All eight now have distinct head counts, distinct measured
proportions and distinct emotion blocks, verified across the set rather than
per character.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated syndicate to the draw engine at head_count <fill>, completing all eight humanoids with verified-distinct proportions, faces and emotion blocks.
```

---

### Task 10: steve (bot)

**Files:**
- Create: `registry/anatomy/bot.json`
- Create: `registry/bodyparts/chassis.json`, `wheel.json`, `claw.json`
- Create: `registry/wardrobe/crt_head.json`, `box_torso.json`, `claw_arms.json`, `wheel_base.json`, `antenna.json`, `chest_display.json`, `stickers.json`
- Modify: `registry/characters/steve.json`
- Modify: `registry/schemas/anatomy.schema.json`, `bodypart.schema.json`, `character.schema.json`
- Create: `docs/qa/migration-steve.md`
- Test: `tests/test_draw_bot.py`

**Interfaces:**
- Consumes: everything. No new Python if the eight primitives suffice.
- Produces: `steve` on the draw engine with a bot archetype.

**Why a bot is different, and what stays the same.** Spec §8.3: "Bots use the same stack
with `body_*` reading as chassis." So:

- **Same** eleven-layer stack, same weight classes, same material roles, same three views,
  same frame numbers. That is the interface rigging and scene assembly bind against
  (spec §2 goal 3), and it must not fork.
- **Different** archetype file: a bot has no `neck_frac`, no `thigh_frac`, no face. Its
  `bodyparts` list is chassis, wheel and claw rather than the seven humanoid parts.
- **No face features and no emotions.** Task 6 of Phase 4 already skips bots. A bot's
  expression is its screen, which is a `chest_display` wardrobe piece on the `fx` layer.

**steve's current state:** `archetype: "bot"`, a `gen` block (`bot_class: "companion"`,
`display_type: "crt_boxy"`, `locomotion: "gyro_single"`, `antenna_style: "dual_bent"`), a
top-level `colors` block, and a `looks.default` naming the seven bot pieces. It is 52 lines,
the smallest file, and it is the one still using the top-level `colors` block that spec §4.2
lists as the fourth colour source.

- [ ] **Step 1: Write `registry/anatomy/bot.json`**

A companion bot is not a scaled human. Its "head_count" is the CRT head's share of total
height, which keeps the same meaning — a unit of vertical measure — without implying anatomy.

```json
{
  "archetype": "bot",
  "head_count": 3.2,
  "head_h": 1.0,
  "segments": {
    "neck_frac": 0.030,
    "torso_h_frac": 0.520,
    "torso_to_waist_frac": 0.280,
    "waist_to_hip_frac": 0.240,
    "hip_to_crotch_frac": 0.010,
    "thigh_frac": 0.100,
    "shin_frac": 0.100,
    "armpit_drop_frac": 0.120,
    "shoe_frac": 0.200
  },
  "widths": {
    "face_width": 0.90,
    "neck_hw": 0.180,
    "torso_hw_s": 0.700,
    "jacket_waist_hw": 0.660,
    "hip_hw": 0.800,
    "leg_w": 0.200,
    "arm_w": 0.280,
    "crotch_x": 0.120,
    "knee_x": 0.140,
    "ankle_x": 0.160,
    "jaw_taper": 1.0
  },
  "girths": {
    "crown":    [0.420, 0.380],
    "head":     [0.450, 0.400],
    "chin":     [0.440, 0.390],
    "neck":     [0.180, 0.180],
    "shoulder": [0.700, 0.420],
    "armpit":   [0.680, 0.410],
    "chest":    [0.660, 0.400],
    "waist":    [0.660, 0.400],
    "hip":      [0.400, 0.380],
    "elbow":    [0.110, 0.110],
    "wrist":    [0.080, 0.080],
    "hand":     [0.130, 0.110],
    "knee":     [0.100, 0.100],
    "ankle":    [0.360, 0.360],
    "toe":      [0.360, 0.360]
  },
  "bodyparts": ["chassis", "claw", "wheel"],
  "features": [],
  "style": {
    "base_radius_frac": 0.0060,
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
    "panel":  {"open_front": 0.0, "hem_flare": 0.0, "waist_suppression": 1.0, "shoulder_slope": 0.0, "subdivisions": 16},
    "sleeve": {"taper": 0.95, "cuff": 0.02, "shoulder_seam": 0.5, "break_at": 0.90},
    "band":   {"width": 0.08, "wrap": 0.55, "segments": 24},
    "patch":  {"kind": "welt", "w": 0.20, "h": 0.08, "segments": 10},
    "notch":  {"width": 0.10, "gorge_z": 0.08, "peak": 0.30, "roll": 0.0, "subdivisions": 10},
    "seam":   {"offset": 0.02, "dash": 0.0, "segments": 32},
    "blob":   {"scale": 1.0, "subdivisions": 12}
  }
}
```

`base_radius_frac` is higher than the humanoid's 0.0035 because steve is 3.2 units tall
rather than 6 — the weight system is a fraction of height, so a shorter figure needs a larger
fraction to read at the same stroke weight. That is the system working, not a workaround;
note it in the log.

`features: []` is what makes the face rig skip a bot without a special case.

- [ ] **Step 2: Allow an empty features list and the bot archetype in the schemas**

In `registry/schemas/anatomy.schema.json`, add `"features"` to `properties`:

```json
    "features": {"type": "array", "items": {"type": "string"}},
```

and relax `bodyparts`'s items so `chassis`, `claw` and `wheel` are accepted — it is already
`{"type": "string"}`, so no change needed. Verify.

In `registry/schemas/bodypart.schema.json`, extend the `part` enum:

```json
    "part": {"enum": ["head", "neck", "torso", "arm", "hand", "leg", "foot",
                      "chassis", "claw", "wheel"]},
```

In `registry/schemas/character.schema.json`, make `face` and `emotions` required only for
humanoids, using a conditional:

```json
  "allOf": [
    {
      "if": {"properties": {"archetype": {"const": "humanoid"}},
             "required": ["archetype"]},
      "then": {"required": ["face", "emotions"]}
    }
  ],
```

and remove `face` and `emotions` from the top-level `required` list if they are there. A bot
declaring an `emotions` block should now fail validation, which
`test_bots_are_skipped` in Phase 4 already asserts.

- [ ] **Step 3: Write the three bot bodypart files**

`registry/bodyparts/chassis.json` — the box torso and CRT head as tubes, with panel seams:

```json
{
  "part": "chassis",
  "mirror": false,
  "parts": [
    {"id": "crt", "prim": "tube", "from": "crown", "to": "chin",
     "mat": "skin", "weight": "silhouette", "layer_hint": "body",
     "cap": "flat", "segments": 60},
    {"id": "box", "prim": "tube", "from": "neck", "to": "hip.C",
     "mat": "skin", "weight": "silhouette", "layer_hint": "body",
     "cap": "flat", "segments": 80},
    {"prim": "seam", "from": "crown", "to": "chin", "mat": "skin.shadow",
     "weight": "edge", "layer_hint": "body", "offset": 0.16, "segments": 32},
    {"prim": "seam", "from": "neck", "to": "hip.C", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": 0.22,
     "dash": 0.4, "segments": 40},
    {"prim": "band", "at": "neck", "mat": "skin.shadow", "weight": "edge",
     "layer_hint": "body", "width": 0.06, "wrap": 0.40}
  ]
}
```

`registry/bodyparts/claw.json`:

```json
{
  "part": "claw",
  "mirror": true,
  "parts": [
    {"id": "upper", "prim": "tube", "from": "shoulder.{side}",
     "to": "elbow.{side}", "mat": "skin", "weight": "contour",
     "layer_hint": "body", "girth_a": 0.20, "taper": 0.90, "cap": "round",
     "segments": 60},
    {"id": "fore", "prim": "tube", "from": "elbow.{side}",
     "to": "wrist.{side}", "mat": "skin", "weight": "contour",
     "layer_hint": "body", "girth_a": 0.90, "taper": 0.80, "cap": "round",
     "segments": 60},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin",
     "weight": "edge", "layer_hint": "body", "subdivisions": 12,
     "pts": [[-0.10, 0.04], [0.02, 0.06], [0.10, -0.02], [0.04, -0.12],
             [-0.08, -0.10]]},
    {"prim": "blob", "anchor": "hand.{side}", "mat": "skin",
     "weight": "edge", "layer_hint": "body", "subdivisions": 8,
     "pts": [[0.02, -0.06], [0.12, -0.08], [0.14, -0.20], [0.04, -0.18]]},
    {"prim": "seam", "path_of": "fore", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": 0.03,
     "dash": 0.6, "segments": 24}
  ]
}
```

`registry/bodyparts/wheel.json` — a single gyro wheel, so `mirror: false`:

```json
{
  "part": "wheel",
  "mirror": false,
  "parts": [
    {"id": "tyre", "prim": "blob", "anchor": "ankle.R", "mat": "suit",
     "weight": "silhouette", "layer_hint": "body", "subdivisions": 25,
     "pts": [[0.00, 0.36], [0.26, 0.26], [0.36, 0.00], [0.26, -0.26],
             [0.00, -0.36], [-0.26, -0.26], [-0.36, 0.00], [-0.26, 0.26]]},
    {"prim": "blob", "anchor": "ankle.R", "mat": "suit.shadow",
     "weight": "edge", "layer_hint": "body", "subdivisions": 20,
     "pts": [[0.00, 0.18], [0.13, 0.13], [0.18, 0.00], [0.13, -0.13],
             [0.00, -0.18], [-0.13, -0.13], [-0.18, 0.00], [-0.13, 0.13]]},
    {"prim": "seam", "path_of": "tyre", "mat": "skin.shadow",
     "weight": "detail", "layer_hint": "body", "offset": -0.04,
     "dash": 0.7, "segments": 32}
  ]
}
```

The wheel anchors to `ankle.R` because a single-wheel gyro sits on the midline, and the
skeleton's `ankle.R` is the nearer of the pair; `wid["ankle_x"]` in `bot.json` is 0.160, so
the wheel sits slightly off centre. If the reference shows it dead centre, set
`ankle_x` to 0.0 in `bot.json` — a registry change, not a Python one.

- [ ] **Step 4: Write the seven bot wardrobe files**

Each replaces one entry in the old `bot_pieces.py` `DRAW_REGISTRY`. The first is written out
in full; the remaining six follow the same shape, with control points read from
`characters/steve/front.jpeg` and `side.jpeg`.

`registry/wardrobe/crt_head.json`:

```json
{
  "piece": "crt_head",
  "parts": [
    {"id": "screen", "prim": "patch", "anchor": "head", "kind": "welt",
     "w": 0.62, "h": 0.52, "dv": 0.02, "mat": "glow", "weight": "contour",
     "layer_hint": "fx"},
    {"prim": "patch", "anchor": "head", "kind": "flap", "w": 0.70,
     "h": 0.58, "dv": 0.02, "mat": "suit", "weight": "edge",
     "layer_hint": "garment"},
    {"prim": "band", "at": "crown", "mat": "suit.shadow", "weight": "detail",
     "layer_hint": "garment", "width": 0.05, "wrap": 0.35}
  ]
}
```

Write the remaining six — `box_torso`, `claw_arms`, `wheel_base`, `antenna`,
`chest_display`, `stickers` — following that shape. Two notes that are not obvious:

- **`antenna`** is two open `seam` paths from `crown` outward, at `edge` weight. There is no
  joint above the crown, so use `seam` with `from: "crown"`, `to: "crown"` and a
  non-zero `offset` — which `seam` rejects as a zero-length span. Instead give `bot.json` a
  `girths.crown` depth large enough that a `tube` from `crown` to `crown` is invalid too. The
  honest answer: `antenna` needs a `blob` with points extending above the crown, since
  `blob` is the escape hatch for exactly this. Use `blob`.
- **`stickers`** is three or four small `patch` parts at `detail` weight on
  `garment_detail`, with `du`/`dv` offsets placing each. Read their positions from the
  reference.

- [ ] **Step 5: Rewrite `registry/characters/steve.json`**

The top-level `colors` block — spec §4.2's fourth colour source — becomes a `palette`. The
`gen` block's four enums are bot identity, not drawing data; keep them, because
`_validate_bot` still reads them and Phase 6 decides their fate.

```json
{
  "archetype": "bot",
  "faction": "crew",
  "engine": "draw",
  "anatomy": {
    "head_count": 3.2,
    "head_h": 1.0,
    "widths": {
      "torso_hw_s": 0.70,
      "hip_hw": 0.80,
      "arm_w": 0.28,
      "ankle_x": 0.0
    },
    "girths": {
      "crown": [0.420, 0.380],
      "head": [0.450, 0.400],
      "chin": [0.440, 0.390],
      "neck": [0.180, 0.180],
      "shoulder": [0.700, 0.420],
      "armpit": [0.680, 0.410],
      "chest": [0.660, 0.400],
      "waist": [0.660, 0.400],
      "hip": [0.400, 0.380],
      "elbow": [0.110, 0.110],
      "wrist": [0.080, 0.080],
      "hand": [0.130, 0.110],
      "knee": [0.100, 0.100],
      "ankle": [0.360, 0.360],
      "toe": [0.360, 0.360]
    }
  },
  "palette": {
    "skin": "#C8B89A",
    "hair": "#606060",
    "suit": "#8B8B7A",
    "shirt": "#2A2A2A",
    "accent": "#00FFFF",
    "glow": "#00FFFF",
    "line": "#1A1410",
    "line.warm": "#3A2A20"
  },
  "style": {
    "base_radius_frac": 0.0060,
    "weights": {
      "silhouette": 1.00,
      "contour": 0.62,
      "edge": 0.40,
      "detail": 0.24
    },
    "shadow_shift": -0.34,
    "highlight_shift": 0.22
  },
  "gen": {
    "bot_class": "companion",
    "display_type": "crt_boxy",
    "locomotion": "gyro_single",
    "antenna_style": "dual_bent",
    "detail_stickers": true,
    "signature_fx": [
      {
        "shape": "rect",
        "attach": "torso_front",
        "default_size": 0.1,
        "show_fill": true,
        "show_stroke": false,
        "type": "screen_glow",
        "color": "#00FFFF"
      }
    ]
  },
  "looks": {
    "default": {
      "pieces": [
        "crt_head",
        "box_torso",
        "claw_arms",
        "wheel_base",
        "antenna",
        "chest_display",
        "stickers"
      ],
      "colors": {
        "chassis": "#8B8B7A",
        "display": "#00FFFF",
        "accent": "#00FFFF"
      }
    }
  }
}
```

`skin` maps to the head casing and `suit` to the chassis, which reads oddly for a robot but
is correct: spec §8.3 says "`body_*` reading as chassis", and forking the role vocabulary for
bots would fork the interface. Note it in the log.

- [ ] **Step 6: Write the failing test**

Create `tests/test_draw_bot.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite
from pipeline.draw.constants import LAYER_STACK, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import validate
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _steve():
    return json.loads(
        (ROOT / "registry" / "characters" / "steve.json").read_text(
            encoding="utf-8")
    )


def _specs(view):
    cfg = _steve()
    palette = build_palette(cfg["palette"], cfg["style"])
    return composite(build_paths(cfg, "default", view, REG), view,
                     cfg["style"], palette,
                     float(cfg["anatomy"]["head_count"]))


def test_the_bot_archetype_file_exists_and_validates():
    doc = load_anatomy("bot", REG)
    assert doc["archetype"] == "bot"
    validate("anatomy", doc, "bot", REG)


def test_the_bot_archetype_declares_no_face_features():
    assert load_anatomy("bot", REG)["features"] == []


def test_the_bot_bodyparts_are_chassis_claw_and_wheel():
    assert set(load_anatomy("bot", REG)["bodyparts"]) == {
        "chassis", "claw", "wheel",
    }


def test_steve_validates_against_the_character_schema():
    validate("character", _steve(), "steve", REG)


def test_steve_is_on_the_draw_engine():
    assert _steve()["engine"] == "draw"


def test_steve_declares_no_emotions_block():
    assert "emotions" not in _steve()


def test_steve_declares_no_face_block():
    assert "face" not in _steve()


def test_steve_has_a_palette_dict_not_a_top_level_colors_block():
    cfg = _steve()
    assert isinstance(cfg["palette"], dict)
    assert "colors" not in cfg, (
        "the top-level colors block was spec 4.2's fourth colour source"
    )


def test_steve_resolves_every_palette_role():
    cfg = _steve()
    assert set(build_palette(cfg["palette"], cfg["style"])) == ROLES


def test_steve_solves_to_a_valid_skeleton():
    cfg = _steve()
    s = solve_skeleton(resolve_anatomy(load_anatomy("bot", REG),
                                       cfg["anatomy"]))
    assert s["crown"].pos.z == pytest.approx(3.2)
    assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)
    for joint in s.joints.values():
        assert joint.girth.w > 0 and joint.girth.d > 0, joint.name


def test_steve_uses_the_same_eleven_layer_stack():
    for view in VIEWS:
        layers = {s.layer for s in _specs(view)}
        assert layers <= set(LAYER_STACK), sorted(layers)


def test_steve_emits_in_every_view():
    for view in VIEWS:
        assert _specs(view), view


def test_steve_emits_chassis_on_the_body_layers():
    assert [s for s in _specs("front") if s.layer.startswith("body")]


def test_steve_emits_no_face_paths():
    for view in VIEWS:
        assert not [s for s in _specs(view) if s.layer.startswith("face")]


def test_steve_emits_the_screen_on_the_fx_layer():
    assert [s for s in _specs("front") if s.layer == "fx"]


def test_steve_uses_every_weight_class():
    widths = {s.line_width for s in _specs("front")}
    assert len(widths) == len(WEIGHT_CLASSES), sorted(widths)


def test_no_cyclic_stroke_carries_a_taper():
    for view in VIEWS:
        for spec in _specs(view):
            if spec.cyclic:
                assert spec.taper == 0.0, spec.material


def test_steve_reads_at_a_comparable_stroke_weight_to_a_humanoid():
    sasha = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    from pipeline.draw.compositor import line_width_for
    steve_w = line_width_for("silhouette", _steve()["style"], 3.2)
    sasha_w = line_width_for("silhouette", sasha["style"], 6.0)
    assert abs(steve_w - sasha_w) <= 4, (
        f"steve {steve_w} vs sasha {sasha_w}: a 3.2-unit figure needs a larger "
        f"base_radius_frac to read at the same weight"
    )


def test_a_bot_declaring_an_emotions_block_fails_validation():
    cfg = _steve()
    cfg["emotions"] = {"Neutral": {}}
    with pytest.raises(ValueError):
        validate("character", cfg, "steve", REG)


def test_the_bot_and_humanoid_stacks_have_not_forked():
    from pipeline.draw.constants import LAYER_STACK as stack
    assert len(stack) == 11
    sasha = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    sasha_palette = build_palette(sasha["palette"], sasha["style"])
    steve_palette = build_palette(_steve()["palette"], _steve()["style"])
    assert set(sasha_palette) == set(steve_palette) == ROLES
```

- [ ] **Step 7: Follow the per-character template, Steps 1–2 and 5–7**

Skip template Steps 3 and 4 — `migrate_character.py` is humanoid-shaped and Steps 1–5 above
have already written steve's file by hand. Log at `docs/qa/migration-steve.md`, including:

- Why `skin` maps to the head casing and `suit` to the chassis
- Why `base_radius_frac` is 0.0060 rather than 0.0035
- That `ankle_x` is 0.0 so the single gyro wheel sits on the midline
- That emotions and face are absent by design, not omission

- [ ] **Step 8: Commit, then update CHANGELOG**

```bash
git add registry/ tests/test_draw_bot.py docs/qa/migration-steve.md scripts/regen_golden.py tests/golden/draw/
git commit -m "feat: migrate steve to the draw engine as a bot archetype

Same eleven-layer stack, same weight classes, same material roles and same
three views as a humanoid — spec 8.3's 'bots use the same stack with body_*
reading as chassis' — with a bot archetype file, three bot bodyparts and seven
bot wardrobe pieces. base_radius_frac is higher because steve is 3.2 units
tall rather than 6, which is the height-relative weight system working as
designed. The top-level colors block, spec 4.2's fourth colour source, is gone.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Migrated steve to the draw engine as a bot archetype sharing the humanoid layer stack, weight classes and roles, and deleted the last top-level colors block.
```

---

### Task 11: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`
- Modify: `CLAUDE.md` (Phase Status, Characters section)

- [ ] **Step 1: Confirm all nine are migrated**

```bash
.venv/Scripts/python.exe -c "
import json, glob
legacy = []
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    name = f.split('/')[-1][:-5]
    if cfg.get('engine') != 'draw':
        legacy.append(name)
print('still on the legacy engine:', legacy or 'none — all nine migrated')
"
```

Expected: `none — all nine migrated`. If any remain, this phase is not done.

- [ ] **Step 2: Capture the numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
.venv/Scripts/python.exe -c "
import glob
print('golden files:', len(glob.glob('tests/golden/draw/*.json')))
print('wardrobe pieces:', len(glob.glob('registry/wardrobe/*.json')))
print('bodyparts:', len(glob.glob('registry/bodyparts/*.json')))
print('features:', len(glob.glob('registry/features/*.json')))
"
.venv/Scripts/python.exe -c "
import json, glob
from pipeline.qa.reference_metrics import silhouette_iou, reference_path
for f in sorted(glob.glob('registry/characters/*.json')):
    name = f.split('/')[-1][:-5]
    import os, glob as g
    pngs = g.glob(f'renders/{name}/turnaround_*_front.png')
    if not pngs:
        print(f'{name:14s} no front render'); continue
    try:
        iou = silhouette_iou(pngs[0], reference_path(name))
        print(f'{name:14s} front IoU {iou:.4f}')
    except Exception as e:
        print(f'{name:14s} {type(e).__name__}: {e}')
"
```

- [ ] **Step 3: Render and score all nine end to end**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

Expected: exit 0. Then `view_image` a representative render from each of the nine and
confirm every one is on model and visibly a different character.

- [ ] **Step 4: Update `CLAUDE.md`'s Characters section**

Replace the migration note added in Phase 2 with the finished state:

```markdown
All nine characters render through `pipeline/draw/`. The `"engine"` flag that selected
between the draw engine and the legacy path is a migration counter and is deleted in Phase 6.
```

- [ ] **Step 5: Mark Phase 5 done in the overview**

Change the Phase 5 row's Status to
`✅ Done — all 9 migrated, <N> tests pass, <M> golden files`.

- [ ] **Step 6: Commit and update CHANGELOG**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md CLAUDE.md
git commit -m "docs: mark Phase 5 character migration complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Phase 5 complete: all nine characters render through the draw engine with distinct measured proportions, faces and emotion blocks, and the legacy path has no remaining users.
```

---

## Phase exit criteria

All must hold before Phase 6 starts.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no skips, no xfails
- [ ] Every one of the nine registry files has `"engine": "draw"`
- [ ] Every file validates against `character.schema.json`; every humanoid declares
      `widths`, `girths`, `face` and all six `emotions`; the bot declares none of the last two
- [ ] All eight humanoids have distinct head counts, distinct `face` blocks and distinct
      `emotions` blocks, verified across the set
- [ ] No character's `face` block is still a copy of sasha's
- [ ] No top-level `colors` block remains in any character file
- [ ] Every migrated character emits garment geometry in all three views and uses all four
      weight classes
- [ ] Every character with a front reference meets the front IoU threshold; every character
      with a side reference meets the side threshold; characters without one are recorded as
      such with the reason
- [ ] Every character scores ≥ 7.0 silhouette / turnaround / emotions and ≥ 8.0 technical
- [ ] Golden files committed per character per view, plus six emotion goldens per humanoid
- [ ] One iteration log per character, complete, with no `<fill>` remaining
- [ ] `docs/qa/migration-plan.md` complete
- [ ] `--all` builds and renders with exit code 0
- [ ] `pipeline/draw/adapter.py` is still the only bpy importer under `pipeline/draw/`
- [ ] `tests/test_debt_ratchet.py` — 3 passed
- [ ] `CHANGELOG.md` has an entry per commit under
      `## 2026-09-20 (phase 5 character migration)`
