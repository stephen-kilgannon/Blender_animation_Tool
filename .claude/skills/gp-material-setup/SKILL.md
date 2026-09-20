---
name: gp-material-setup
description: Use when Grease Pencil fills are black, missing, or wrong colors — covers the GP v3 show_stroke/show_fill flag gotcha, the complete material table, 5-layer canonical architecture, frame numbering, and FX shader thresholds.
---

# GP Material Setup

## Critical Gotcha — The Flag That Breaks Everything

`mat.grease_pencil.show_stroke` and `show_fill` **default to `False`** in GP v3.

If not set explicitly, nothing renders. This is the single highest-impact fix.

**Correct `make_gp_material()` call** (already in `pipeline/gp_utils.py`):
```python
make_gp_material(name, fill_color=None, stroke_color=(0,0,0,1),
                 show_stroke=True, show_fill=True)
```

Both flags must be passed explicitly. Never rely on defaults.

**Also never set `mat.use_nodes = False`** — this breaks color rendering. Remove from any existing code.

## stroke.fill_color Rule

`stroke.fill_color` must be `(0,0,0,0)` on ALL strokes. Material `fill_color` is authoritative. The old `propagate_fill_colors()` workaround is removed — it set per-stroke fill which overrides material and causes color drift.

## Complete Material Table

All 9 characters share this material set. Colors computed from hex values in `registry/characters.json` via `hex_to_rgba()` (sRGB→linear).

| Material | show_stroke | show_fill | stroke_color | fill_color |
|---|---|---|---|---|
| `GP.Skin` | False | True | `(0,0,0,0)` | skin hex |
| `GP.Skin.Shadow` | False | True | `(0,0,0,0)` | skin × 0.55 |
| `GP.Skin.Light` | False | True | `(0,0,0,0)` | skin × 1.35 (clamped) |
| `GP.Hair` | False | True | `(0,0,0,0)` | hair hex |
| `GP.Hair.Hi` | False | True | `(0,0,0,0)` | hair × 1.35 (clamped) |
| `GP.Suit` | False | True | `(0,0,0,0)` | suit hex |
| `GP.Suit.Shadow` | False | True | `(0,0,0,0)` | suit × 0.55 |
| `GP.Suit.Light` | False | True | `(0,0,0,0)` | suit × 1.35 (clamped) |
| `GP.Shirt` | False | True | `(0,0,0,0)` | shirt hex |
| `GP.Accent` | False | True | `(0,0,0,0)` | accent hex |
| `GP.Eye.White` | False | True | `(0,0,0,0)` | `#E0DDD8` |
| `GP.Eye.Iris` | False | True | `(0,0,0,0)` | `face.eye_color` hex |
| `GP.Eye.Pupil` | False | True | `(0,0,0,0)` | `#0A0A0A` |
| `GP.Outline` | True | False | `#000000` | `(0,0,0,0)` |
| `GP.Detail` | True | False | `#111111` | `(0,0,0,0)` |

Color arithmetic (functions in `pipeline/gp_utils.py`):
- `GP.*.Shadow`: `darken(base, 0.55)` — multiply RGB channels by 0.55
- `GP.*.Light` / `GP.*.Hi`: `lighten(base, 1.35)` — multiply RGB, clamp at 1.0

Eye color default: crew → `#7A9080`, corp → `#4A4A4A`.

## 5 Canonical Layers (bottom → top)

Confirmed across all 7 production reference files. **All REGULAR blend mode — no MULTIPLY anywhere.**

```python
LAYERS = [
    ("color",  "REGULAR", 1.0),  # base fill shapes: skin, hair, suit, shirt
    ("shadow", "REGULAR", 1.0),  # semi-transparent dark overlays
    ("line",   "REGULAR", 1.0),  # outlines + internal detail strokes
    ("face",   "REGULAR", 1.0),  # eyes/brows/nose/mouth
    ("fx",     "REGULAR", 1.0),  # rim highlight fill strokes
]
```

Defined in `pipeline/character/infrastructure/gen_humanoid_template.py`. Already implemented.

## Frame Numbering

- Front: frame 1 | Side: frame 10 | Quarter: frame 20 | Field offset: +30
- Body layers (`color`, `shadow`, `line`): front + side + quarter frames, static
- Face layer: same view frames + emotions 61 (Neutral) → 66 (Defeated)

## Shader Effects

Added after assembly in `assemble_characters.py` via `_add_gp_effects(gp_obj, faction, accent_rgba)`:

```python
# Glow — triggers on cyan/magenta accents only
glow = gp_obj.shader_effects.new("Glow", type='FX_GLOW')
glow.mode = 'LUMINANCE'
glow.threshold = 0.34   # cyan linear ≈ 0.8, magenta ≈ 0.7 → trigger
                        # skin/suit linear 0.04–0.4 → do not trigger
glow.size = (40, 0)
glow.samples = 16
glow.opacity = 0.6

# Rim — subtle warm edge light
rim = gp_obj.shader_effects.new("Rim", type='FX_RIM')
rim.mode = 'ADD'
rim.rim_color = (0.15, 0.12, 0.10)
rim.offset = (5, 7)
```

## Thickness Modifier

Added after assembly via `_add_thickness_modifier(gp_obj)`:

```python
gp_obj.modifiers.new("Thickness", type='GREASE_PENCIL_THICKNESS')
```

Base stroke radii stay small (0.001–0.005 world-space). The modifier provides a global scale handle. Do not change individual stroke radii to fix visual size — adjust the modifier instead.

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| Missing `show_fill=True` | Fills black or invisible | Pass `show_fill=True` to `make_gp_material()` |
| Missing `show_stroke=True` | Outlines missing | Pass `show_stroke=True` to `make_gp_material()` |
| `mat.use_nodes = False` | Wrong colors (override pipeline) | Remove this line entirely |
| `stroke.fill_color` set | Color drift, wrong material colors | Set `stroke.fill_color=(0,0,0,0)` everywhere |
| MULTIPLY blend mode | Over-dark artifacts | Change to REGULAR |
| `propagate_fill_colors()` call | Per-stroke fill overrides material | Remove function and all calls |
