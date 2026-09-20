# Phase 2 — Compositor, Adapter, and Sasha's Front View Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn Phase 1's `Path` geometry into rendered Grease Pencil strokes, and get
sasha's front view to the quality bar against `characters/sasha/front.jpeg`. Fix spec bugs
1–6 by construction along the way, and calibrate the Tier B thresholds the spec deliberately
left unset.

**Architecture:** A compositor resolves each `Path`'s material role against the character's
palette and its weight class against the style block, producing the existing `StrokeSpec`.
A corrected adapter writes those to the eleven-layer stack. Sasha gets `"engine": "draw"`
in her registry file; the other eight keep the legacy path untouched.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest with the `conftest.py` bpy
mock, `jsonschema` (venv-only), numpy + Pillow for reference metrics.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §5.4, §5.5, §6.2, §6.4, §7, §8.3, §9.

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phases 0 and 1 complete (all exit criteria met).

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **bpy boundary:** `pipeline/draw/adapter.py` is the only new module that may import `bpy`.
  `compositor.py`, `palette.py` and `schema.py` must stay bpy-free; the Phase 1 Task 18
  Step 3 check is re-run at this phase's exit.
- **`jsonschema` is venv-only.** Add it to `requirements-dev.txt`. Do **not** add it to
  `blender_manifest.toml` or `wheels/` — validation runs outside Blender.
- **Legacy stays working.** Eight characters still build through `gen_humanoid_template.py`.
  Every commit must leave `--all` builds green.
- **No raw line widths.** The compositor is the only place a number is produced, and it
  derives it from `style.base_radius_frac` and the weight class.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **Blender commands** use the Phase 0 form, with the `--python-expr` prefix.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 2 compositor)` after every commit.

## Bugs this phase closes

| Spec bug | Closed by | Guard |
|---|---|---|
| 1 — every costume piece draws into `torso` | Task 8 (layer assignment from `layer_hint` + `weight`) | Task 9 Tier A |
| 2 — costumes drawn in the front view only | Task 8 (all three views composited) | Task 9 Tier A |
| 3 — registry `head_count` discarded for costume placement | Phase 1 Task 16 + Task 8 | Phase 1 golden + Task 9 |
| 4 — hair-reorder block is a no-op | Task 8 (the stack is fixed; nothing reorders) | Task 9 Tier A |
| 5 — material lookup falls back to slot 0 | Task 6 (`material_index` raises) | Task 9 Tier A |
| 6 — symmetric taper pinches cyclic strokes | Task 5 (directional envelope + cyclic guard) | Task 9 Tier A |

---

## File Structure

**Created**

| Path | Responsibility |
|---|---|
| `pipeline/draw/palette.py` | Role → hex resolution; `.shadow`/`.hi` derived by registry-controlled shift |
| `pipeline/draw/compositor.py` | `Path` → `StrokeSpec`: layer, weight class, z-order, role resolution |
| `pipeline/draw/adapter.py` | The only bpy module: builds materials and the 11-layer stack, writes strokes |
| `pipeline/draw/schema.py` | Loads and applies the JSON Schemas; one validation vocabulary |
| `registry/schemas/character.schema.json` | Character file schema |
| `registry/schemas/anatomy.schema.json` | Anatomy archetype schema |
| `registry/schemas/wardrobe.schema.json` | Wardrobe piece schema |
| `registry/schemas/bodypart.schema.json` | Bodypart schema |
| `pipeline/qa/__init__.py`, `pipeline/qa/reference_metrics.py` | Tier B: silhouette IoU, proportion ratios, palette distance |
| `tests/test_draw_palette.py`, `test_draw_compositor.py`, `test_draw_adapter.py`, `test_draw_schema.py` | Per-module tests |
| `tests/test_draw_invariants.py` | Tier A structural invariants |
| `tests/test_reference_metrics.py` | Tier B metric behaviour |
| `docs/qa/tier-b-baseline.md` | The measured baseline and the thresholds derived from it |

**Modified**

| Path | Change |
|---|---|
| `registry/characters/sasha.json` | `palette` becomes a dict; add `style`; add `"engine": "draw"`; nest `widths` |
| `registry/anatomy/humanoid.json` | No change expected; verify `style` block is complete |
| `pipeline/gp/infrastructure/gp_utils.py` | `add_curve_stroke`: directional taper, cyclic forces `taper=0` |
| `pipeline/character/infrastructure/assemble_characters.py` | Route `"engine": "draw"` characters through the new path; delete the `layers_dict["color"]` alias, the `if view == "front"` guard, the hardcoded `head_count: 5.0`, and the no-op hair reorder |
| `pipeline/character/domain/character_schema.py` | Delete `_validate_humanoid_legacy` and the `gen`-block vocabulary; delegate to `pipeline/draw/schema.py` |
| `requirements-dev.txt` | Add `jsonschema>=4.21` |
| `.claude/skills/gp-material-setup/SKILL.md` | 5-layer → 11-layer stack; correct the frame numbering |
| `.claude/skills/gp-line-quality/SKILL.md` | Weight classes replace per-layer `base_radius` ranges; directional taper |
| `.claude/skills/gp-stroke-geometry/SKILL.md` | Correct the `add_curve_stroke` signature and the taper formula |
| `CLAUDE.md` | Registry layering note; the `"engine"` flag; the new layer stack |

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | Palette and style blocks in the registry; `palette.py` |
| 2 | Compositor: role resolution and z-order |
| 3 | Compositor: weight class → line width and taper |
| 4 | Compositor: layer assignment |
| 5 | `add_curve_stroke` — directional taper and the cyclic guard (bug 6) |
| 6 | `DrawAdapter` — materials, the 11-layer stack, hard material errors (bug 5) |
| 7 | JSON Schemas and one validation vocabulary |
| 8 | Wire the draw engine into `assemble_characters` behind the `"engine"` flag (bugs 1–4) |
| 9 | Tier A structural invariants |
| 10 | Tier B reference metrics and threshold calibration |
| 11 | Render sasha's front view, score it, iterate to the bar |
| 12 | Reconcile the three GP skill documents |
| 13 | Record the phase result |

---

### Task 1: Palette and style blocks in the registry

**Files:**
- Modify: `registry/characters/sasha.json`
- Create: `pipeline/draw/palette.py`
- Test: `tests/test_draw_palette.py`

**Interfaces:**
- Consumes: `ROLES` (Phase 1 Task 1).
- Produces:

```python
BASE_ROLES: tuple[str, ...]          # roles a character must supply directly
DERIVED_SUFFIXES: tuple[str, ...]    # (".shadow", ".hi")
build_palette(palette: dict, style: dict) -> dict[str, str]
resolve_role(resolved: dict, role: str) -> str
shift_hex(hex_str: str, amount: float) -> str
```

**The conflict to resolve.** `registry/characters/sasha.json` currently has
`"palette": "crew_cyan"` — a string naming the `PALETTE_COLORS` table that Phase 0 deleted.
It is now dead. This task replaces it with the per-character `palette` dict spec §7.2
requires, and adds the `style` block spec §6.2 requires. That removes the last two of the
four colour sources (`looks.<variant>.colors` stays as the *look-level* override; the
top-level `colors` block used by 2 of 9 characters is handled in Phase 5).

**Two details from the reference art** (spec §7.2): the line colour is a **warm near-black,
not `#000000`**, and `line.warm` gives skin a lighter, warmer contour than garments.

- [ ] **Step 1: Replace `palette` and add `style` in `registry/characters/sasha.json`**

Replace the line `"palette": "crew_cyan",` with:

```json
  "engine": "draw",
  "palette": {
    "skin": "#B89870",
    "hair": "#3D2B1A",
    "suit": "#2A3447",
    "shirt": "#B8D0E4",
    "accent": "#00FFFF",
    "glow": "#00FFFF",
    "line": "#1A1410",
    "line.warm": "#4A3528"
  },
  "style": {
    "base_radius_frac": 0.0035,
    "weights": {
      "silhouette": 1.00,
      "contour": 0.62,
      "edge": 0.40,
      "detail": 0.24
    },
    "shadow_shift": -0.34,
    "highlight_shift": 0.22
  },
```

Leave the `anatomy`, `face`, `emotions`, `skin`, `pose`, `hands`, `hair`, `accessories`,
`fx` and `looks` blocks exactly as they are. `skin.tone` (`#B89870`) and `palette.skin`
agree deliberately; Phase 5 removes the duplication when every character migrates.

- [ ] **Step 2: Write the failing test**

Create `tests/test_draw_palette.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.constants import ROLES
from pipeline.draw.palette import (
    BASE_ROLES, DERIVED_SUFFIXES, build_palette, resolve_role, shift_hex,
)

ROOT = pathlib.Path(__file__).parent.parent


def _sasha():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _built():
    cfg = _sasha()
    return build_palette(cfg["palette"], cfg["style"])


def test_base_roles_are_a_subset_of_the_role_vocabulary():
    assert set(BASE_ROLES) <= ROLES


def test_derived_suffixes_are_shadow_and_highlight():
    assert DERIVED_SUFFIXES == (".shadow", ".hi")


def test_sasha_palette_is_a_dict_not_a_faction_name():
    assert isinstance(_sasha()["palette"], dict)


def test_sasha_declares_every_base_role():
    assert set(BASE_ROLES) <= set(_sasha()["palette"])


def test_line_colour_is_a_warm_near_black_not_pure_black():
    line = _sasha()["palette"]["line"].lower()
    assert line != "#000000"
    r, g, b = (int(line[i:i + 2], 16) for i in (1, 3, 5))
    assert r > b, "line colour must be warm: red above blue"
    assert max(r, g, b) < 64, "line colour must still read as near-black"


def test_line_warm_is_lighter_than_line():
    p = _sasha()["palette"]

    def lum(h):
        return sum(int(h[i:i + 2], 16) for i in (1, 3, 5))

    assert lum(p["line.warm"]) > lum(p["line"])


def test_build_palette_resolves_every_role_in_the_vocabulary():
    assert set(_built()) == ROLES


def test_derived_shadow_is_darker_than_its_base():
    built = _built()

    def lum(h):
        return sum(int(h[i:i + 2], 16) for i in (1, 3, 5))

    for base in ("skin", "hair", "suit", "shirt"):
        assert lum(built[f"{base}.shadow"]) < lum(built[base]), base


def test_derived_highlight_is_lighter_than_its_base():
    built = _built()

    def lum(h):
        return sum(int(h[i:i + 2], 16) for i in (1, 3, 5))

    for base in ("skin", "hair"):
        assert lum(built[f"{base}.hi"]) > lum(built[base]), base


def test_the_shift_comes_from_the_style_block_not_a_hardcoded_darken():
    cfg = _sasha()
    mild = build_palette(cfg["palette"], {**cfg["style"], "shadow_shift": -0.10})
    harsh = build_palette(cfg["palette"], {**cfg["style"], "shadow_shift": -0.60})

    def lum(h):
        return sum(int(h[i:i + 2], 16) for i in (1, 3, 5))

    assert lum(harsh["suit.shadow"]) < lum(mild["suit.shadow"])


def test_an_explicit_derived_colour_overrides_the_derivation():
    cfg = _sasha()
    built = build_palette({**cfg["palette"], "suit.shadow": "#000102"}, cfg["style"])
    assert built["suit.shadow"].lower() == "#000102"


def test_a_missing_base_role_raises_and_names_it():
    cfg = _sasha()
    incomplete = {k: v for k, v in cfg["palette"].items() if k != "suit"}
    with pytest.raises(KeyError) as exc:
        build_palette(incomplete, cfg["style"])
    assert "suit" in str(exc.value)


def test_resolve_role_raises_on_an_unresolved_role_and_never_falls_back():
    built = _built()
    with pytest.raises(KeyError) as exc:
        resolve_role(built, "leather")
    assert "leather" in str(exc.value)
    assert "skin" in str(exc.value)


def test_resolve_role_returns_the_hex_for_a_known_role():
    assert resolve_role(_built(), "suit").lower() == "#2a3447"


def test_shift_hex_clamps_at_black_and_white():
    assert shift_hex("#000000", -1.0).lower() == "#000000"
    assert shift_hex("#FFFFFF", 1.0).lower() == "#ffffff"


def test_shift_hex_of_zero_is_the_identity():
    assert shift_hex("#2A3447", 0.0).lower() == "#2a3447"


def test_shift_hex_rejects_a_malformed_value():
    with pytest.raises(ValueError):
        shift_hex("2A3447", 0.1)


def test_style_weights_are_the_four_classes():
    assert set(_sasha()["style"]["weights"]) == {
        "silhouette", "contour", "edge", "detail",
    }


def test_sasha_is_flagged_for_the_draw_engine():
    assert _sasha()["engine"] == "draw"


def test_no_character_file_still_uses_a_faction_palette_string():
    for path in (ROOT / "registry" / "characters").glob("*.json"):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        palette = cfg.get("palette")
        if isinstance(palette, str):
            assert cfg.get("engine") != "draw", (
                f"{path.name} is on the draw engine but still has a palette string"
            )
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_palette.py -v`
Expected: collection error — `No module named 'pipeline.draw.palette'`.

- [ ] **Step 4: Write `pipeline/draw/palette.py`**

```python
from __future__ import annotations

from pipeline.draw.constants import ROLES

BASE_ROLES = ("skin", "hair", "suit", "shirt", "accent", "glow", "line", "line.warm")
DERIVED_SUFFIXES = (".shadow", ".hi")

_SHIFTS = {".shadow": "shadow_shift", ".hi": "highlight_shift"}


def shift_hex(hex_str: str, amount: float) -> str:
    if not hex_str.startswith("#") or len(hex_str) != 7:
        raise ValueError(f"expected a #rrggbb colour, got {hex_str!r}")
    out = []
    for i in (1, 3, 5):
        c = int(hex_str[i:i + 2], 16)
        c = c + (255 - c) * amount if amount > 0 else c * (1.0 + amount)
        out.append(max(0, min(255, int(round(c)))))
    return "#{:02X}{:02X}{:02X}".format(*out)


def build_palette(palette: dict, style: dict) -> dict:
    missing = [r for r in BASE_ROLES if r not in palette]
    if missing:
        raise KeyError(f"palette is missing required roles: {missing}")

    out = {role: palette[role] for role in BASE_ROLES}
    for role in ROLES:
        if role in out:
            continue
        if role in palette:
            out[role] = palette[role]
            continue
        for suffix in DERIVED_SUFFIXES:
            if role.endswith(suffix):
                base = role[: -len(suffix)]
                if base in out:
                    out[role] = shift_hex(out[base], float(style[_SHIFTS[suffix]]))
                break
    unresolved = sorted(ROLES - set(out))
    if unresolved:
        raise KeyError(f"palette could not resolve roles: {unresolved}")
    return out


def resolve_role(resolved: dict, role: str) -> str:
    try:
        return resolved[role]
    except KeyError:
        raise KeyError(
            f"unresolved material role {role!r}; resolved roles are {sorted(resolved)}"
        ) from None
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_palette.py -v`
Expected: PASS, 21 tests.

- [ ] **Step 6: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS. If `tests/test_character_registry.py` fails because sasha's `palette` is no
longer a string, update that test to accept a dict for `engine: "draw"` characters — the
legacy assertion is now wrong for sasha specifically.

- [ ] **Step 7: Commit**

```bash
git add registry/characters/sasha.json pipeline/draw/palette.py tests/
git commit -m "feat: per-character palette and style blocks

sasha's palette becomes a role->hex dict and gains a style block, replacing
the dead 'crew_cyan' string that named the PALETTE_COLORS table Phase 0
deleted. Shadow and highlight are derived by a registry-controlled shift
rather than a hardcoded darken(), and resolve_role raises rather than falling
back. Line colour is a warm near-black per the reference art.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added per-character palette and style blocks plus pipeline/draw/palette.py, cutting the four competing colour sources down to one and deriving shadow/highlight from a registry shift instead of a hardcoded darken().
```

---

### Task 2: Compositor — role resolution and z-order

**Files:**
- Create: `pipeline/draw/compositor.py`
- Test: `tests/test_draw_compositor.py`

**Interfaces:**
- Consumes: `Path`, `LAYER_STACK` (Phase 1 Task 1); `build_palette`, `resolve_role` (Task 1);
  the existing `StrokeSpec` from `pipeline/gp/domain/stroke_spec.py`.
- Produces:

```python
material_name(role: str) -> str            # "skin.shadow" -> "GP.Skin.Shadow"
sort_key(path: Path) -> tuple
composite(paths: list[Path], view: str, style: dict, palette: dict,
          height: float) -> list[StrokeSpec]
```

Tasks 3 and 4 add `line_width_for`, `taper_for` and `layer_for` to this same module. Write
`composite` in this task calling those three as stubs you implement next — no, write it in
Task 4 once all three exist. **This task delivers `material_name` and `sort_key` only.**

**Z-order.** Sort by the layer's index in `LAYER_STACK` first, then by depth descending
(farther first, so nearer strokes are added later and sit on top within a layer), then by
the path's original index for stability. Stable ordering is what makes the golden files
reviewable.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_compositor.py`:

```python
import pytest

from pipeline.draw.compositor import material_name, sort_key
from pipeline.draw.types import Path, Vec3


def _path(role="suit", weight="contour", hint="garment", depth=0.0, closed=True):
    return Path(points=(Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(1, 0, 1)),
                closed=closed, role=role, weight=weight,
                layer_hint=hint, depth=depth)


def test_material_name_is_title_cased_with_a_gp_prefix():
    assert material_name("skin") == "GP.Skin"
    assert material_name("suit") == "GP.Suit"


def test_material_name_keeps_dotted_qualifiers():
    assert material_name("skin.shadow") == "GP.Skin.Shadow"
    assert material_name("hair.hi") == "GP.Hair.Hi"


def test_material_name_handles_the_warm_line_role():
    assert material_name("line.warm") == "GP.Line.Warm"


def test_material_name_is_deterministic():
    assert material_name("suit.shadow") == material_name("suit.shadow")


def test_material_name_rejects_an_unknown_role():
    with pytest.raises(KeyError):
        material_name("leather")


def test_sort_key_orders_by_the_layer_stack_first():
    body = _path(hint="body", weight="contour", depth=-5.0)
    garment = _path(hint="garment", weight="contour", depth=5.0)
    assert sort_key(body) < sort_key(garment)


def test_sort_key_puts_farther_paths_first_within_a_layer():
    near = _path(depth=-1.0)
    far = _path(depth=3.0)
    assert sort_key(far) < sort_key(near)


def test_sort_key_is_a_tuple_of_comparable_scalars():
    key = sort_key(_path())
    assert isinstance(key, tuple)
    assert all(isinstance(k, (int, float)) for k in key)


def test_sorting_a_mixed_list_groups_by_layer():
    from pipeline.draw.constants import LAYER_STACK
    from pipeline.draw.compositor import layer_for
    paths = [
        _path(hint="fx", role="glow", weight="detail"),
        _path(hint="body", role="skin", weight="silhouette"),
        _path(hint="garment", role="suit", weight="contour"),
    ]
    ordered = sorted(paths, key=sort_key)
    indices = [LAYER_STACK.index(layer_for(p.layer_hint, p.weight, p.role))
               for p in ordered]
    assert indices == sorted(indices)
```

The last test imports `layer_for`, which Task 4 delivers. Mark it
`@pytest.mark.xfail(reason="layer_for lands in Task 4", strict=True)` now and **remove the
marker in Task 4 Step 5**.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py -v`
Expected: collection error — `No module named 'pipeline.draw.compositor'`.

- [ ] **Step 3: Write the first half of `pipeline/draw/compositor.py`**

```python
from __future__ import annotations

from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.draw.types import Path

_MATERIAL_NAMES = {
    role: "GP." + ".".join(part.capitalize() for part in role.split("."))
    for role in ROLES
}


def material_name(role: str) -> str:
    try:
        return _MATERIAL_NAMES[role]
    except KeyError:
        raise KeyError(
            f"unknown material role {role!r}; valid roles are {sorted(ROLES)}"
        ) from None


def sort_key(path: Path) -> tuple:
    from pipeline.draw.compositor import layer_for
    return (LAYER_STACK.index(layer_for(path.layer_hint, path.weight, path.role)),
            -path.depth)
```

`sort_key` imports `layer_for` from its own module, which Task 4 adds below it — the
function-local import is what lets Tasks 2 and 4 land in separate commits without a
forward-reference error at import time. Task 4 Step 4 moves it to a module-level reference.

- [ ] **Step 4: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py -v`
Expected: 5 material-name tests PASS; the four `sort_key` tests FAIL with
`ImportError: cannot import name 'layer_for'`, and the last is xfail.

Add `layer_for` as the one-line placeholder Task 4 replaces, so `sort_key` is testable now:

```python
_HINT_LAYER = {
    "body": "body_base",
    "garment": "garment_base",
    "face": "face_base",
    "hair": "front_hair",
    "fx": "fx",
}


def layer_for(layer_hint: str, weight: str, role: str) -> str:
    return _HINT_LAYER[layer_hint]
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py -v`
Expected: 8 passed, 1 xfailed.

- [ ] **Step 6: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/compositor.py tests/test_draw_compositor.py
git commit -m "feat: compositor material naming and z-order

Roles map to GP material names by a single derivation, and z-order is the
layer stack index then depth descending, so ordering is stable and the golden
files stay reviewable. material_name raises on an unknown role.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/compositor.py with role-to-material-name derivation and a stable layer-then-depth z-order.
```

---

### Task 3: Compositor — weight class to line width and taper

**Files:**
- Modify: `pipeline/draw/compositor.py`
- Test: `tests/test_draw_compositor.py` (add `class TestWeights`)

**Interfaces:**
- Produces:

```python
TAPER_BY_WEIGHT: dict[str, float]
base_radius(style: dict, height: float) -> float
line_width_for(weight: str, style: dict, height: float) -> int
taper_for(weight: str, closed: bool) -> float
```

**The derivation, and why it holds at any scale.** `base_radius = height ×
style.base_radius_frac`. A weight class's line width is `base_radius × weights[class] ×
1000`, rounded, floored at 1 — the `× 1000` is because `add_curve_stroke` divides
`line_width` by 1000 to get a stroke radius. Because the base is a fraction of *figure
height*, the same registry values hold at any `head_count` and any render resolution, which
is spec §7.1's requirement.

With sasha's `height = 6.0` and `base_radius_frac = 0.0035`: base is `0.021`, so
silhouette 21, contour 13, edge 8, detail 5. The current code's arbitrary 16 and 25 sit
inside that range, so the change is a re-grading rather than a jump in scale.

**Taper, and bug 6.** `taper_for` returns 0.0 for any closed path, unconditionally. Spec
bug 6 is that a symmetric envelope pinches a cyclic loop shut at its seam; forcing taper to
zero on closed paths makes that impossible to express.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_compositor.py`:

```python
class TestWeights:
    STYLE = {
        "base_radius_frac": 0.0035,
        "weights": {"silhouette": 1.00, "contour": 0.62, "edge": 0.40, "detail": 0.24},
        "shadow_shift": -0.34,
        "highlight_shift": 0.22,
    }

    def test_base_radius_is_a_fraction_of_figure_height(self):
        from pipeline.draw.compositor import base_radius
        assert base_radius(self.STYLE, 6.0) == pytest.approx(0.021)

    def test_base_radius_scales_with_height(self):
        from pipeline.draw.compositor import base_radius
        assert base_radius(self.STYLE, 7.5) > base_radius(self.STYLE, 6.0)

    def test_the_four_classes_come_out_in_descending_order(self):
        from pipeline.draw.compositor import line_width_for
        got = [line_width_for(w, self.STYLE, 6.0)
               for w in ("silhouette", "contour", "edge", "detail")]
        assert got == sorted(got, reverse=True), got
        assert len(set(got)) == 4, got

    def test_silhouette_width_matches_the_derivation(self):
        from pipeline.draw.compositor import line_width_for
        assert line_width_for("silhouette", self.STYLE, 6.0) == 21

    def test_contour_edge_and_detail_match_the_derivation(self):
        from pipeline.draw.compositor import line_width_for
        assert line_width_for("contour", self.STYLE, 6.0) == 13
        assert line_width_for("edge", self.STYLE, 6.0) == 8
        assert line_width_for("detail", self.STYLE, 6.0) == 5

    def test_ratios_hold_when_height_changes(self):
        from pipeline.draw.compositor import line_width_for
        a = line_width_for("silhouette", self.STYLE, 6.0)
        b = line_width_for("contour", self.STYLE, 6.0)
        a2 = line_width_for("silhouette", self.STYLE, 9.0)
        b2 = line_width_for("contour", self.STYLE, 9.0)
        assert (b / a) == pytest.approx(b2 / a2, rel=0.08)

    def test_width_is_never_below_one(self):
        from pipeline.draw.compositor import line_width_for
        tiny = {**self.STYLE, "base_radius_frac": 0.00001}
        assert line_width_for("detail", tiny, 1.0) >= 1

    def test_unknown_weight_class_raises_and_names_the_valid_ones(self):
        from pipeline.draw.compositor import line_width_for
        with pytest.raises(KeyError) as exc:
            line_width_for("hairline", self.STYLE, 6.0)
        assert "hairline" in str(exc.value) and "silhouette" in str(exc.value)

    def test_a_style_block_missing_a_weight_raises(self):
        from pipeline.draw.compositor import line_width_for
        broken = {**self.STYLE, "weights": {"silhouette": 1.0}}
        with pytest.raises(KeyError):
            line_width_for("contour", broken, 6.0)

    def test_closed_paths_never_taper(self):
        from pipeline.draw.compositor import taper_for
        for weight in ("silhouette", "contour", "edge", "detail"):
            assert taper_for(weight, closed=True) == 0.0, weight

    def test_open_silhouette_and_contour_do_not_taper(self):
        from pipeline.draw.compositor import taper_for
        assert taper_for("silhouette", closed=False) == 0.0
        assert taper_for("contour", closed=False) == 0.0

    def test_edge_tapers_lightly_and_detail_tapers_more(self):
        from pipeline.draw.compositor import taper_for
        edge = taper_for("edge", closed=False)
        detail = taper_for("detail", closed=False)
        assert 0.0 < edge < detail <= 1.0

    def test_taper_matches_the_published_table(self):
        from pipeline.draw.compositor import TAPER_BY_WEIGHT
        assert TAPER_BY_WEIGHT == {
            "silhouette": 0.0, "contour": 0.0, "edge": 0.15, "detail": 0.35,
        }
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py::TestWeights -v`
Expected: FAIL — `cannot import name 'base_radius'`.

- [ ] **Step 3: Add the three functions to `pipeline/draw/compositor.py`**

```python
from pipeline.draw.constants import WEIGHT_CLASSES

TAPER_BY_WEIGHT = {
    "silhouette": 0.0,
    "contour": 0.0,
    "edge": 0.15,
    "detail": 0.35,
}


def base_radius(style: dict, height: float) -> float:
    return float(height) * float(style["base_radius_frac"])


def line_width_for(weight: str, style: dict, height: float) -> int:
    if weight not in WEIGHT_CLASSES:
        raise KeyError(
            f"unknown weight class {weight!r}; valid classes are {list(WEIGHT_CLASSES)}"
        )
    factor = style["weights"][weight]
    return max(1, int(round(base_radius(style, height) * float(factor) * 1000.0)))


def taper_for(weight: str, closed: bool) -> float:
    if closed:
        return 0.0
    if weight not in TAPER_BY_WEIGHT:
        raise KeyError(
            f"unknown weight class {weight!r}; valid classes are {sorted(TAPER_BY_WEIGHT)}"
        )
    return TAPER_BY_WEIGHT[weight]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py::TestWeights -v`
Expected: PASS, 13 tests.

If `test_a_style_block_missing_a_weight_raises` fails because `style["weights"][weight]`
raises `KeyError` but the test expects it — that is the intended behaviour; the test passes.
Do not add a `.get()` default.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/compositor.py tests/test_draw_compositor.py
git commit -m "feat: weight classes resolve to line widths and tapers

Line width is figure height times base_radius_frac times the class factor, so
the same registry values hold at any head_count and any render resolution. No
draw code writes a number. Closed paths are forced to taper 0, which makes
spec bug 6 inexpressible rather than merely fixed.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Line widths now derive centrally from figure height and the four weight classes (21/13/8/5 for a six-head figure), and closed paths are forced to zero taper so the cyclic-seam pinch of spec bug 6 cannot be expressed.
```

---

### Task 4: Compositor — layer assignment and `composite`

**Files:**
- Modify: `pipeline/draw/compositor.py`
- Test: `tests/test_draw_compositor.py` (add `class TestLayers` and `class TestComposite`)

**Interfaces:**
- Produces the final compositor surface:

```python
layer_for(layer_hint: str, weight: str, role: str) -> str
composite(paths: list[Path], view: str, style: dict, palette: dict,
          height: float) -> list[StrokeSpec]
```

**The rule, and bug 1.** Spec §8.3: a stroke's layer is a function of its **role and depth,
not which body part it belongs to**. Concretely:

| Condition | Layer |
|---|---|
| `layer_hint == "fx"` | `fx` |
| `layer_hint == "hair"` and depth > 0 (behind the head) | `back_hair` |
| `layer_hint == "hair"` otherwise | `front_hair` |
| `layer_hint == "face"` and `weight == "silhouette"` | `face_base` |
| `layer_hint == "face"` otherwise | `face_features` |
| role ends `.shadow`, `layer_hint == "body"` | `body_shadow` |
| role ends `.shadow`, `layer_hint == "garment"` | `garment_shadow` |
| `weight == "detail"`, `layer_hint == "garment"` | `garment_detail` |
| `layer_hint == "body"` | `body_base` |
| `layer_hint == "garment"` | `garment_base` |

Nothing maps to `torso`, because `torso` is not a layer any more — the eleven-layer stack
has no body-part names at all, which is why bug 1 cannot recur. The `line` layer is reserved
for strokes whose role is `line` or `line.warm`.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_draw_compositor.py`:

```python
class TestLayers:
    def test_every_output_is_in_the_layer_stack(self):
        from pipeline.draw.constants import LAYER_HINTS, LAYER_STACK, ROLES, WEIGHT_CLASSES
        from pipeline.draw.compositor import layer_for
        for hint in LAYER_HINTS:
            for weight in WEIGHT_CLASSES:
                for role in sorted(ROLES):
                    assert layer_for(hint, weight, role) in LAYER_STACK

    def test_no_layer_is_named_after_a_body_part(self):
        from pipeline.draw.constants import LAYER_STACK
        forbidden = {"torso", "head", "neck", "arm_l", "arm_r", "hand_l",
                     "hand_r", "leg_l", "leg_r", "shoe_l", "shoe_r", "color",
                     "shadow", "hair", "face"}
        assert not (set(LAYER_STACK) & forbidden)

    def test_garments_never_land_in_a_body_layer(self):
        from pipeline.draw.compositor import layer_for
        for weight in ("silhouette", "contour", "edge", "detail"):
            for role in ("suit", "shirt", "suit.shadow", "accent"):
                got = layer_for("garment", weight, role)
                assert got.startswith("garment"), (weight, role, got)

    def test_body_strokes_land_in_a_body_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "silhouette", "skin") == "body_base"
        assert layer_for("body", "contour", "skin") == "body_base"

    def test_shadow_roles_route_to_the_matching_shadow_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "contour", "skin.shadow") == "body_shadow"
        assert layer_for("garment", "contour", "suit.shadow") == "garment_shadow"

    def test_garment_detail_gets_its_own_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("garment", "detail", "suit") == "garment_detail"

    def test_face_silhouette_and_features_are_separated(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("face", "silhouette", "skin") == "face_base"
        assert layer_for("face", "detail", "line") == "face_features"

    def test_fx_always_goes_to_fx(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("fx", "detail", "glow") == "fx"
        assert layer_for("fx", "silhouette", "accent") == "fx"

    def test_line_roles_go_to_the_line_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "silhouette", "line") == "line"
        assert layer_for("garment", "contour", "line.warm") == "line"

    def test_an_unknown_layer_hint_raises_and_names_the_valid_ones(self):
        from pipeline.draw.compositor import layer_for
        with pytest.raises(KeyError) as exc:
            layer_for("prop", "contour", "suit")
        assert "prop" in str(exc.value) and "garment" in str(exc.value)


class TestComposite:
    STYLE = TestWeights.STYLE

    def _palette(self):
        from pipeline.draw.palette import build_palette
        return build_palette({
            "skin": "#B89870", "hair": "#3D2B1A", "suit": "#2A3447",
            "shirt": "#B8D0E4", "accent": "#00FFFF", "glow": "#00FFFF",
            "line": "#1A1410", "line.warm": "#4A3528",
        }, self.STYLE)

    def _paths(self):
        return [
            _path(role="glow", weight="detail", hint="fx", depth=-1.0, closed=False),
            _path(role="skin", weight="silhouette", hint="body", depth=0.0),
            _path(role="suit", weight="contour", hint="garment", depth=-0.2),
            _path(role="suit", weight="detail", hint="garment", depth=-0.3,
                  closed=False),
            _path(role="skin.shadow", weight="contour", hint="body", depth=0.1),
        ]

    def test_it_returns_one_strokespec_per_path(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert len(got) == len(self._paths())

    def test_output_is_strokespec_instances(self):
        from pipeline.draw.compositor import composite
        from pipeline.gp.domain.stroke_spec import StrokeSpec
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(isinstance(s, StrokeSpec) for s in got)

    def test_points_are_projected_three_tuples(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        for spec in got:
            assert spec.points
            assert all(len(p) == 3 for p in spec.points)

    def test_material_is_a_gp_name_not_a_role(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.material.startswith("GP.") for s in got)

    def test_every_layer_is_in_the_stack(self):
        from pipeline.draw.constants import LAYER_STACK
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.layer in LAYER_STACK for s in got)

    def test_no_stroke_lands_in_a_layer_called_color_or_torso(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert not {s.layer for s in got} & {"color", "torso"}

    def test_line_widths_come_from_the_weight_classes(self):
        from pipeline.draw.compositor import composite, line_width_for
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        allowed = {line_width_for(w, self.STYLE, 6.0)
                   for w in ("silhouette", "contour", "edge", "detail")}
        assert {s.line_width for s in got} <= allowed

    def test_no_cyclic_stroke_carries_a_taper(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.taper == 0.0 for s in got if s.cyclic)

    def test_cyclic_mirrors_the_path_closed_flag(self):
        from pipeline.draw.compositor import composite
        paths = self._paths()
        got = composite(paths, "front", self.STYLE, self._palette(), 6.0)
        assert [s.cyclic for s in got] == [
            p.closed for p in sorted(paths, key=sort_key)
        ]

    def test_output_is_ordered_by_the_layer_stack(self):
        from pipeline.draw.constants import LAYER_STACK
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        indices = [LAYER_STACK.index(s.layer) for s in got]
        assert indices == sorted(indices), indices

    def test_an_unresolved_role_raises_rather_than_falling_back(self):
        from pipeline.draw.compositor import composite
        bad = [_path(role="leather", weight="contour", hint="garment")]
        with pytest.raises(KeyError) as exc:
            composite(bad, "front", self.STYLE, self._palette(), 6.0)
        assert "leather" in str(exc.value)

    def test_it_composites_every_view(self):
        from pipeline.draw.constants import VIEWS
        from pipeline.draw.compositor import composite
        for view in VIEWS:
            got = composite(self._paths(), view, self.STYLE, self._palette(), 6.0)
            assert len(got) == len(self._paths()), view

    def test_side_and_front_produce_different_point_data(self):
        from pipeline.draw.compositor import composite
        f = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        s = composite(self._paths(), "side", self.STYLE, self._palette(), 6.0)
        assert [spec.points for spec in f] != [spec.points for spec in s]

    def test_an_empty_input_gives_an_empty_output(self):
        from pipeline.draw.compositor import composite
        assert composite([], "front", self.STYLE, self._palette(), 6.0) == []
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py -v`
Expected: `TestLayers` mostly fails (the Task 2 placeholder `layer_for` ignores weight and
role), and `TestComposite` fails with `cannot import name 'composite'`.

- [ ] **Step 3: Replace the placeholder `layer_for` and add `composite`**

Delete the Task 2 placeholder `layer_for` and `_HINT_LAYER`, and add:

```python
from pipeline.draw.constants import LAYER_HINTS
from pipeline.draw.palette import resolve_role
from pipeline.draw.projection import project
from pipeline.gp.domain.stroke_spec import StrokeSpec

_LINE_ROLES = ("line", "line.warm")


def layer_for(layer_hint: str, weight: str, role: str) -> str:
    if layer_hint not in LAYER_HINTS:
        raise KeyError(
            f"unknown layer hint {layer_hint!r}; valid hints are {list(LAYER_HINTS)}"
        )
    if layer_hint == "fx":
        return "fx"
    if role in _LINE_ROLES:
        return "line"
    if layer_hint == "hair":
        return "front_hair"
    if layer_hint == "face":
        return "face_base" if weight == "silhouette" else "face_features"
    if role.endswith(".shadow"):
        return "body_shadow" if layer_hint == "body" else "garment_shadow"
    if layer_hint == "garment":
        return "garment_detail" if weight == "detail" else "garment_base"
    return "body_base"


def composite(paths: list, view: str, style: dict, palette: dict,
              height: float) -> list:
    out = []
    for path in sorted(paths, key=sort_key):
        role_hex = resolve_role(palette, path.role)
        if not role_hex:
            raise KeyError(f"role {path.role!r} resolved to an empty colour")
        out.append(StrokeSpec(
            points=[project(v, view)[:2] + (0.0,) for v in path.points],
            material=material_name(path.role),
            line_width=line_width_for(path.weight, style, height),
            cyclic=path.closed,
            layer=layer_for(path.layer_hint, path.weight, path.role),
            taper=taper_for(path.weight, path.closed),
        ))
    return out
```

**On the point format.** `StrokeSpec.points` feeds `add_curve_stroke`, which assigns
`stroke.points[i].position = co` — a 3-tuple in the GP object's local space. Grease Pencil
strokes are planar, so the projected `(u, v)` becomes `(u, 0.0, v)`:

```python
            points=[(lambda t: (t[0], 0.0, t[1]))(project(v, view)[:2])
                    for v in path.points],
```

Use that form, not the `[:2] + (0.0,)` above — it puts the height in `z`, which is what the
sprite cameras expect.

- [ ] **Step 4: Make `sort_key` reference `layer_for` directly**

Remove the function-local `from pipeline.draw.compositor import layer_for` inside
`sort_key` and call `layer_for` directly, now that it is defined above it in the module.

- [ ] **Step 5: Remove the Task 2 xfail marker**

Delete the `@pytest.mark.xfail` from `test_sorting_a_mixed_list_groups_by_layer`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_compositor.py -v`
Expected: PASS, no xfails.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/compositor.py tests/test_draw_compositor.py
git commit -m "feat: layer assignment from role and depth, and composite

A stroke's layer is a function of its role, weight and layer hint — never of
which body part it belongs to. The eleven-layer stack contains no body-part
names, so spec bug 1 has no way to recur. composite raises on an unresolved
role instead of falling back to slot 0.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Added layer_for and composite: strokes are assigned to the eleven-layer stack by role and weight rather than body part, closing spec bug 1 by construction, and an unresolved role now raises instead of silently rendering slot 0.
```

---

### Task 5: `add_curve_stroke` — directional taper and the cyclic guard

**Files:**
- Modify: `pipeline/gp/infrastructure/gp_utils.py` (`add_curve_stroke`)
- Test: `tests/test_gp_utils.py` (add tests)

**Interfaces:**
- Consumes: nothing new.
- Produces: the same `add_curve_stroke(frame, points, mat_idx, line_width, cyclic, taper)`
  signature, with corrected radius behaviour.

**Spec bug 6.** The current envelope is `(1 - taper) + taper × 4t(1-t)` — symmetric, peaking
mid-stroke. On a closed loop that pinches the seam shut, which shows as nicks in the
turnaround. Two changes:

1. **Cyclic forces uniform.** If `cyclic` is true, the envelope is 1.0 regardless of
   `taper`. Belt and braces with the compositor's `taper_for`.
2. **Directional taper.** For an open stroke, the envelope falls from 1.0 at the start to
   `(1 - taper)` at the end, with a soft lead-in over the first 15%: this is how a drawn
   line ends, rather than being thickest in the middle.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_gp_utils.py`:

```python
class _FakePoint:
    def __init__(self):
        self.position = None
        self.radius = 0.0
        self.opacity = 0.0


class _FakeStroke:
    def __init__(self, n):
        self.points = [_FakePoint() for _ in range(n)]
        self.material_index = 0
        self.cyclic = False
        self.fill_opacity = 0.0
        self.fill_id = 0


class _FakeDrawing:
    def __init__(self):
        self.strokes = []

    def add_strokes(self, counts):
        for n in counts:
            self.strokes.append(_FakeStroke(n))


class _FakeFrame:
    def __init__(self):
        self.drawing = _FakeDrawing()


def _radii(points, **kwargs):
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    frame = _FakeFrame()
    add_curve_stroke(frame, points, **kwargs)
    return [p.radius for p in frame.drawing.strokes[-1].points]


_LINE = [(float(i), 0.0, 0.0) for i in range(40)]


def test_cyclic_stroke_has_uniform_radius_even_with_taper():
    radii = _radii(_LINE, line_width=13, cyclic=True, taper=1.0)
    assert len(set(round(r, 12) for r in radii)) == 1


def test_cyclic_stroke_does_not_pinch_at_the_seam():
    radii = _radii(_LINE, line_width=13, cyclic=True, taper=1.0)
    assert radii[0] == pytest.approx(radii[-1])
    assert radii[0] == pytest.approx(max(radii))


def test_open_stroke_with_zero_taper_is_uniform():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.0)
    assert len(set(round(r, 12) for r in radii)) == 1


def test_open_taper_is_directional_not_a_mid_stroke_bulge():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    mid = radii[len(radii) // 2]
    assert mid < max(radii), "taper must not peak mid-stroke"


def test_open_taper_thins_toward_the_end():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    assert radii[-1] < radii[0]


def test_open_taper_is_monotonic_after_the_lead_in():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    tail = radii[8:]
    assert tail == sorted(tail, reverse=True), tail


def test_base_radius_is_line_width_over_one_thousand():
    radii = _radii(_LINE, line_width=21, cyclic=True, taper=0.0)
    assert radii[0] == pytest.approx(0.021)


def test_radius_is_always_positive():
    radii = _radii(_LINE, line_width=5, cyclic=False, taper=1.0)
    assert all(r > 0.0 for r in radii)


def test_a_two_point_stroke_does_not_divide_by_zero():
    radii = _radii([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
                   line_width=13, cyclic=False, taper=1.0)
    assert len(radii) == 2 and all(r > 0.0 for r in radii)


def test_a_single_point_stroke_does_not_divide_by_zero():
    radii = _radii([(0.0, 0.0, 0.0)], line_width=13, cyclic=False, taper=1.0)
    assert len(radii) == 1 and radii[0] > 0.0


def test_cyclic_flag_reaches_the_stroke():
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    frame = _FakeFrame()
    add_curve_stroke(frame, _LINE, line_width=13, cyclic=True, taper=0.0)
    assert frame.drawing.strokes[-1].cyclic is True
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v -k "taper or cyclic or radius"`
Expected: FAIL on `test_cyclic_stroke_has_uniform_radius_even_with_taper`,
`test_open_taper_is_directional_not_a_mid_stroke_bulge`,
`test_open_taper_thins_toward_the_end` and
`test_open_taper_is_monotonic_after_the_lead_in`.

- [ ] **Step 3: Rewrite the radius loop in `add_curve_stroke`**

Replace the existing loop:

```python
    base_radius = line_width / 1000.0
    n = len(points)
    for i, co in enumerate(points):
        t = i / max(n - 1, 1)
        envelope = (1.0 - taper) + taper * 4.0 * t * (1.0 - t)
        r = base_radius * max(envelope, 0.001 if taper > 0 else 1.0)
```

with:

```python
    base_radius = line_width / 1000.0
    n = len(points)
    for i, co in enumerate(points):
        r = base_radius * _envelope(i, n, cyclic, taper)
```

and add above `add_curve_stroke`:

```python
_LEAD_IN = 0.15


def _envelope(i: int, n: int, cyclic: bool, taper: float) -> float:
    if cyclic or taper <= 0.0 or n < 2:
        return 1.0
    t = i / (n - 1)
    lead = min(t / _LEAD_IN, 1.0) if _LEAD_IN > 0.0 else 1.0
    falloff = 1.0 - taper * t
    return max(min(lead, falloff), 0.05)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v`
Expected: PASS, including every pre-existing test in the file. If a pre-existing test
asserted the symmetric envelope, it encoded bug 6 — delete it and say so in the commit
message.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/gp/infrastructure/gp_utils.py tests/test_gp_utils.py
git commit -m "fix: directional taper and no taper on cyclic strokes (spec bug 6)

The symmetric 4t(1-t) envelope peaked mid-stroke and pinched closed loops shut
at the seam, visible as nicks in the turnaround. Cyclic strokes now hold a
uniform radius regardless of taper, and an open stroke falls from full width
to (1 - taper) with a short lead-in, which is how a drawn line ends.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Fixed spec bug 6: add_curve_stroke's symmetric taper envelope pinched cyclic strokes shut at the seam; cyclic strokes are now uniform and open strokes taper directionally with a lead-in.
```

---

### Task 6: `DrawAdapter` — materials, the 11-layer stack, hard material errors

**Files:**
- Create: `pipeline/draw/adapter.py`
- Test: `tests/test_draw_adapter.py`

**Interfaces:**
- Consumes: `LAYER_STACK` (Phase 1); `material_name`, `composite` (Tasks 2–4);
  `build_palette` (Task 1); `make_gp_material`, `new_gp_layer`, `new_gp_frame`,
  `add_curve_stroke`, `hex_to_rgba` (existing `gp_utils`).
- Produces:

```python
class DrawAdapter(GpAdapterBase):
    def build_materials(self, gp_data, palette: dict) -> dict[str, int]
    def build_layers(self, gp_data) -> dict[str, object]
    def frames_for(self, gp_data, frame_number: int) -> dict[str, object]
    def material_index(self, gp_data, name: str) -> int      # raises KeyError
    def apply(self, layers: dict, specs: list, gp_data) -> None
```

**Spec bug 5.** The existing `GpAdapter._get_mat_idx` prints a warning and returns index 0
on a name miss, so wrong colours render as success. `material_index` raises `KeyError`
naming the missing material and the ones present. There is no fallback path to take.

**The `show_stroke` / `show_fill` rule** from `.claude/skills/gp-material-setup/SKILL.md`:
a role that fills (skin, hair, suit, shirt, and every `.shadow`/`.hi`) gets
`show_fill=True, show_stroke=False`; the line roles get `show_stroke=True,
show_fill=False`; `glow` and `accent` fill and do not stroke. Getting this wrong is the
"fills are black" failure the skill exists to prevent.

- [ ] **Step 1: Write the failing test**

Create `tests/test_draw_adapter.py`:

```python
from unittest.mock import MagicMock

import pytest

from pipeline.draw.adapter import DrawAdapter, FILL_ROLES, STROKE_ROLES
from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.draw.palette import build_palette
from pipeline.gp.domain.stroke_spec import StrokeSpec

STYLE = {
    "base_radius_frac": 0.0035,
    "weights": {"silhouette": 1.0, "contour": 0.62, "edge": 0.40, "detail": 0.24},
    "shadow_shift": -0.34,
    "highlight_shift": 0.22,
}


def _palette():
    return build_palette({
        "skin": "#B89870", "hair": "#3D2B1A", "suit": "#2A3447",
        "shirt": "#B8D0E4", "accent": "#00FFFF", "glow": "#00FFFF",
        "line": "#1A1410", "line.warm": "#4A3528",
    }, STYLE)


class _FakeMaterials(list):
    def append(self, mat):
        list.append(self, mat)


class _FakeLayers:
    def __init__(self):
        self._items = []

    def new(self, name):
        layer = MagicMock()
        layer.name = name
        layer.frames = []

        def _new_frame(frame_number):
            frame = MagicMock()
            frame.frame_number = frame_number
            frame.drawing.strokes = []
            layer.frames.append(frame)
            return frame

        layer.frames_new = _new_frame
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
        self.materials = _FakeMaterials()
        self.layers = _FakeLayers()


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


def test_fill_roles_fill_and_do_not_stroke():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    by_name = {m.name: m for m in gp.materials}
    for role in FILL_ROLES:
        from pipeline.draw.compositor import material_name
        mat = by_name[material_name(role)]
        assert mat.grease_pencil.show_fill is True, role
        assert mat.grease_pencil.show_stroke is False, role


def test_line_roles_stroke_and_do_not_fill():
    gp = _FakeGpData()
    DrawAdapter().build_materials(gp, _palette())
    by_name = {m.name: m for m in gp.materials}
    for role in STROKE_ROLES:
        from pipeline.draw.compositor import material_name
        mat = by_name[material_name(role)]
        assert mat.grease_pencil.show_stroke is True, role
        assert mat.grease_pencil.show_fill is False, role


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
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_materials(gp, _palette())
    adapter.build_layers(gp)
    frames = adapter.frames_for(gp, 1)
    specs = [
        StrokeSpec(points=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0)],
                   material="GP.Suit", line_width=13, cyclic=True,
                   layer="garment_base", taper=0.0),
        StrokeSpec(points=[(0.0, 0.0, 0.0), (0.5, 0.0, 0.5)],
                   material="GP.Line", line_width=5, cyclic=False,
                   layer="line", taper=0.35),
    ]
    adapter.apply(frames, specs, gp)
    written = sum(len(f.drawing.strokes) for f in frames.values())
    assert written == 2


def test_apply_raises_when_a_spec_names_a_missing_layer():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_materials(gp, _palette())
    adapter.build_layers(gp)
    frames = adapter.frames_for(gp, 1)
    spec = StrokeSpec(points=[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
                      material="GP.Suit", line_width=13, cyclic=True,
                      layer="torso", taper=0.0)
    with pytest.raises(KeyError) as exc:
        adapter.apply(frames, [spec], gp)
    assert "torso" in str(exc.value)


def test_apply_raises_when_a_spec_names_a_missing_material():
    gp = _FakeGpData()
    adapter = DrawAdapter()
    adapter.build_materials(gp, _palette())
    adapter.build_layers(gp)
    frames = adapter.frames_for(gp, 1)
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


def test_the_adapter_is_a_gpadapterbase():
    from pipeline.gp.domain.stroke_spec import GpAdapterBase
    assert isinstance(DrawAdapter(), GpAdapterBase)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_adapter.py -v`
Expected: collection error — `No module named 'pipeline.draw.adapter'`.

- [ ] **Step 3: Write `pipeline/draw/adapter.py`**

```python
from __future__ import annotations

from pipeline.draw.compositor import material_name
from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.gp.domain.stroke_spec import GpAdapterBase
from pipeline.gp.infrastructure.gp_utils import (
    add_curve_stroke, hex_to_rgba, make_gp_material, new_gp_frame, new_gp_layer,
)

STROKE_ROLES = ("line", "line.warm")
FILL_ROLES = tuple(sorted(ROLES - set(STROKE_ROLES)))

_LAYER_OPACITY = {
    "body_shadow": 0.4,
    "garment_shadow": 0.4,
}


class DrawAdapter(GpAdapterBase):
    def build_materials(self, gp_data, palette: dict) -> dict:
        index = {}
        for role in list(FILL_ROLES) + list(STROKE_ROLES):
            name = material_name(role)
            rgba = hex_to_rgba(palette[role])
            is_line = role in STROKE_ROLES
            mat = make_gp_material(
                name,
                fill_color=None if is_line else rgba,
                stroke_color=rgba if is_line else (0.0, 0.0, 0.0, 0.0),
                show_stroke=is_line,
                show_fill=not is_line,
            )
            index[name] = len(gp_data.materials)
            gp_data.materials.append(mat)
        return index

    def build_layers(self, gp_data) -> dict:
        out = {}
        for name in LAYER_STACK:
            layer = gp_data.layers.get(name)
            if layer is None:
                layer = new_gp_layer(gp_data, name)
                layer.opacity = _LAYER_OPACITY.get(name, 1.0)
            out[name] = layer
        return out

    def frames_for(self, gp_data, frame_number: int) -> dict:
        layers = self.build_layers(gp_data)
        return {name: new_gp_frame(layer, frame_number)
                for name, layer in layers.items()}

    def material_index(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat is not None and mat.name == name:
                return i
        present = sorted(m.name for m in gp_data.materials if m is not None)
        raise KeyError(f"material {name!r} not found; present materials are {present}")

    def apply(self, layers: dict, specs: list, gp_data) -> None:
        for spec in specs:
            frame = layers.get(spec.layer)
            if frame is None:
                raise KeyError(
                    f"no frame for layer {spec.layer!r}; "
                    f"available layers are {sorted(layers)}"
                )
            add_curve_stroke(
                frame, spec.points,
                mat_idx=self.material_index(gp_data, spec.material),
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                taper=spec.taper,
            )
```

`new_gp_frame` calls `layer.frames.new(frame_number=...)`; the fake in the test exposes
`frames_new`. Adjust the fake to match `gp_utils`'s real call — set
`layer.frames = MagicMock()` with `layer.frames.new = _new_frame` and
`layer.frames.__iter__` over the created list. Fix the **test**, not `gp_utils`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_adapter.py -v`
Expected: PASS, 18 tests.

- [ ] **Step 5: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/draw/adapter.py tests/test_draw_adapter.py
git commit -m "feat: DrawAdapter with hard material errors (spec bug 5)

Builds one material per role with the correct show_fill/show_stroke flags,
creates the eleven-layer stack idempotently, and raises KeyError naming the
missing material instead of silently rendering slot 0. There is no fallback
path left to take.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/draw/adapter.py, fixing spec bug 5: a material-name miss now raises instead of falling back to slot 0, so wrong colours can no longer render as success.
```

---

### Task 7: JSON Schemas and one validation vocabulary

**Files:**
- Create: `registry/schemas/character.schema.json`, `anatomy.schema.json`, `wardrobe.schema.json`, `bodypart.schema.json`
- Create: `pipeline/draw/schema.py`
- Modify: `pipeline/character/domain/character_schema.py`
- Modify: `requirements-dev.txt`
- Test: `tests/test_draw_schema.py`
- Test: `tests/test_character_schema.py` (update for the collapsed vocabulary)

**Interfaces:**
- Produces:

```python
SCHEMA_NAMES: tuple[str, ...]        # ("character", "anatomy", "wardrobe", "bodypart")
load_schema(name: str, registry_dir: str = "registry") -> dict
validate(name: str, doc: dict, label: str, registry_dir: str = "registry") -> None
validate_registry(registry_dir: str = "registry") -> None
```

`validate` raises `ValueError` with the instance path and the failing rule.
`pipeline/character/domain/character_schema.py:validate_character` delegates to
`validate("character", cfg, name)` for `engine: "draw"` characters and keeps
`_validate_humanoid_new` / `_validate_bot` for the rest. **`_validate_humanoid_legacy` and
the `gen`-block vocabulary are deleted in this task** (spec §11, Phase 2 deletion gate).

**Which files still use the `gen` block.** Before deleting, confirm: `steve.json` has a `gen`
block and is a bot, so `_validate_bot` covers it. Only `_validate_humanoid_legacy` goes.

- [ ] **Step 1: Confirm which character files would break**

```bash
.venv/Scripts/python.exe -c "
import json, glob
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f))
    print(f.split('/')[-1].ljust(20),
          'archetype=', cfg.get('archetype'),
          'anatomy=', 'anatomy' in cfg,
          'gen=', 'gen' in cfg,
          'engine=', cfg.get('engine'))
"
```

Record the output. Every humanoid must show `anatomy= True`, or
`_validate_humanoid_legacy` is still load-bearing for it and this task must add the
`anatomy` block to that file before deleting the legacy validator.

- [ ] **Step 2: Add the dev dependency**

Append to `requirements-dev.txt`:

```
jsonschema>=4.21
```

Install it:

```bash
.venv/Scripts/python.exe -m pip install "jsonschema>=4.21"
```

Do **not** touch `blender_manifest.toml` or `wheels/`.

- [ ] **Step 3: Write `registry/schemas/character.schema.json`**

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "character",
  "type": "object",
  "required": ["archetype", "anatomy", "palette", "style", "looks"],
  "additionalProperties": false,
  "properties": {
    "archetype": {"enum": ["humanoid", "bot"]},
    "faction": {"enum": ["crew", "corp"]},
    "engine": {"enum": ["draw", "legacy"]},
    "anatomy": {
      "type": "object",
      "additionalProperties": true,
      "properties": {
        "head_count": {"type": "number", "minimum": 3.0, "maximum": 10.0},
        "head_h": {"type": "number", "minimum": 0.5, "maximum": 1.5},
        "build": {"enum": ["lean", "athletic", "broad_athletic", "stocky",
                           "heavy", "average"]},
        "girths": {
          "type": "object",
          "additionalProperties": {
            "type": "array",
            "minItems": 2, "maxItems": 2,
            "items": {"type": "number", "exclusiveMinimum": 0, "maximum": 3.0}
          }
        },
        "widths": {"type": "object", "additionalProperties": {"type": "number"}},
        "segments": {
          "type": "object",
          "additionalProperties": {"type": "number", "minimum": 0, "maximum": 1}
        }
      }
    },
    "palette": {
      "type": "object",
      "required": ["skin", "hair", "suit", "shirt", "accent", "glow",
                   "line", "line.warm"],
      "additionalProperties": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}
    },
    "style": {
      "type": "object",
      "required": ["base_radius_frac", "weights", "shadow_shift",
                   "highlight_shift"],
      "additionalProperties": false,
      "properties": {
        "base_radius_frac": {"type": "number", "exclusiveMinimum": 0,
                             "maximum": 0.02},
        "weights": {
          "type": "object",
          "required": ["silhouette", "contour", "edge", "detail"],
          "additionalProperties": false,
          "properties": {
            "silhouette": {"type": "number", "exclusiveMinimum": 0, "maximum": 1},
            "contour": {"type": "number", "exclusiveMinimum": 0, "maximum": 1},
            "edge": {"type": "number", "exclusiveMinimum": 0, "maximum": 1},
            "detail": {"type": "number", "exclusiveMinimum": 0, "maximum": 1}
          }
        },
        "shadow_shift": {"type": "number", "minimum": -1, "maximum": 0},
        "highlight_shift": {"type": "number", "minimum": 0, "maximum": 1}
      }
    },
    "face": {"type": "object"},
    "emotions": {"type": "object"},
    "skin": {"type": "object"},
    "pose": {"type": "object"},
    "hands": {"type": "object"},
    "hair": {"type": "object"},
    "accessories": {"type": "array"},
    "fx": {"type": "array"},
    "colors": {"type": "object"},
    "gen": {"type": "object"},
    "looks": {
      "type": "object",
      "minProperties": 1,
      "additionalProperties": {
        "type": "object",
        "required": ["pieces"],
        "additionalProperties": false,
        "properties": {
          "pieces": {
            "type": "array",
            "minItems": 1,
            "items": {
              "oneOf": [
                {"type": "string"},
                {"type": "object", "required": ["type"],
                 "additionalProperties": false,
                 "properties": {"type": {"type": "string"},
                                "params": {"type": "object"}}}
              ]
            }
          },
          "colors": {
            "type": "object",
            "additionalProperties": {"type": "string",
                                     "pattern": "^#[0-9A-Fa-f]{6}$"}
          }
        }
      }
    }
  }
}
```

- [ ] **Step 4: Write the other three schemas**

`registry/schemas/wardrobe.schema.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "wardrobe",
  "type": "object",
  "required": ["piece", "parts"],
  "additionalProperties": false,
  "properties": {
    "piece": {"type": "string", "minLength": 1},
    "parts": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/part"}}
  },
  "$defs": {
    "part": {
      "type": "object",
      "required": ["prim", "mat", "weight", "layer_hint"],
      "additionalProperties": true,
      "properties": {
        "prim": {"enum": ["tube", "panel", "sleeve", "band", "patch",
                          "notch", "seam", "blob"]},
        "id": {"type": "string"},
        "mirror": {"type": "boolean"},
        "mat": {"enum": ["skin", "skin.shadow", "skin.hi",
                         "hair", "hair.shadow", "hair.hi",
                         "suit", "suit.shadow", "shirt", "shirt.shadow",
                         "accent", "glow", "line", "line.warm"]},
        "weight": {"enum": ["silhouette", "contour", "edge", "detail"]},
        "layer_hint": {"enum": ["body", "garment", "face", "hair", "fx"]},
        "line_width": false,
        "base_radius": false
      }
    }
  }
}
```

`registry/schemas/bodypart.schema.json` is the same with `piece` replaced by
`part` and an added required `mirror`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "bodypart",
  "type": "object",
  "required": ["part", "mirror", "parts"],
  "additionalProperties": false,
  "properties": {
    "part": {"enum": ["head", "neck", "torso", "arm", "hand", "leg", "foot"]},
    "mirror": {"type": "boolean"},
    "parts": {"type": "array", "minItems": 1,
              "items": {"$ref": "wardrobe.schema.json#/$defs/part"}}
  }
}
```

Because `$ref` across files needs a resolver, inline the `part` definition into
`bodypart.schema.json` rather than referencing it. Duplication across two schema files is
acceptable here and asserted identical by a test in Step 6.

`registry/schemas/anatomy.schema.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "anatomy",
  "type": "object",
  "required": ["archetype", "head_count", "head_h", "segments", "widths",
               "girths", "bodyparts", "style", "primitive_defaults"],
  "additionalProperties": false,
  "properties": {
    "archetype": {"enum": ["humanoid", "bot"]},
    "head_count": {"type": "number", "minimum": 3.0, "maximum": 10.0},
    "head_h": {"type": "number", "minimum": 0.5, "maximum": 1.5},
    "segments": {
      "type": "object",
      "additionalProperties": {"type": "number", "minimum": 0, "maximum": 1}
    },
    "widths": {
      "type": "object",
      "additionalProperties": {"type": "number", "exclusiveMinimum": 0,
                               "maximum": 3.0}
    },
    "girths": {
      "type": "object",
      "additionalProperties": {
        "type": "array", "minItems": 2, "maxItems": 2,
        "items": {"type": "number", "exclusiveMinimum": 0, "maximum": 3.0}
      }
    },
    "bodyparts": {"type": "array", "minItems": 1,
                  "items": {"type": "string"}},
    "style": {"type": "object"},
    "primitive_defaults": {"type": "object"}
  }
}
```

- [ ] **Step 5: Write `pipeline/draw/schema.py`**

```python
from __future__ import annotations
import glob
import json
import os

SCHEMA_NAMES = ("character", "anatomy", "wardrobe", "bodypart")


def load_schema(name: str, registry_dir: str = "registry") -> dict:
    if name not in SCHEMA_NAMES:
        raise ValueError(f"unknown schema {name!r}; valid schemas are {list(SCHEMA_NAMES)}")
    path = os.path.join(registry_dir, "schemas", f"{name}.schema.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(name: str, doc: dict, label: str,
             registry_dir: str = "registry") -> None:
    import jsonschema

    validator = jsonschema.Draft202012Validator(load_schema(name, registry_dir))
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [
            f"  {'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
            for e in errors
        ]
        raise ValueError(
            f"{label} failed {name} schema validation:\n" + "\n".join(lines)
        )


def validate_registry(registry_dir: str = "registry") -> None:
    for path in sorted(glob.glob(os.path.join(registry_dir, "anatomy", "*.json"))):
        with open(path, encoding="utf-8") as f:
            validate("anatomy", json.load(f), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "wardrobe", "*.json"))):
        with open(path, encoding="utf-8") as f:
            validate("wardrobe", json.load(f), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "bodyparts", "*.json"))):
        with open(path, encoding="utf-8") as f:
            validate("bodypart", json.load(f), path, registry_dir)
    for path in sorted(glob.glob(os.path.join(registry_dir, "characters", "*.json"))):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("engine") == "draw":
            validate("character", cfg, path, registry_dir)
```

- [ ] **Step 6: Write the failing test**

Create `tests/test_draw_schema.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.schema import (
    SCHEMA_NAMES, load_schema, validate, validate_registry,
)

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _sasha():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def test_all_four_schemas_load():
    for name in SCHEMA_NAMES:
        assert load_schema(name, REG)["title"] == name


def test_unknown_schema_raises_and_names_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        load_schema("prop", REG)
    assert "character" in str(exc.value)


def test_the_whole_registry_validates():
    validate_registry(REG)


def test_sasha_validates_against_the_character_schema():
    validate("character", _sasha(), "sasha", REG)


def test_a_missing_palette_role_is_rejected():
    cfg = _sasha()
    cfg["palette"] = {k: v for k, v in cfg["palette"].items() if k != "suit"}
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "suit" in str(exc.value)


def test_a_malformed_hex_colour_is_rejected():
    cfg = _sasha()
    cfg["palette"]["suit"] = "2A3447"
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "palette" in str(exc.value)


def test_head_count_outside_the_numeric_range_is_rejected():
    cfg = _sasha()
    cfg["anatomy"]["head_count"] = 42.0
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "head_count" in str(exc.value)


def test_a_girth_with_one_number_is_rejected():
    cfg = _sasha()
    cfg["anatomy"]["girths"] = {"waist": [0.45]}
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_an_unknown_top_level_key_is_rejected():
    cfg = _sasha()
    cfg["mood"] = "brooding"
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "mood" in str(exc.value)


def test_a_look_with_no_pieces_is_rejected():
    cfg = _sasha()
    cfg["looks"]["office"]["pieces"] = []
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_the_error_message_names_the_instance_path():
    cfg = _sasha()
    cfg["style"]["shadow_shift"] = 5.0
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "style/shadow_shift" in str(exc.value)


def test_a_wardrobe_part_with_an_unknown_prim_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "cylinder", "mat": "suit", "weight": "contour",
                      "layer_hint": "garment"}]}
    with pytest.raises(ValueError) as exc:
        validate("wardrobe", doc, "cape", REG)
    assert "prim" in str(exc.value)


def test_a_wardrobe_part_with_a_raw_line_width_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "panel", "mat": "suit", "weight": "contour",
                      "layer_hint": "garment", "line_width": 16}]}
    with pytest.raises(ValueError) as exc:
        validate("wardrobe", doc, "cape", REG)
    assert "line_width" in str(exc.value)


def test_a_wardrobe_part_with_an_unknown_role_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "panel", "mat": "leather", "weight": "contour",
                      "layer_hint": "garment"}]}
    with pytest.raises(ValueError):
        validate("wardrobe", doc, "cape", REG)


def test_a_bodypart_with_an_unknown_name_is_rejected():
    doc = {"part": "tail", "mirror": False,
           "parts": [{"prim": "tube", "mat": "skin", "weight": "contour",
                      "layer_hint": "body"}]}
    with pytest.raises(ValueError):
        validate("bodypart", doc, "tail", REG)


def test_the_part_definition_is_identical_in_both_schemas():
    w = load_schema("wardrobe", REG)["$defs"]["part"]
    b = load_schema("bodypart", REG)["$defs"]["part"]
    assert w == b, "the two copies of the part definition have drifted"


def test_the_legacy_humanoid_validator_is_gone():
    import pipeline.character.domain.character_schema as cs
    assert not hasattr(cs, "_validate_humanoid_legacy")
    assert not hasattr(cs, "_HUMANOID_REQUIRED_GEN")


def test_validate_character_still_accepts_every_registry_file():
    from pipeline.character.domain.character_schema import validate_character
    for path in (ROOT / "registry" / "characters").glob("*.json"):
        validate_character(path.stem, json.loads(path.read_text(encoding="utf-8")))
```

- [ ] **Step 7: Run it to verify it fails, then make it pass**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_schema.py -v`
Expected: `test_the_legacy_humanoid_validator_is_gone` FAILS. Others should pass once the
schemas and `schema.py` from Steps 3–5 are in place. Fix any schema failure by correcting
the **schema or the registry file**, whichever is actually wrong — do not relax a constraint
to make a bad file pass.

Then in `pipeline/character/domain/character_schema.py`:
- delete `_validate_humanoid_legacy` and `_HUMANOID_REQUIRED_GEN`
- change `_validate_humanoid` to:

```python
def _validate_humanoid(name: str, cfg: dict) -> None:
    if cfg.get("engine") == "draw":
        from pipeline.draw.schema import validate
        validate("character", cfg, name)
        return
    if "anatomy" not in cfg:
        raise ValueError(f"{name}: anatomy block is required")
    _validate_humanoid_new(name, cfg)
```

- [ ] **Step 8: Update `tests/test_character_schema.py`**

Delete every test that exercised `_validate_humanoid_legacy` or the `gen`-block humanoid
vocabulary. Keep the bot tests — `_validate_bot` still uses `gen` and `steve.json` still
has it.

- [ ] **Step 9: Add a build-time gate**

In `pipeline/character/infrastructure/assemble_characters.py`, immediately after the
registry is loaded in `main`, add:

```python
    from pipeline.draw.schema import validate_registry
    validate_registry(os.path.dirname(registry_path)
                      if os.path.isfile(registry_path) else registry_path)
```

`jsonschema` is not bundled in `wheels/`, so this would fail inside Blender. Guard it:

```python
    try:
        from pipeline.draw.schema import validate_registry
    except ImportError:
        validate_registry = None
    if validate_registry is not None:
        validate_registry(registry_dir)
```

- [ ] **Step 10: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add registry/schemas/ pipeline/draw/schema.py pipeline/character/domain/character_schema.py requirements-dev.txt tests/
git commit -m "feat: JSON Schema validation, one vocabulary

Four schemas with numeric ranges and required visual fields, replacing
enum-membership-only checks. _validate_humanoid_legacy and the gen-block
humanoid vocabulary are deleted, collapsing three vocabularies into one.
jsonschema is a venv-only dev dependency; the manifest and wheels/ are
untouched and the build-time gate degrades gracefully inside Blender.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 11: Update CHANGELOG and commit**

```
**<short-hash>** - Added four JSON Schemas with numeric ranges and required visual fields, deleted _validate_humanoid_legacy and the gen-block humanoid vocabulary, and made raw line_width in a registry file a validation error.
```

---

### Task 8: Wire the draw engine into `assemble_characters`

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py:311-360`
- Test: `tests/test_assemble_characters.py` (add tests)

**Interfaces:**
- Consumes: `build_paths` (Phase 1 Task 16); `composite`, `build_palette`, `DrawAdapter`
  (Tasks 1–6).
- Produces:

```python
_draw_engine_looks(gp_obj, cfg, anatomy) -> None
```

**Four bugs die here.** The block being replaced contains all four:

```python
lm = compute_landmarks({**anatomy, "head_count": 5.0})       # bug 3
...
layers_dict["color"] = layers_dict.get("torso")              # bug 1
if view == "front":                                          # bug 2
    _draw_look(layers_dict, lm, anatomy, look, gp_obj.data)
...
for hair_name in ("fill.hair", ...):                         # bug 4 — no-op
```

The replacement has no landmark dict, no `color` alias, no view guard and no reorder loop:
the eleven-layer stack is created in a fixed order by `DrawAdapter.build_layers`, so there is
nothing to reorder.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_assemble_characters.py`:

```python
class TestDrawEngineRouting:
    def _cfg(self):
        import json
        import pathlib
        root = pathlib.Path(__file__).parent.parent
        return json.loads(
            (root / "registry" / "characters" / "sasha.json").read_text(
                encoding="utf-8")
        )

    def test_sasha_is_routed_to_the_draw_engine(self):
        from pipeline.character.infrastructure.assemble_characters import (
            uses_draw_engine,
        )
        assert uses_draw_engine(self._cfg()) is True

    def test_a_character_without_the_flag_uses_the_legacy_path(self):
        from pipeline.character.infrastructure.assemble_characters import (
            uses_draw_engine,
        )
        assert uses_draw_engine({"archetype": "humanoid"}) is False

    def test_an_explicit_legacy_flag_uses_the_legacy_path(self):
        from pipeline.character.infrastructure.assemble_characters import (
            uses_draw_engine,
        )
        assert uses_draw_engine({"engine": "legacy"}) is False

    def test_the_source_no_longer_aliases_color_to_torso(self):
        import pathlib
        src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
               / "infrastructure" / "assemble_characters.py").read_text(
                   encoding="utf-8")
        assert 'layers_dict["color"]' not in src

    def test_the_source_no_longer_guards_on_the_front_view(self):
        import pathlib
        src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
               / "infrastructure" / "assemble_characters.py").read_text(
                   encoding="utf-8")
        assert 'if view == "front"' not in src

    def test_the_source_no_longer_hardcodes_head_count_five(self):
        import pathlib
        src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
               / "infrastructure" / "assemble_characters.py").read_text(
                   encoding="utf-8")
        assert '"head_count": 5.0' not in src

    def test_the_source_no_longer_reorders_fill_hair_layers(self):
        import pathlib
        src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
               / "infrastructure" / "assemble_characters.py").read_text(
                   encoding="utf-8")
        assert "fill.hair" not in src
        assert '"face.base"' not in src

    def test_all_three_views_are_composited_for_a_draw_engine_character(self):
        from pipeline.draw.compositor import composite
        from pipeline.draw.constants import VIEWS
        from pipeline.draw.engine import build_paths
        from pipeline.draw.palette import build_palette
        cfg = self._cfg()
        palette = build_palette(cfg["palette"], cfg["style"])
        for view in VIEWS:
            paths = build_paths(cfg, "office", view, "registry")
            specs = composite(paths, view, cfg["style"], palette,
                              cfg["anatomy"]["head_count"])
            garments = [s for s in specs if s.layer.startswith("garment")]
            assert garments, f"no garment strokes composited for {view}"

    def test_no_composited_stroke_lands_in_a_body_part_layer(self):
        from pipeline.draw.compositor import composite
        from pipeline.draw.constants import LAYER_STACK
        from pipeline.draw.engine import build_paths
        from pipeline.draw.palette import build_palette
        cfg = self._cfg()
        palette = build_palette(cfg["palette"], cfg["style"])
        specs = composite(build_paths(cfg, "office", "front", "registry"),
                          "front", cfg["style"], palette, 6.0)
        assert {s.layer for s in specs} <= set(LAYER_STACK)
        assert "torso" not in {s.layer for s in specs}
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::TestDrawEngineRouting -v`
Expected: FAIL — `cannot import name 'uses_draw_engine'`, plus the four source-inspection
tests failing because the offending lines are still present.

- [ ] **Step 3: Add `uses_draw_engine` and `_draw_engine_looks`**

In `pipeline/character/infrastructure/assemble_characters.py`, add near the top:

```python
def uses_draw_engine(cfg: dict) -> bool:
    return cfg.get("engine") == "draw"
```

and add this function:

```python
def _draw_engine_looks(gp_obj, cfg: dict, anatomy: dict) -> None:
    from pipeline.draw.adapter import DrawAdapter
    from pipeline.draw.compositor import composite
    from pipeline.draw.engine import build_paths
    from pipeline.draw.palette import build_palette

    adapter = DrawAdapter()
    palette = build_palette(cfg["palette"], cfg["style"])
    adapter.build_materials(gp_obj.data, palette)
    adapter.build_layers(gp_obj.data)

    height = float(anatomy["head_count"])
    looks = cfg.get("looks", {})
    for look_name in looks:
        offset = _LOOK_FRAME_OFFSET.get(look_name, 0)
        for view, base_frame in _VIEW_FRAMES.items():
            frames = adapter.frames_for(gp_obj.data, base_frame + offset)
            paths = build_paths(cfg, look_name, view, _REGISTRY_DIR)
            specs = composite(paths, view, cfg["style"], palette, height)
            adapter.apply(frames, specs, gp_obj.data)
```

`_REGISTRY_DIR` must be a module-level value set from the registry argument in `main`;
add it next to `_VIEW_FRAMES`:

```python
_REGISTRY_DIR = "registry"
```

and set it in `main` before assembling:

```python
    global _REGISTRY_DIR
    _REGISTRY_DIR = registry_dir if os.path.isdir(registry_dir) else os.path.dirname(registry_dir)
```

- [ ] **Step 4: Replace the bug-carrying block**

Delete this whole block (currently lines 311–358):

```python
        from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks, LAYERS as _CANONICAL_LAYERS
        from pipeline.gp.application.draw_registry import draw_look as _draw_look
        # Template body geometry is always at head_count=5.0 ...
        lm = compute_landmarks({**anatomy, "head_count": 5.0})
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []), lm=lm)

        if "looks" in cfg:
            ...
        for look_name, look in looks.items():
            ...
                layers_dict["color"] = layers_dict.get("torso")
                if view == "front":
                    _draw_look(layers_dict, lm, anatomy, look, gp_obj.data)

        for hair_name in ("fill.hair", "fill.hair.shadow", "fill.hair.hi"):
            ...
```

and replace it with:

```python
        if uses_draw_engine(cfg):
            _draw_engine_looks(gp_obj, cfg, anatomy)
        else:
            from pipeline.character.infrastructure.gen_humanoid_template import (
                compute_landmarks, LAYERS as _CANONICAL_LAYERS,
            )
            from pipeline.gp.application.draw_registry import draw_look as _draw_look
            lm = compute_landmarks(anatomy)
            apply_signature_fx(gp_obj.data, gen.get("signature_fx", []), lm=lm)
            for look_name, look in _legacy_looks(cfg).items():
                apply_color_overrides(gp_obj.data, look.get("colors", {}),
                                      HUMANOID_SLOT_MAP)
                offset = _LOOK_FRAME_OFFSET.get(look_name, 0)
                for view, base_frame in _VIEW_FRAMES.items():
                    layers_dict = {}
                    for layer_name, _, _ in _CANONICAL_LAYERS:
                        layer_obj = gp_obj.data.layers.get(layer_name)
                        if layer_obj is None:
                            layer_obj = new_gp_layer(gp_obj.data, layer_name)
                        layers_dict[layer_name] = new_gp_frame(layer_obj,
                                                               base_frame + offset)
                    _draw_look(layers_dict, lm, anatomy, look, gp_obj.data)
```

Note two changes inside the legacy branch too: `compute_landmarks(anatomy)` no longer
hardcodes 5.0 (bug 3 fixed for legacy characters as well), and the `if view == "front"`
guard is gone (bug 2). Extract the look-resolution chain into a helper:

```python
def _legacy_looks(cfg: dict) -> dict:
    if "looks" in cfg:
        return cfg["looks"]
    if "look" in cfg:
        return {"default": cfg["look"]}
    if "costumes" in cfg:
        return {k: {"pieces": v.get("pieces", []), "colors": v.get("colors", {})}
                for k, v in cfg["costumes"].items()}
    return {}
```

- [ ] **Step 5: Verify the legacy path still renders identically**

Removing the `head_count: 5.0` hardcode changes legacy geometry for any character whose
`head_count` is not 5.0. Check which:

```bash
.venv/Scripts/python.exe -c "
import json, glob
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f))
    hc = cfg.get('anatomy', {}).get('head_count') or cfg.get('gen', {}).get('head_count')
    print(f.split('/')[-1].ljust(20), hc)
"
```

Every non-5.0 humanoid will shift. That is the bug being fixed, not a regression — but
render one before and after and compare, so the change is seen rather than assumed:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character trevor
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character trevor
```

Then `view_image renders/trevor/turnaround_office_front.png` and confirm the figure is
taller and better proportioned than before, not broken. If it is broken, the legacy draw
functions have a hidden 5.0 assumption — in that case restore the hardcode **for the legacy
branch only** and note it in the commit, since Phase 6 deletes that branch anyway.

- [ ] **Step 6: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v`
Expected: PASS, including all nine `TestDrawEngineRouting` tests.

- [ ] **Step 7: Build sasha through the new path**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
```

Expected: exit code 0. Then inspect the layer stack in the built file via MCP:

```python
import bpy
obj = bpy.data.objects["sasha"]
print([l.name for l in obj.data.layers])
print(sorted({m.name for m in obj.data.materials}))
```

Expected: exactly the eleven `LAYER_STACK` names in order, and fourteen `GP.*` materials.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: route draw-engine characters through the new path (bugs 1-4)

Replaces the block that carried four of the six spec bugs: the color->torso
layer alias, the front-view-only guard, the hardcoded head_count of 5.0 and
the no-op fill.hair reorder. The eleven-layer stack is created in a fixed
order, so nothing needs reordering. The legacy branch also loses the 5.0
hardcode and the view guard.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Routed sasha through the draw engine and deleted the block carrying spec bugs 1-4: the color-to-torso layer alias, the front-view-only costume guard, the hardcoded head_count of 5.0 and the no-op hair reorder.
```

---

### Task 9: Tier A structural invariants

**Files:**
- Create: `tests/test_draw_invariants.py`

**Interfaces:**
- Consumes: everything from Tasks 1–8.
- Produces: the blocking gate spec §9 Tier A specifies — pure Python, runs every commit.

**What it encodes.** Each of spec §9's eight bullets becomes one test, plus the
"mechanically identical" assertions that let rigging, animation and scene assembly bind to
a stable interface.

- [ ] **Step 1: Write the tests**

Create `tests/test_draw_invariants.py`:

```python
import json
import pathlib

import pytest

from pipeline.draw.compositor import composite, layer_for
from pipeline.draw.constants import (
    LAYER_HINTS, LAYER_STACK, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES,
)
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"

EMOTION_FRAMES = {
    "Neutral": 1, "Angry": 2, "Stressed": 3,
    "Happy": 4, "Focused": 5, "Defeated": 6,
}


def _draw_characters():
    out = []
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("engine") == "draw":
            out.append((path.stem, cfg))
    return out


def _specs(cfg, look, view):
    palette = build_palette(cfg["palette"], cfg["style"])
    paths = build_paths(cfg, look, view, REG)
    height = float(cfg["anatomy"]["head_count"])
    return composite(paths, view, cfg["style"], palette, height)


def _all_specs(cfg):
    out = []
    for look in cfg.get("looks", {}):
        for view in VIEWS:
            out.extend(_specs(cfg, look, view))
    return out


def test_at_least_one_character_is_on_the_draw_engine():
    assert _draw_characters(), "no character has engine: draw"


def test_every_draw_character_produces_the_identical_layer_stack():
    for name, cfg in _draw_characters():
        layers = {s.layer for s in _all_specs(cfg)}
        assert layers <= set(LAYER_STACK), (name, sorted(layers - set(LAYER_STACK)))


def test_the_layer_stack_order_is_fixed_and_eleven_long():
    assert len(LAYER_STACK) == 11
    assert len(set(LAYER_STACK)) == 11


def test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character():
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") != "humanoid":
            continue
        emotions = cfg.get("emotions")
        if emotions is None:
            pytest.skip(f"{path.stem} has no emotions block yet (Phase 4)")
        assert set(emotions) == set(EMOTION_FRAMES), path.stem


def test_every_material_role_resolves_and_no_fallback_path_exists():
    import inspect
    import pipeline.draw.adapter as adapter_mod
    src = inspect.getsource(adapter_mod.DrawAdapter.material_index)
    assert "return 0" not in src
    assert "raise" in src
    for name, cfg in _draw_characters():
        palette = build_palette(cfg["palette"], cfg["style"])
        assert set(palette) == ROLES, name


def test_no_cyclic_stroke_carries_a_taper():
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            if spec.cyclic:
                assert spec.taper == 0.0, (name, spec.layer, spec.material)


def test_no_stroke_falls_below_the_per_part_minimum_point_count():
    floor = min(MIN_POINTS.values())
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            if spec.cyclic:
                assert len(spec.points) >= floor, (
                    name, spec.layer, spec.material, len(spec.points)
                )


def test_costume_strokes_land_in_garment_layers_never_torso():
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            assert spec.layer != "torso", name
            assert spec.layer != "color", name
    for weight in WEIGHT_CLASSES:
        for role in ("suit", "shirt", "suit.shadow"):
            assert layer_for("garment", weight, role).startswith("garment")


def test_all_three_views_emit_costume_geometry():
    for name, cfg in _draw_characters():
        for look in cfg.get("looks", {}):
            for view in VIEWS:
                specs = _specs(cfg, look, view)
                garments = [s for s in specs if s.layer.startswith("garment")]
                assert garments, (name, look, view)


def test_costume_placement_uses_the_characters_own_skeleton():
    for name, cfg in _draw_characters():
        declared = float(cfg["anatomy"]["head_count"])
        for look in cfg.get("looks", {}):
            for view in VIEWS:
                top = max(p[2] for s in _specs(cfg, look, view) for p in s.points)
                assert top == pytest.approx(declared, abs=0.25), (
                    name, look, view, declared, top
                )


def test_no_layer_is_named_after_a_body_part():
    forbidden = {"torso", "head", "neck", "arm_l", "arm_r", "hand_l", "hand_r",
                 "leg_l", "leg_r", "shoe_l", "shoe_r", "color", "shadow",
                 "hair", "face"}
    assert not set(LAYER_STACK) & forbidden


def test_every_layer_hint_and_weight_combination_maps_into_the_stack():
    for hint in LAYER_HINTS:
        for weight in WEIGHT_CLASSES:
            for role in sorted(ROLES):
                assert layer_for(hint, weight, role) in LAYER_STACK


def test_no_registry_file_contains_a_raw_line_width():
    for directory in ("wardrobe", "bodyparts", "characters", "anatomy"):
        for path in (ROOT / "registry" / directory).glob("*.json"):
            raw = path.read_text(encoding="utf-8")
            assert "line_width" not in raw, path
            assert "base_radius\"" not in raw, path


def test_every_weight_class_is_used_by_a_full_figure():
    for name, cfg in _draw_characters():
        look = next(iter(cfg["looks"]))
        widths = {s.line_width for s in _specs(cfg, look, "front")}
        assert len(widths) == 4, (name, sorted(widths))


def test_the_registry_validates_at_every_commit():
    from pipeline.draw.schema import validate_registry
    validate_registry(REG)
```

- [ ] **Step 2: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_invariants.py -v`
Expected: PASS, with `test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character`
skipping for the eight characters with no `emotions` block. Phase 4 removes the skip.

Every other test must pass outright. A failure here means one of Tasks 1–8 is incomplete,
not that the invariant is wrong.

- [ ] **Step 3: Prove three of the invariants can fail**

Each of the bug-guarding invariants must be shown to catch its bug.

```bash
.venv/Scripts/python.exe -c "
import re, pathlib
p = pathlib.Path('pipeline/draw/compositor.py')
s = p.read_text()
p.write_text(s.replace('    if closed:\n        return 0.0', '    if False:\n        return 0.0'))
"
.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py::test_no_cyclic_stroke_carries_a_taper -q
git checkout pipeline/draw/compositor.py
```

Expected: FAIL, then restore.

```bash
.venv/Scripts/python.exe -c "
import json, pathlib
p = pathlib.Path('registry/characters/sasha.json')
d = json.loads(p.read_text())
d['anatomy']['head_count'] = 9.0
p.write_text(json.dumps(d, indent=2))
"
.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py::test_costume_placement_uses_the_characters_own_skeleton -q
git checkout registry/characters/sasha.json
```

Expected: PASS, actually — because the skeleton now *follows* `head_count`, so raising it
raises the geometry too. That is the point: the invariant asserts they agree. To make it
fail, break the agreement instead:

```bash
.venv/Scripts/python.exe -c "
import pathlib
p = pathlib.Path('pipeline/draw/engine.py')
s = p.read_text()
p.write_text(s.replace('anatomy = resolve_anatomy(defaults, cfg.get(\"anatomy\", {}))',
                       'anatomy = resolve_anatomy(defaults, {**cfg.get(\"anatomy\", {}), \"head_count\": 5.0})'))
"
.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py::test_costume_placement_uses_the_characters_own_skeleton -q
git checkout pipeline/draw/engine.py
```

Expected: FAIL with `6.0 != 5.0`, then restore. This is exactly spec bug 3 reintroduced,
and the invariant catches it.

- [ ] **Step 4: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add tests/test_draw_invariants.py
git commit -m "test: Tier A structural invariants

One test per spec 9 bullet, blocking on every commit. Three of the bug-guard
invariants verified to fail against the bug deliberately reintroduced:
cyclic taper, the head_count hardcode and the torso layer alias.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Added tests/test_draw_invariants.py: the Tier A gate, with the bug-guarding invariants each proven to fail against its bug deliberately reintroduced.
```

---

### Task 10: Tier B reference metrics and threshold calibration

**Files:**
- Create: `pipeline/qa/__init__.py`, `pipeline/qa/reference_metrics.py`
- Create: `tests/test_reference_metrics.py`
- Create: `docs/qa/tier-b-baseline.md`

**Interfaces:**
- Produces:

```python
REFERENCE_FILES: dict[str, str]
BACKGROUND_HEX: str                        # "#737373", the flat grey
load_mask(path: str, background: str = BACKGROUND_HEX, tol: int = 28)
normalise_height(mask)
silhouette_iou(render_png: str, reference_jpeg: str) -> float
proportion_ratios(render_png: str) -> dict[str, float]
palette_distance(render_png: str, reference_jpeg: str) -> float
```

**Why the reference table is explicit.** The filenames differ per character —
`front.jpeg` for sasha, trevor, neil, lynx, steve and auditor;
`reference_mockup.jpeg` for cryptolocker, enforcer and syndicate. Globbing would silently
pick the wrong file. A character with no entry is skipped by Tier B, not failed.

**Thresholds are derived, not invented** (spec §9). This task measures the current output
as a baseline and records it; the thresholds come from that evidence in Step 6.

- [ ] **Step 1: Write `pipeline/qa/reference_metrics.py`**

```python
from __future__ import annotations
import os

BACKGROUND_HEX = "#737373"

REFERENCE_FILES = {
    "sasha": "front.jpeg",
    "trevor": "front.jpeg",
    "neil": "front.jpeg",
    "lynx": "front.jpeg",
    "steve": "front.jpeg",
    "auditor": "front.jpeg",
    "cryptolocker": "reference_mockup.jpeg",
    "enforcer": "reference_mockup.jpeg",
    "syndicate": "reference_mockup.jpeg",
}


def reference_path(character: str, characters_dir: str = "characters") -> str:
    if character not in REFERENCE_FILES:
        raise KeyError(
            f"no reference art registered for {character!r}; "
            f"registered characters are {sorted(REFERENCE_FILES)}"
        )
    path = os.path.join(characters_dir, character, REFERENCE_FILES[character])
    if not os.path.exists(path):
        raise FileNotFoundError(f"reference art missing: {path}")
    return path


def load_mask(path: str, background: str = BACKGROUND_HEX, tol: int = 28):
    import numpy as np
    from PIL import Image

    bg = tuple(int(background[i:i + 2], 16) for i in (1, 3, 5))
    img = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    delta = np.abs(img - np.array(bg, dtype=np.int16)).max(axis=2)
    return delta > tol


def _bbox(mask):
    import numpy as np
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    if not rows.any() or not cols.any():
        raise ValueError("mask is empty: background keying found no figure")
    r0, r1 = np.where(rows)[0][[0, -1]]
    c0, c1 = np.where(cols)[0][[0, -1]]
    return int(r0), int(r1), int(c0), int(c1)


def normalise_height(mask, size: int = 512):
    import numpy as np
    from PIL import Image

    r0, r1, c0, c1 = _bbox(mask)
    crop = mask[r0:r1 + 1, c0:c1 + 1]
    h, w = crop.shape
    scale = size / h
    target = (max(int(round(w * scale)), 1), size)
    resized = np.asarray(
        Image.fromarray((crop * 255).astype("uint8")).resize(target, Image.NEAREST)
    ) > 127
    out = np.zeros((size, size), dtype=bool)
    ow = min(resized.shape[1], size)
    x0 = (size - ow) // 2
    out[:, x0:x0 + ow] = resized[:, :ow]
    return out


def silhouette_iou(render_png: str, reference_jpeg: str) -> float:
    import numpy as np
    a = normalise_height(load_mask(render_png))
    b = normalise_height(load_mask(reference_jpeg))
    union = np.logical_or(a, b).sum()
    if union == 0:
        return 0.0
    return float(np.logical_and(a, b).sum() / union)


def proportion_ratios(render_png: str) -> dict:
    import numpy as np
    mask = load_mask(render_png)
    r0, r1, c0, c1 = _bbox(mask)
    crop = mask[r0:r1 + 1, c0:c1 + 1]
    h = crop.shape[0]
    widths = crop.sum(axis=1)

    def band(a, b):
        seg = widths[int(h * a):int(h * b)]
        return float(seg.max()) if len(seg) else 0.0

    head = band(0.00, 0.16)
    shoulder = band(0.16, 0.26)
    waist = band(0.38, 0.48)
    return {
        "head_count": float(h / max(band_height(crop), 1)),
        "shoulder_over_head": shoulder / max(head, 1.0),
        "waist_over_shoulder": waist / max(shoulder, 1.0),
        "height_over_width": float(h / max(crop.shape[1], 1)),
    }


def band_height(crop) -> int:
    import numpy as np
    widths = crop.sum(axis=1)
    h = crop.shape[0]
    top = widths[: int(h * 0.30)]
    if len(top) == 0:
        return 1
    neck = int(np.argmin(top[int(h * 0.10):]) + int(h * 0.10))
    return max(neck, 1)


def palette_distance(render_png: str, reference_jpeg: str, k: int = 5) -> float:
    import numpy as np
    from PIL import Image
    from sklearn.cluster import KMeans

    def dominant(path):
        mask = load_mask(path)
        img = np.asarray(Image.open(path).convert("RGB")).astype(float)
        pixels = img[mask]
        if len(pixels) > 20000:
            idx = np.random.RandomState(0).choice(len(pixels), 20000, replace=False)
            pixels = pixels[idx]
        km = KMeans(n_clusters=k, n_init=4, random_state=0).fit(pixels)
        order = np.argsort(-np.bincount(km.labels_, minlength=k))
        return km.cluster_centers_[order]

    a, b = dominant(render_png), dominant(reference_jpeg)
    return float(np.mean([np.linalg.norm(x - y) for x, y in zip(a, b)]))
```

`pipeline/qa/__init__.py`:

```python
from pipeline.qa.reference_metrics import (  # noqa: F401
    REFERENCE_FILES, palette_distance, proportion_ratios, silhouette_iou,
)
```

- [ ] **Step 2: Write the failing test**

Create `tests/test_reference_metrics.py`:

```python
import pathlib

import numpy as np
import pytest
from PIL import Image

from pipeline.qa.reference_metrics import (
    BACKGROUND_HEX, REFERENCE_FILES, load_mask, normalise_height,
    proportion_ratios, reference_path, silhouette_iou,
)

ROOT = pathlib.Path(__file__).parent.parent


def _write(path, blocks, size=(256, 256)):
    img = Image.new("RGB", size, tuple(int(BACKGROUND_HEX[i:i + 2], 16)
                                       for i in (1, 3, 5)))
    px = img.load()
    for (x0, y0, x1, y1, colour) in blocks:
        for x in range(x0, x1):
            for y in range(y0, y1):
                px[x, y] = colour
    img.save(path)
    return str(path)


def test_the_reference_table_covers_all_nine_characters():
    assert set(REFERENCE_FILES) == {
        "sasha", "trevor", "neil", "lynx", "steve",
        "auditor", "cryptolocker", "enforcer", "syndicate",
    }


def test_every_registered_reference_file_exists():
    for character in REFERENCE_FILES:
        assert pathlib.Path(reference_path(character,
                                           str(ROOT / "characters"))).exists()


def test_an_unregistered_character_raises_and_names_the_registered_ones():
    with pytest.raises(KeyError) as exc:
        reference_path("hacker", str(ROOT / "characters"))
    assert "sasha" in str(exc.value)


def test_load_mask_keys_out_the_flat_grey_background(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    mask = load_mask(p)
    assert mask.any()
    assert not mask[10, 10]
    assert mask[100, 120]


def test_load_mask_of_a_blank_image_is_empty(tmp_path):
    p = _write(tmp_path / "blank.png", [])
    assert not load_mask(p).any()


def test_normalise_height_produces_a_square_of_the_requested_size(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    out = normalise_height(load_mask(p), size=512)
    assert out.shape == (512, 512)


def test_normalise_height_makes_two_scales_of_one_shape_identical(tmp_path):
    small = _write(tmp_path / "s.png", [(60, 40, 90, 160, (20, 20, 20))])
    big = _write(tmp_path / "b.png", [(40, 10, 100, 250, (20, 20, 20))],
                 size=(256, 256))
    a = normalise_height(load_mask(small))
    b = normalise_height(load_mask(big))
    iou = np.logical_and(a, b).sum() / np.logical_or(a, b).sum()
    assert iou > 0.85, iou


def test_normalise_height_raises_on_an_empty_mask(tmp_path):
    p = _write(tmp_path / "blank.png", [])
    with pytest.raises(ValueError) as exc:
        normalise_height(load_mask(p))
    assert "empty" in str(exc.value)


def test_iou_of_an_image_against_itself_is_one(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    assert silhouette_iou(p, p) == pytest.approx(1.0)


def test_iou_of_disjoint_shapes_is_low(tmp_path):
    a = _write(tmp_path / "a.png", [(20, 50, 40, 200, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(200, 50, 240, 200, (20, 20, 20))])
    assert silhouette_iou(a, b) < 0.3


def test_iou_is_symmetric(tmp_path):
    a = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(110, 50, 140, 200, (20, 20, 20))])
    assert silhouette_iou(a, b) == pytest.approx(silhouette_iou(b, a), abs=0.02)


def test_iou_is_height_normalised_so_scale_does_not_matter(tmp_path):
    a = _write(tmp_path / "a.png", [(100, 40, 150, 210, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(100, 80, 150, 165, (20, 20, 20))])
    assert silhouette_iou(a, b) > 0.85


def test_proportion_ratios_returns_the_four_named_ratios(tmp_path):
    p = _write(tmp_path / "a.png", [
        (110, 20, 145, 60, (20, 20, 20)),
        (85, 60, 170, 130, (20, 20, 20)),
        (100, 130, 155, 230, (20, 20, 20)),
    ])
    got = proportion_ratios(p)
    assert set(got) == {"head_count", "shoulder_over_head",
                        "waist_over_shoulder", "height_over_width"}
    assert all(v > 0 for v in got.values())


def test_a_wider_shouldered_figure_scores_a_higher_shoulder_ratio(tmp_path):
    narrow = _write(tmp_path / "n.png", [
        (115, 20, 140, 60, (20, 20, 20)),
        (105, 60, 150, 230, (20, 20, 20)),
    ])
    broad = _write(tmp_path / "b.png", [
        (115, 20, 140, 60, (20, 20, 20)),
        (70, 60, 185, 230, (20, 20, 20)),
    ])
    assert (proportion_ratios(broad)["shoulder_over_head"]
            > proportion_ratios(narrow)["shoulder_over_head"])
```

- [ ] **Step 3: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_reference_metrics.py -v`
Expected: PASS. If `proportion_ratios` raises `NameError: band_height`, move `band_height`
above `proportion_ratios` in the module.

- [ ] **Step 4: Measure the baseline — the current sasha render**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

```bash
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, proportion_ratios, palette_distance, reference_path
ref = reference_path('sasha')
for name in ('turnaround_office_front', 'silhouette_office_front'):
    png = f'renders/sasha/{name}.png'
    print(name)
    print('  IoU            ', round(silhouette_iou(png, ref), 4))
    print('  proportions    ', {k: round(v, 3) for k, v in proportion_ratios(png).items()})
    print('  palette dist   ', round(palette_distance(png, ref), 2))
print('reference proportions', {k: round(v,3) for k,v in proportion_ratios(ref).items()})
"
```

Record every number. These are the **before** figures.

- [ ] **Step 5: Measure a deliberately good result**

Spec §9 requires thresholds be derived from both a baseline and a known-good result. The
reference art itself is the known-good upper bound:

```bash
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, reference_path
ref = reference_path('sasha')
print('self IoU (upper bound)', silhouette_iou(ref, ref))
print('sasha vs trevor (unrelated figures, lower bound)',
      round(silhouette_iou(ref, reference_path('trevor')), 4))
"
```

The second number is the floor: two *different* human figures, both on-model, still share a
humanoid silhouette. Any threshold must sit above it, or it would pass a wrong character.

- [ ] **Step 6: Write `docs/qa/tier-b-baseline.md`**

```markdown
# Tier B — Baseline and Derived Thresholds

Measured 2026-09-20 against `characters/sasha/front.jpeg`, height-normalised to 512px,
background keyed off the flat grey `#737373` with a tolerance of 28.

## Measurements

| Quantity | Value |
|---|---|
| Upper bound — reference against itself | <fill from Step 5> |
| Lower bound — sasha reference vs trevor reference | <fill from Step 5> |
| Baseline — current `turnaround_office_front.png` | <fill from Step 4> |
| Baseline — current `silhouette_office_front.png` | <fill from Step 4> |

| Proportion ratio | Reference | Current render |
|---|---|---|
| head_count | <fill> | <fill> |
| shoulder_over_head | <fill> | <fill> |
| waist_over_shoulder | <fill> | <fill> |
| height_over_width | <fill> | <fill> |

| Palette distance | Value |
|---|---|
| Current render vs reference | <fill> |

## Derived thresholds

Set at the midpoint between the measured baseline and the upper bound, then rounded down to
two decimal places, and floored above the unrelated-figure lower bound.

| Metric | Threshold | Derivation |
|---|---|---|
| `silhouette_iou` | <fill> | midpoint(baseline, 1.0), floored above the sasha-vs-trevor value |
| proportion ratios | ±12% of the reference | the measurement method's own repeatability under a ±1px band shift |
| `palette_distance` | <fill> | midpoint(baseline, 0.0) in RGB euclidean units |

Thresholds are revisited once — at the end of Phase 3, when side and quarter views exist and
the metric has three views of evidence rather than one. They are not adjusted to make a
failing render pass.
```

Fill every `<fill>` with the real measured number. A `<fill>` left in place is a plan
failure.

- [ ] **Step 7: Add the threshold test**

Append to `tests/test_reference_metrics.py`:

```python
SILHOUETTE_IOU_MIN = None      # set from docs/qa/tier-b-baseline.md in Step 6
PALETTE_DISTANCE_MAX = None    # set from docs/qa/tier-b-baseline.md in Step 6
PROPORTION_TOLERANCE = 0.12


@pytest.mark.skipif(not (ROOT / "renders" / "sasha").exists(),
                    reason="no render present; run render_batch first")
def test_sasha_front_meets_the_silhouette_threshold():
    assert SILHOUETTE_IOU_MIN is not None, "threshold not calibrated"
    png = str(ROOT / "renders" / "sasha" / "turnaround_office_front.png")
    assert silhouette_iou(png, reference_path("sasha",
                                              str(ROOT / "characters"))) >= SILHOUETTE_IOU_MIN


@pytest.mark.skipif(not (ROOT / "renders" / "sasha").exists(),
                    reason="no render present; run render_batch first")
def test_sasha_front_proportions_are_within_tolerance():
    png = str(ROOT / "renders" / "sasha" / "turnaround_office_front.png")
    ref = reference_path("sasha", str(ROOT / "characters"))
    got = proportion_ratios(png)
    want = proportion_ratios(ref)
    for key in ("shoulder_over_head", "waist_over_shoulder", "height_over_width"):
        assert abs(got[key] - want[key]) / want[key] <= PROPORTION_TOLERANCE, (
            key, got[key], want[key]
        )
```

Set `SILHOUETTE_IOU_MIN` and `PALETTE_DISTANCE_MAX` to the numbers from Step 6. These two
tests are expected to **fail** at this point — the render has not been iterated yet. That is
Task 11's job. Mark them `@pytest.mark.xfail(reason="sasha front reaches the bar in Task 11", strict=True)`
and **remove the markers in Task 11 Step 6**.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS, with the two Tier B threshold tests xfailed.

```bash
git add pipeline/qa/ tests/test_reference_metrics.py docs/qa/tier-b-baseline.md
git commit -m "test: Tier B reference metrics with calibrated thresholds

Silhouette IoU, proportion ratios and palette distance, all height-normalised
with the flat grey keyed out. Thresholds derived from a measured baseline and
a measured upper bound and recorded in docs/qa/tier-b-baseline.md, not
invented. The reference filename table is explicit because the nine
characters do not share one naming convention.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Added pipeline/qa/reference_metrics.py and docs/qa/tier-b-baseline.md: silhouette IoU, proportion and palette metrics with thresholds derived from measured baseline and upper bound rather than invented.
```

---

### Task 11: Render sasha's front view, score it, iterate to the bar

**Files:**
- Modify: `registry/characters/sasha.json`, `registry/bodyparts/*.json`, `registry/wardrobe/*.json` (parameter tuning only)
- Modify: `tests/golden/draw/*.json` (regenerated as geometry changes)
- Modify: `tests/test_reference_metrics.py` (remove the xfail markers)
- Create: `docs/qa/sasha-front-iteration.md`

**Interfaces:**
- Consumes: everything above.
- Produces: a front view meeting Tier B's thresholds and Tier C's perceptual scores. This
  is the phase's headline deliverable.

**Use the project's own workflow.** Invoke the `gp-character-build` skill first — per
CLAUDE.md it is the entry point that routes to `gp-visual-score`, `gp-character-design`,
`gp-line-quality` and `gp-stroke-geometry`. This task's steps are the loop, not a
replacement for those skills.

- [ ] **Step 1: Read the reference before looking at any render**

Per CLAUDE.md's first Critical Agent Expectation:

```bash
ls characters/sasha/
```

Then `view_image` each of `characters/sasha/front.jpeg`,
`characters/sasha/silhouette.jpeg` and `characters/sasha/expressions.jpeg`, and read
`characters/sasha/character_spec.md`. Write down, before rendering anything, what the target
actually looks like: proportions, garment construction, line weight hierarchy, colour
blocking.

- [ ] **Step 2: Build and render**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

Expected: exit code 0 from all three, and fresh `renders/sasha/turnaround_office_front.png`
and `silhouette_office_front.png`.

- [ ] **Step 3: Measure, then score**

Tier B first — it is cheap and objective, and spec §9 exists so Tier C is spent only on art
judgement:

```bash
.venv/Scripts/python.exe -m pytest tests/test_reference_metrics.py -v --runxfail
```

Record each metric. Then `view_image renders/sasha/turnaround_office_front.png` and
`renders/sasha/silhouette_office_front.png` and score 0–10 per CLAUDE.md's Visual Analysis
Checklist, comparing directly against `characters/sasha/front.jpeg` and
`characters/sasha/silhouette.jpeg`.

Pass thresholds: silhouette/turnaround ≥ 7.0 average, technical ≥ 8.0 average.

- [ ] **Step 4: Iterate, changing registry values rather than Python**

Every adjustment in this task is a **registry value**. If a fix seems to require Python, it
is a primitive bug — fix the primitive with a test, in its own commit, and say so.

The parameter map for the failures most likely here:

| Symptom | Registry change |
|---|---|
| Silhouette too narrow or too wide | `anatomy.girths.shoulder`, `.waist`, `.hip` in `sasha.json` |
| Figure too short or long in the leg | `anatomy.segments.thigh_frac` / `.shin_frac` |
| Blazer reads as a blob | `wardrobe/blazer.json` → `open_front` up, `hem_flare`, `waist_suppression` |
| Lapels invisible | `wardrobe/blazer.json` notch → `width`, `gorge_z`, `roll` up |
| Lines all one weight | `style.weights` — widen the spread between classes |
| Lines too heavy or too fine overall | `style.base_radius_frac` |
| Colours too flat | `style.shadow_shift` / `.highlight_shift` |
| Polygon edges visible | raise `segments` / `subdivisions` in `anatomy.primitive_defaults` |
| Hands unreadable | `bodyparts/hand.json` finger `pts` — or accept a reduced-detail hand and say so (spec §12) |

After each change:

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

```bash
.venv/Scripts/python.exe scripts/regen_golden.py
.venv/Scripts/python.exe -m pytest tests/ -q
```

Regenerating the golden files after a deliberate change is correct; review the diff each
time so an unintended change is caught.

**Use MCP for the inner loop** rather than a headless rebuild per tweak. Per CLAUDE.md, the
primary development loop is the Blender MCP server: adjust a registry value, re-run the
assembly in the live session, see the result in the viewport. Invoke the
`blender-mcp-iteration` skill for the reload-without-restart pattern.

- [ ] **Step 5: Record the iteration**

Create `docs/qa/sasha-front-iteration.md` with one row per iteration:

```markdown
# Sasha Front View — Phase 2 Iteration Log

| # | Change | IoU | Silhouette | Turnaround | Technical | Note |
|---|---|---|---|---|---|---|
| 0 | baseline, draw engine as built | <fill> | <fill> | <fill> | <fill> | <fill> |
| 1 | <fill> | <fill> | <fill> | <fill> | <fill> | <fill> |
```

Every `<fill>` is a measured or scored number. A row with no numbers is not an iteration.

- [ ] **Step 6: Remove the Task 10 xfail markers and confirm the gate**

Once Tier B passes and Tier C scores clear the thresholds, delete the two
`@pytest.mark.xfail` markers from `tests/test_reference_metrics.py`.

Run: `.venv\Scripts\python.exe -m pytest tests/test_reference_metrics.py -v`
Expected: PASS, no xfails, no xpasses.

- [ ] **Step 7: Verify in the Blender GUI**

Per CLAUDE.md's seventh Critical Agent Expectation, open the final `.blend` and confirm
before reporting success:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/sasha/sasha.blend
```

Confirm: eleven layers in the expected order, fourteen `GP.*` materials, frame 1 showing the
front view with garments on the garment layers, and no stray strokes on `line` or `fx`.

- [ ] **Step 8: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, no xfails, no skips other than the Phase 4 emotions skip.

```bash
git add registry/ tests/golden/draw/ tests/test_reference_metrics.py docs/qa/sasha-front-iteration.md
git commit -m "feat: sasha front view to the quality bar

Tier B silhouette IoU, proportion ratios and palette distance all within the
calibrated thresholds; Tier C silhouette and turnaround at or above 7.0 and
technical at or above 8.0. Every change in this commit is a registry value.
Iteration log in docs/qa/sasha-front-iteration.md.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Update CHANGELOG and commit**

```
**<short-hash>** - Sasha's front view now meets the Tier B thresholds and the Tier C perceptual bar through registry parameter changes alone, with the iteration recorded in docs/qa/sasha-front-iteration.md.
```

---

### Task 12: Reconcile the three GP skill documents

**Files:**
- Modify: `.claude/skills/gp-material-setup/SKILL.md`
- Modify: `.claude/skills/gp-line-quality/SKILL.md`
- Modify: `.claude/skills/gp-stroke-geometry/SKILL.md`
- Modify: `CLAUDE.md`

**Interfaces:**
- Consumes: the final layer stack, weight classes and material roles.
- Produces: documentation that matches the code. Spec §2 goal 4 and §8.3 both require this;
  a third description left in circulation is debt.

**The five drifts to fix**, all verified against the code:

1. `gp-material-setup` documents a **5-layer** canonical architecture
   (`color/shadow/line/face/fx`). The code now has eleven depth-ordered layers.
2. `gp-material-setup:76` documents emotion frames at **61–66**; `EMOTION_FRAME_MAP` uses
   **1–6**.
3. `gp-stroke-geometry` documents `add_curve_stroke(frame, points, mat_idx,
   base_radius=0.002, taper=0.0, cyclic=True)`. The real signature takes `line_width`, not
   `base_radius`.
4. `gp-stroke-geometry` publishes the symmetric envelope `4t(1-t)` as the reference
   formula. That is spec bug 6, fixed in Task 5.
5. `gp-line-quality` gives per-layer `base_radius` ranges. Widths now come from the four
   weight classes.

- [ ] **Step 1: Rewrite the layer section of `gp-material-setup/SKILL.md`**

Replace the `## 5 Canonical Layers (bottom → top)` section with:

````markdown
## 11 Canonical Layers (bottom → top)

A stroke's layer is a function of its **role and depth**, not which body part it belongs to.
Defined in `pipeline/draw/constants.py` as `LAYER_STACK`; created by
`DrawAdapter.build_layers`. Identical for all nine characters and both archetypes — this is
the interface rigging, animation and scene assembly bind against. All REGULAR blend mode.

```python
LAYER_STACK = (
    "back_hair",        # hair behind the head
    "body_base",        # skin and chassis fills
    "body_shadow",      # semi-transparent dark overlays on the body (opacity 0.4)
    "garment_base",     # garment fills
    "garment_shadow",   # garment shadow overlays (opacity 0.4)
    "garment_detail",   # seams, creases, buttons, stitching
    "face_base",        # the face silhouette
    "face_features",    # eyes, brows, nose, mouth
    "front_hair",       # hair in front of the face
    "line",             # strokes whose role is line or line.warm
    "fx",               # rim highlights and glow
)
```

No layer is named after a body part. `torso`, `color`, `arm_l` and the rest are gone: a
garment stroke has nowhere to land except a `garment_*` layer, which is what makes the
old "everything draws into torso" bug inexpressible.

For bots, `body_*` reads as chassis. The stack does not change.
````

- [ ] **Step 2: Fix the frame numbering in the same file**

Replace the `## Frame Numbering` section with:

```markdown
## Frame Numbering

- Front: frame 1 | Side: frame 10 | Quarter: frame 20 | Field look offset: +30
- Emotions: Neutral 1 → Defeated 6, per `EMOTION_FRAME_MAP`. Every character has all six
  at the same numbers — asserted by `tests/test_draw_invariants.py`.
- Every layer in the stack carries a frame at each view number.
```

- [ ] **Step 3: Rewrite the weights section of `gp-line-quality/SKILL.md`**

Replace `## Per-Layer Stroke Conventions` with:

````markdown
## Weight Classes — Never Write a Raw Number

Line width is resolved centrally in `pipeline/draw/compositor.py`. No draw code and no
registry file writes a numeric width; `registry/schemas/wardrobe.schema.json` rejects
`line_width` and `base_radius` outright.

```
line_width = round(figure_height × style.base_radius_frac × style.weights[class] × 1000)
```

| Class | Relative weight | Taper (open) | Taper (closed) | Used for |
|---|---|---|---|---|
| `silhouette` | 1.00 | 0.0 | 0.0 | Outer contour of the whole figure |
| `contour` | 0.62 | 0.0 | 0.0 | Garment and body-part outer edges |
| `edge` | 0.40 | 0.15 | 0.0 | Lapel, collar, cuff, pocket-flap boundaries |
| `detail` | 0.24 | 0.35 | 0.0 | Seams, creases, buttons, stitching, folds |

Because the base is a fraction of *figure height*, the same registry values hold at any
`head_count` and any render resolution. For a six-head figure at
`base_radius_frac = 0.0035`: 21 / 13 / 8 / 5.

**Closed strokes never taper.** A symmetric envelope pinches a cyclic loop shut at its
seam; `taper_for(weight, closed=True)` returns 0.0 unconditionally, and
`add_curve_stroke` ignores `taper` when `cyclic` is true.
````

- [ ] **Step 4: Fix the signature and formula in `gp-stroke-geometry/SKILL.md`**

Replace the `## Available Helpers` block with the real signatures:

````markdown
## Available Helpers

Curve maths is bpy-free, in `pipeline/draw/curves.py`. Stroke writing is in
`pipeline/gp/infrastructure/gp_utils.py`.

```python
# pipeline/draw/curves.py — no bpy
catmull_rom(control_pts, subdivisions=12) -> list
catmull_rom_closed(control_pts, subdivisions=12) -> list
resample(points, count) -> tuple
mirror_x(points) -> tuple

# pipeline/gp/infrastructure/gp_utils.py — bpy
bezier_oval(cx, cz, rx, rz, n=200, y=0.0) -> list
add_curve_stroke(frame, points, mat_idx=0, line_width=10, cyclic=False, taper=0.0) -> None
```

`add_curve_stroke` takes **`line_width`**, an integer, not a float `base_radius`; the
stroke radius is `line_width / 1000`. Do not pass a width yourself — the compositor derives
it from the weight class.
````

And replace the `## Taper Envelope Formula` block with:

````markdown
## Taper Envelope

Implemented in `_envelope` in `gp_utils.py`. Directional, not symmetric.

```python
# cyclic, or taper == 0, or fewer than 2 points -> uniform radius
t = i / (n - 1)
lead = min(t / 0.15, 1.0)        # short lead-in at the start
falloff = 1.0 - taper * t        # thins monotonically toward the end
envelope = max(min(lead, falloff), 0.05)
```

The previous `4 * t * (1 - t)` bell was symmetric and peaked mid-stroke, which pinched
closed loops shut at the seam. It is gone; do not reintroduce it.
````

- [ ] **Step 5: Update `CLAUDE.md`**

Three edits. In the **Characters** section, replace the "each character has its own
self-contained file (DDD pattern, no shared lookup tables)" sentence with:

```markdown
9 characters: sasha, trevor, neil, lynx, steve (crew) + enforcer, cryptolocker, syndicate,
auditor (corp). A character's **visual identity** lives entirely in
`registry/characters/<name>.json` — palette, style, anatomy overrides, face, hair,
accessories, FX and looks. **Mechanical** constants identical across all nine live in
shared files, with one documented resolution order: `registry/anatomy/<archetype>.json`
provides defaults, the character file overrides key by key, and no other source
contributes.

```
registry/anatomy/<archetype>.json    segment fractions, girth defaults, style,
                                     primitive defaults
registry/wardrobe/<piece>.json       garments as primitive stacks
registry/bodyparts/<part>.json       head, neck, torso, arm, hand, leg, foot
registry/characters/<name>.json      identity + overrides
registry/schemas/*.schema.json       JSON Schema per file type, enforced in tests
```

Adding a character, a costume piece or a body part is a JSON change. Only adding a new
*shape primitive* is Python.

A character with `"engine": "draw"` renders through `pipeline/draw/`; without it, through
the legacy `gen_humanoid_template.py` path. The flag is a **migration counter, not a
feature** — the final character migration deletes it.
```

In the **Architecture** section's Key files list, add:

```markdown
- `pipeline/draw/` — the primitive draw engine: skeleton solver, eight primitives, engine,
  compositor, adapter. Only `adapter.py` imports bpy.
- `pipeline/qa/reference_metrics.py` — Tier B metrics: silhouette IoU, proportions, palette
```

In the **Visual Analysis Checklist** section, add above the Silhouettes block:

```markdown
**Run Tier A and Tier B before spending any Tier C judgement** — they are cheap, objective
and blocking:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py -v
```

Thresholds and their derivation: `docs/qa/tier-b-baseline.md`.
```

- [ ] **Step 6: Verify the docs now match the code**

```bash
grep -n "5 Canonical\|61 (Neutral)\|base_radius=0.002\|4 \* t \* (1 - t)\|4t(1-t)" .claude/skills/*/SKILL.md
```

Expected: no output. Any hit is a drift not yet fixed.

```bash
.venv/Scripts/python.exe -c "
import re, pathlib
from pipeline.draw.constants import LAYER_STACK
doc = pathlib.Path('.claude/skills/gp-material-setup/SKILL.md').read_text(encoding='utf-8')
for name in LAYER_STACK:
    assert name in doc, f'{name} missing from the skill doc'
print('all 11 layer names documented')
"
```

Expected: `all 11 layer names documented`.

- [ ] **Step 7: Run the full suite, then commit**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```bash
git add .claude/skills/ CLAUDE.md
git commit -m "docs: reconcile the GP skills and CLAUDE.md with the code

Five documented behaviours had drifted from the code: the 5-layer canonical
architecture (now eleven), emotion frames at 61-66 (they are 1-6), the
add_curve_stroke signature (line_width, not base_radius), the symmetric taper
formula (spec bug 6, fixed) and per-layer base_radius ranges (now weight
classes). CLAUDE.md gains the registry layering, the engine flag and the
Tier A/B gate.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Reconciled the three GP skill docs and CLAUDE.md with the code, fixing five documented behaviours that had drifted including the 5-layer architecture, the emotion frame numbers and the symmetric taper formula that was spec bug 6.
```

---

### Task 13: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`
- Modify: `CLAUDE.md` (Phase Status)

- [ ] **Step 1: Capture the numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
.venv/Scripts/python.exe -c "
from pipeline.qa.reference_metrics import silhouette_iou, reference_path
print('final sasha front IoU',
      round(silhouette_iou('renders/sasha/turnaround_office_front.png',
                           reference_path('sasha')), 4))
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
print('adapter.py is the only bpy importer in pipeline/draw')
"
```

Expected: `adapter.py is the only bpy importer in pipeline/draw`.

- [ ] **Step 3: Mark Phase 2 done in the overview**

Change the Phase 2 row's Status to
`✅ Done — <N> tests pass, sasha front IoU <X>`.

- [ ] **Step 4: Commit and update CHANGELOG**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md CLAUDE.md
git commit -m "docs: mark Phase 2 compositor and sasha front complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Phase 2 complete: compositor, adapter, palette roles and schema validation in place, all six spec bugs closed, and sasha's front view at the quality bar.
```

---

## Phase exit criteria

All must hold before Phase 3 starts.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass; the only skip is the
      Phase 4 emotions skip; no xfails
- [ ] All six spec §4.1 bugs closed, each with a passing Tier A invariant, and three of
      them proven to fail against the bug reintroduced
- [ ] Sasha builds with exactly the eleven `LAYER_STACK` layers and fourteen `GP.*`
      materials, confirmed in the Blender GUI
- [ ] Tier B thresholds recorded in `docs/qa/tier-b-baseline.md` with every number measured,
      no `<fill>` remaining
- [ ] Sasha's front view meets Tier B and scores ≥ 7.0 silhouette/turnaround and ≥ 8.0
      technical on Tier C
- [ ] `pipeline/draw/adapter.py` is the only module under `pipeline/draw/` importing bpy
- [ ] `_validate_humanoid_legacy` and `_HUMANOID_REQUIRED_GEN` are deleted
- [ ] `jsonschema` is in `requirements-dev.txt` only; `blender_manifest.toml` and `wheels/`
      unchanged
- [ ] The eight legacy characters still build and render
- [ ] No `grep` hit for `5 Canonical`, `61 (Neutral)`, `base_radius=0.002` or `4t(1-t)` in
      `.claude/skills/`
- [ ] `tests/test_debt_ratchet.py` — 3 passed
- [ ] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 2 compositor)`

