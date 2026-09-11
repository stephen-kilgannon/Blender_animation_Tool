# Character Fill Pipeline Quality — Design Spec
**Date:** 2026-09-11
**Status:** Approved for implementation

---

## Problem

Procedurally generated character renders are visually unacceptable — fills are too dark, per-character colors don't reach the rendered output, figures are under-framed, and geometry artifacts are present. The gap between current output and reference JPEGs in `characters/*/` is large enough that characters are unrecognisable as the intended designs.

Root causes identified:

1. `hex_to_rgba` performs a raw `/255` conversion, treating sRGB hex values as Blender-linear. Blender GP materials store colors in linear light, so every color is displayed incorrectly (warm skin tones render as dark mud, light blue shirts render near-black).
2. `apply_fill_ids` writes to `stroke.fill_color` which has no effect in GP v3. The function runs but does nothing, leaving fills driven solely by material colors — which are wrong due to cause 1.
3. `apply_color_overrides` updates the stroke material (e.g., `GP.Suit`) but not its fill-variant sibling (`GP.Suit.Fill`), so character-specific blazer/trouser colors never reach the fill pass.
4. Camera framing is not computed from character anatomy — all characters render at ~40% frame height regardless of `head_count`.
5. Blender's GP object origin indicator renders as a teal square inside every frame.
6. Arm fill geometry overshoots the armpit landmark, producing "wing" artifacts above the shoulder cap.
7. `registry/characters.json` is a monolith — all 9 characters in one file, making per-character edits noisy and preventing DDD-style bounded context isolation.

---

## Goals

- All 9 characters render with correct colors sourced from `registry/characters/<name>.json`.
- Fills are visually correct: skin tones read as warm, shirts as light, suits as dark navy.
- Each character fills ~85% of render frame height.
- No geometry artifacts (wings, teal marker).
- Registry split: one JSON per character under `registry/characters/`.
- All 644 tests pass (includes fixing 8 pre-existing failures from the handover doc).
- Pipeline remains fully generic — no character-specific logic in Python, only registry-driven differences.

---

## Non-goals

- Shader/lighting changes (EEVEE, Cycles, toon shaders).
- New character data (no new characters, no new clothing types).
- Animation pipeline changes.
- Changes to `materials.json` schema or keys.
- Changes to scene/shot/render pipeline files.

---

## Design

### 1. Color space fix — `hex_to_rgba`

**File:** `pipeline/gp/infrastructure/gp_utils.py`

Add an sRGB→linear conversion following IEC 61966-2-1:

```python
def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> tuple:
    h = hex_str.lstrip("#")
    r = _srgb_to_linear(int(h[0:2], 16) / 255)
    g = _srgb_to_linear(int(h[2:4], 16) / 255)
    b = _srgb_to_linear(int(h[4:6], 16) / 255)
    return (r, g, b, alpha)
```

All callers of `hex_to_rgba` throughout the pipeline benefit automatically — no other changes needed for color correctness.

### 2. Remove `apply_fill_ids`

**File:** `pipeline/character/infrastructure/gen_humanoid_template.py`

Delete the `apply_fill_ids` function entirely and remove its call at the bottom of `build_humanoid_template`. In GP v3, `stroke.fill_color` has no effect on rendering; fills are driven by `mat.grease_pencil.fill_color`. The function was a no-op that masked the real issue.

### 3. Fix fill-variant propagation in `apply_color_overrides`

**File:** `pipeline/character/infrastructure/assemble_characters.py`

The existing `_FILL_VARIANTS` dict (`{"GP.Suit": "GP.Suit.Fill"}`) is already correct but unused in the override loop. Wire it in:

```python
def apply_color_overrides(gp_data, colors: dict, slot_map: dict) -> None:
    for color_key, hex_val in colors.items():
        mat_name = slot_map.get(color_key)
        if mat_name is None:
            continue
        rgba = hex_to_rgba(hex_val)
        _apply_to_material(gp_data, mat_name, rgba)
        fill_variant = _FILL_VARIANTS.get(mat_name)
        if fill_variant:
            _apply_to_material(gp_data, fill_variant, rgba)
```

`_apply_to_material` is an extracted helper that sets both `stroke_color` and `fill_color` on the named material if present — replacing the inline loop that currently exists.

### 4. Registry DDD split

**New structure:**

```
registry/
  characters/
    sasha.json
    trevor.json
    neil.json
    lynx.json
    steve.json
    enforcer.json
    cryptolocker.json
    syndicate.json
    auditor.json
  characters.json    ← kept temporarily as a backward-compat alias, then deleted
```

Each `registry/characters/<name>.json` contains the character object directly (no wrapper key — the filename is the key):

```json
{
  "archetype": "humanoid",
  "faction": "crew",
  "palette": "crew_cyan",
  ...
}
```

**File:** `pipeline/character/infrastructure/registry_loader.py`

Update the loader to accept either a directory or a legacy single file:

```python
def _load_characters(path: str) -> dict:
    p = pathlib.Path(path)
    if p.is_dir():
        return {
            f.stem: json.loads(f.read_text())
            for f in sorted(p.glob("*.json"))
        }
    # legacy single-file fallback (removed after migration verified)
    return json.loads(p.read_text())
```

CLI entry points that accept `registry/characters.json` as a positional arg are updated to accept `registry/characters/` (directory path). The fallback ensures nothing breaks during transition.

After migration is verified by a full rebuild + test suite pass, the monolith `registry/characters.json` and the legacy fallback branch are both deleted.

### 5. Arm wing geometry fix

**File:** `pipeline/character/infrastructure/gen_humanoid_template.py`

In `_fill_arm`, the first two control points include `az + 0.06` which pushes the arm fill 0.06 units above the armpit, overshooting into the shoulder cap and producing the wing artifact. Remove the offset:

```python
ctrl = [
    (ai, 0, az),        # was az + 0.06
    (ao, 0, az),        # was az + 0.06
    (eo, 0, ez),
    (wo, 0, wz + 0.05),
    (wi, 0, wz + 0.05),
    (ei, 0, ez),
]
```

The blazer body fill (`_fill_torso`) already covers the shoulder cap area, so removing the arm overshoot does not create a gap.

### 6. Camera framing

**File:** `pipeline/render_batch.py`

Compute `ortho_scale` from the character's `head_count` before each render so the full figure fills ~85% of frame height regardless of anatomy:

```python
HEAD_H = 1.0  # matches gen_humanoid_template constant
FRAME_FILL = 0.85

def compute_ortho_scale(head_count: float) -> float:
    character_height = head_count * HEAD_H
    return character_height / FRAME_FILL

# applied per character before bpy.ops.render.render()
camera.data.ortho_scale = compute_ortho_scale(char["anatomy"]["head_count"])
```

### 7. Teal origin-marker artifact

**File:** `pipeline/render_batch.py`

Disable object origin display in all 3D viewports before rendering:

```python
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.overlay.show_object_origins = False
```

Alternatively, if rendering headless (background mode), ensure the GP object origin is at `(0, 0, 0)` and the camera bottom edge is clipped above `z = 0` (floor), keeping the origin dot below the render boundary. Both approaches applied for belt-and-suspenders coverage.

### 8. Pre-existing test failures

The 8 failures documented in `docs/superpowers/specs/2026-09-11-tech-debt-cleanup-handover.md` are fixed as part of this work:

- **Material count** (test expects 14, actual 17) — update test to expect 17 and add assertions for the 3 new materials.
- **`GP.Suit.Fill` KeyError** — mock `mi` dict in tests updated to include `GP.Suit.Fill`.
- **Outline arm wrist reach** — arm geometry fix in §5 also corrects the z-coordinate; update threshold.
- **Head outline point count** — investigate layer/label mismatch; fix test search or rename layer to match.
- **Shirt V width** — shirt collar points moved; update test expectation to actual correct value.
- **`apply_fill_ids` removal** — any test asserting `apply_fill_ids` behaviour is deleted (function no longer exists).
- **Blazer panels** — run with `--tb=long` to diagnose, then fix.

Target: **644 passed / 0 failed**.

---

## Quality loop after fixes

1. Full rebuild: template → all 9 characters → all renders
2. Score every render 0–10 per CLAUDE.md checklist via MCP viewport inspection
3. For any character below threshold (silhouette/turnaround/emotion < 7.0, technical < 8.0): tune `head_count`, `build`, or color params in `registry/characters/<name>.json` and do single-character fast rebuild
4. Commit when all 9 pass all thresholds

---

## File change summary

| File | Action |
|---|---|
| `pipeline/gp/infrastructure/gp_utils.py` | Edit — add `_srgb_to_linear`, fix `hex_to_rgba` |
| `pipeline/character/infrastructure/gen_humanoid_template.py` | Edit — delete `apply_fill_ids` + call; fix `_fill_arm` offsets |
| `pipeline/character/infrastructure/assemble_characters.py` | Edit — wire `_FILL_VARIANTS` into override loop; extract `_apply_to_material` |
| `pipeline/character/infrastructure/registry_loader.py` | Edit — support directory glob |
| `pipeline/render_batch.py` | Edit — compute `ortho_scale` per character; disable origin overlay |
| `registry/characters.json` | Delete (after per-file migration verified) |
| `registry/characters/sasha.json` … `auditor.json` | Create (9 new files) |
| `tests/test_gen_humanoid_template.py` | Edit — fix 7 failing tests |
| `tests/test_piece_primitives.py` | Edit — fix 1 failing test |

---

## Risks

- **Gamma flip:** If Blender's GP material color picker already applies the sRGB→linear conversion internally (auto-linearises on input), adding our own conversion would double-correct and make colors too bright. Verify with a quick MCP colour-value inspection at the start of implementation before committing the `hex_to_rgba` change broadly.
- **Arm gap at shoulder:** Removing `az + 0.06` might expose a seam between the arm fill and the blazer body fill at certain `head_count` values. Visual inspection during the quality loop will catch this; the fix is to adjust the torso fill's armpit landmark rather than restoring the arm offset.
