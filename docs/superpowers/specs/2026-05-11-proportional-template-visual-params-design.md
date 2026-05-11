# Design: Proportional Template + Per-Character Visual Params

**Date:** 2026-05-11  
**Scope:** Sasha pilot; foundation serves all 9 characters via registry config  
**Status:** Approved

## Problem

Three issues with the current `gen_humanoid_template.py`:

1. **Geometry bug** — `compute_landmarks()` uses hardcoded absolute segment lengths (neck 0.45, thigh 1.30, shin 1.40, etc.) calibrated for 6.8 heads. At 5.0 heads (Trevor) the ankle sits at −1.40 (underground).
2. **Skin tone** — `GP.Skin` fill is a single hardcoded light peach. Sasha's spec requires medium/olive complexion.
3. **Face features** — Eye, brow, nose, mouth coordinates are hardcoded absolute values. No way to tune scale per character.

`pipeline/gen_sasha_body.py` exists as a character-specific workaround. It violates the architecture rule ("adding a new character = adding a JSON entry only") and must be deleted.

## Solution: Approach C

Fix the proportional math foundation, add two new registry params (`skin_tone`, `face_scale`), wire Sasha's values, delete the one-off script.

## Design

### 1. Delete `pipeline/gen_sasha_body.py`

No replacement. The shared template is the only path.

### 2. Proportional segment math in `compute_landmarks()`

Replace hardcoded absolute offsets with named fraction constants at module scope. All fractions are of `body_h = head_count - HEAD_H` (the sub-head portion of the figure).

```python
NECK_FRAC           = 0.078
TORSO_TO_WAIST_FRAC = 0.250
WAIST_TO_HIP_FRAC   = 0.086
HIP_TO_CROTCH_FRAC  = 0.052
THIGH_FRAC          = 0.224
SHIN_FRAC           = 0.241
SHOE_FRAC           = 0.038
```

Fractions derived from current 6.8-head values — existing Sasha renders stay visually identical. All other head counts now produce correct geometry.

`compute_landmarks()` signature gains `head_count: float = 6.8` (already present) — no other signature change needed.

### 3. New registry params: `skin_tone` and `face_scale`

Both are optional in the `gen` block. Defaults preserve current behaviour.

| Param | Type | Default | Effect |
|-------|------|---------|--------|
| `skin_tone` | hex string `"#RRGGBB"` | existing GP.Skin value | Overrides `GP.Skin` material fill after gamma decode to linear |
| `face_scale` | float | `1.0` | Uniform multiplier on all face feature coordinates and radii |

**`gen_humanoid_template.py`** — main builder function gains `skin_tone=None, face_scale=1.0` kwargs:
- `skin_tone`: parsed via `bytes.fromhex()`, gamma-decoded (`c/255)^2.2`), applied to GP.Skin fill before drawing.
- `face_scale`: passed into `_eyes()`, `_brows()`, `_nose()`, `_mouth()` helpers. Each helper multiplies its x-offsets and radii by `face_scale`.

**`assemble_characters.py`** — extracts `skin_tone` and `face_scale` from `char["gen"]` (with `.get()` defaults) and forwards to the template builder call.

### 4. Sasha registry entry

```json
"gen": {
  "head_count": 6.8,
  "build": "athletic",
  "hair": "none",
  "body_template": "humanoid_template",
  "accessories": [],
  "silhouette": "clean_severe",
  "skin_tone": "#7A5C3A",
  "face_scale": 1.15
}
```

`skin_tone` is a starting value for the render iteration loop. Final value is determined by visual quality scoring against `characters/sasha/front.jpeg`.

## Out of Scope

- Per-character limb ratio overrides (torso_fraction, shoulder_width, etc.) — defer until render reveals need
- Build-preset proportion tables — defer
- Hair, accessories, other characters' registry entries

## Test Impact

- Existing geometry tests: landmark coordinate assertions must be updated to match proportional math output for 6.8 heads (values should be numerically identical or very close)
- New tests: `compute_landmarks(5.0)` ankle_z must be > 0; `skin_tone` hex parse; `face_scale` coordinate multiplication
- `gen_sasha_body.py` tests (if any) deleted alongside the script
