# Phase 2 Close — Design Spec
**Date:** 2026-05-15  
**Areas:** Emotion expressions redesign · Hair library verification · Diagnostic cleanup

---

## 1. Emotion Expressions Redesign

### Problem

`gen_humanoid_template.py` already writes emotion frames 1–6 into the `face` layer. The expressions are geometrically distinct but **visually invisible** at 512px render size:

- Brow shift of 0.06 units → ~4px at ortho_scale 7 over 512px
- Mouth corner shift of 0.025 → ~2px
- Eye squint change: 0.032 → 0.026 radius → imperceptible

All 6 renders look identical. The reference image (`characters/sasha/expressions.jpeg`) shows expressions that are unambiguous: pronounced V-brows for Angry, wide eyes + open mouth for Stressed, clear upturned smile for Happy.

### Architecture Decision: Per-Region Sub-Layers

Replace the single `face` layer with four focused layers:

| Layer | Contents | Emotion frames |
|---|---|---|
| `face.base` | Nose only (static) | Single keyframe, never changes |
| `face.brows` | Brow strokes | Keyed at 1–6 (emotions) + 10, 20, 31, 40, 50 (neutral) |
| `face.eyes` | Eye + eyelid strokes | Keyed at 1–6 + other views (neutral) |
| `face.mouth` | Mouth strokes | Keyed at 1–6 + other views (neutral) |

**Why this wins long-term:**
- Phase 3 animation: mouth can animate independently of brows (e.g. speaking while angry)
- Per-character overrides target one region, not the whole face
- Adding a new emotion is additive — append frame 7 to each region layer
- Blender's layer panel is self-documenting

### Expression Spec — Target Values

All offsets relative to `compute_landmarks()` at current head_count. Values are in world units.

#### Brows (`_brows`)
Current signature: `_brows(frame, lm, mat_idx, inner_dz, outer_dz)`  
New: brow strokes are wider and use larger offsets. The brow arc becomes more pronounced via a middle control point.

| Emotion | inner_dz | outer_dz | shape note |
|---|---|---|---|
| Neutral | 0.0 | 0.0 | flat gentle arc |
| Angry | **-0.18** | **+0.10** | steep V inward, dramatic furrow |
| Stressed | **+0.15** | **-0.08** | inner raised (worry arch), outer drops |
| Happy | **+0.06** | **+0.12** | full arch, lifted |
| Focused | **-0.08** | **+0.04** | slight furrow, attentive |
| Defeated | **-0.04** | **-0.14** | outer droops heavily, sad slope |

#### Eyes (`_eyes`)
Current: oval with `squint` parameter that barely changes radius.  
New: split into eye body (iris oval) and a separate **eyelid stroke** (curved line across top of eye). Openness is controlled by how much the lid covers the iris.

**Openness scale:** `1.0` = neutral (lid at top of iris). `> 1.0` = lid raised, more white visible. `< 1.0` = lid lowered/squinting. Implemented as a vertical offset on the eyelid stroke position.

| Emotion | Openness | Lid note |
|---|---|---|
| Neutral | 1.0 | lid sits at eye top |
| Angry | 0.5 | lid cuts halfway across iris — narrow |
| Stressed | 1.4 | lid raised, whites visible above iris |
| Happy | 1.2 | slightly lifted, bright |
| Focused | 0.7 | lid lowered, intent |
| Defeated | 0.6 | heavy lid, downcast |

#### Mouth (`_mouth`)
Current: 3-point arc. Cannot represent open mouth.  
New: mouth shape is chosen from an enum. Each shape is a distinct drawing.

| Shape | Description | Strokes |
|---|---|---|
| `closed` | thin arc, neutral | single 3-point arc |
| `parted` | slight gap, resting open | upper lip arc + lower lip arc, small gap |
| `open_o` | surprise / stress open | oval (`_oval`), small-medium |
| `grimace` | angry/frustrated | thin horizontal line, corners pull down, no softness |
| `smile` | corners up, teeth hint | upper arc with higher corners, short lower stroke |
| `frown` | defeated, corners down | arc with pronounced downward corners |

| Emotion | Mouth shape |
|---|---|
| Neutral | `parted` |
| Angry | `grimace` |
| Stressed | `open_o` |
| Happy | `smile` |
| Focused | `closed` |
| Defeated | `frown` |

### Files Changed

| File | Change |
|---|---|
| `pipeline/gen_humanoid_template.py` | Replace `face` layer with four region layers; expand `_eyes`, `_brows`, `_mouth` helpers; update all `_face_*` and `_draw_*` functions |
| `pipeline/emotion_frames.py` | Delete — point-offset approach fully replaced by template draw functions |
| `pipeline/assemble_characters.py` | Guard at line 200 left as-is (correctly skips for `humanoid_template`); no change needed |

### LAYERS Constant Update

```python
LAYERS = [
    "fill.suit", "fill.hair", "fill.skin", "fill.accent",
    "fill.glow", "detail", "outline",
    "face.base", "face.brows", "face.eyes", "face.mouth",  # replaces "face"
]
```

### Emotion Frame Constant

```python
# emotion_frames.py / gen_humanoid_template.py
EMOTION_FRAME_MAP = {
    "neutral":  1,
    "angry":    2,
    "stressed": 3,
    "happy":    4,
    "focused":  5,
    "defeated": 6,
}
```

These frame numbers are already correct in `render_batch.py` — no change needed there.

---

## 2. Hair Library Verification

### Problem

Characters with non-bob styles (trevor/neil: tousled, lynx: undercut, syndicate: styled) use the `attach_hair` append path, which loads a collection from `hair_library.blend`. The library shapes are simple rectangles with modest polyline accents. At 512px they likely render as undifferentiated grey caps with minimal silhouette variation.

### Approach

**Step 1 — Improve shape drawing.** The library drawers in `gen_hair_library.py` are simple rectangles. Improvements:

| Style | Current | Target |
|---|---|---|
| `tousled` | rect + polyline crown arc | More asymmetric: larger volume offset, longer swept accent strokes |
| `undercut` | rect + single sweep | Faded side (thin rect, lower height) + longer top sweep falling to one side |
| `styled` | symmetric rect | Clean professional: slight centre part line, symmetrical but tighter |
| `braids` | crown rect + two braid loops | Braid loops extend lower (to shoulder level), more visible at 512px |

**Step 2 — Rebuild library and re-render.** Run `gen_hair_library.py`, then re-assemble and re-render the affected characters (trevor, neil, lynx, syndicate). Visually verify distinct silhouettes at 512px.

### Files Changed

| File | Change |
|---|---|
| `pipeline/gen_hair_library.py` | Improve `_draw_tousled`, `_draw_undercut`, `_draw_styled`, `_draw_braids` |

---

## 3. Diagnostic Cleanup (Phase 2 Close)

### Problem

20 `diag_*.py` scripts in `pipeline/` are untracked exploration tools from Phase 2 debugging (fills, opacity, EXR, emission, world colour, etc.). They clutter the pipeline directory and have no role in Phase 3.

### Approach

Delete all 20 files. They are untracked (never committed), so no git history is affected.

```
pipeline/diag_colour_test.py       pipeline/diag_gp_colour_source.py
pipeline/diag_eevee_fills.py       pipeline/diag_gp_emission.py
pipeline/diag_eevee_fix.py         pipeline/diag_gp_nodes.py
pipeline/diag_exr_values.py        pipeline/diag_gp_props.py
pipeline/diag_fill_opacity.py      pipeline/diag_inspect_materials.py
pipeline/diag_fill_opacity2.py     pipeline/diag_mix_factor.py
pipeline/diag_gp_colour_source.py  pipeline/diag_opacity.py
pipeline/diag_render_direct.py     pipeline/diag_stroke_attrs.py
pipeline/diag_stroke_materials.py  pipeline/diag_use_lights.py
pipeline/diag_workbench.py         pipeline/diag_world_colour.py
pipeline/diag_world_strength.py
```

Add `CHANGELOG.md` entry closing Phase 2.

---

## Implementation Order

1. **Diagnostic cleanup** — zero risk, unblocks clean working directory
2. **Emotion redesign** — highest visual impact, most code change
3. **Hair verification** — depends on having renders to assess

---

## Success Criteria

| Area | Pass |
|---|---|
| Emotions | 6 renders clearly distinct at 512px; each emotion readable without label |
| Hair | Non-bob styles have a distinct silhouette at 512px, not a uniform cap |
| Cleanup | `pipeline/diag_*.py` = 0 files; CHANGELOG updated |
