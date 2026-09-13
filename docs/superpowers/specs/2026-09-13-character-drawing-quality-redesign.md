# Character Drawing Quality Redesign — Design Spec
**Date:** 2026-09-13  
**Status:** Approved  
**Scope:** Architectural overhaul of the procedural GP drawing system to match reference illustration quality across all 9 characters

---

## Problem Statement

After multiple iteration rounds the procedural renders have hit a quality ceiling. Patch-on-patch fixes have addressed individual artifacts but the underlying drawing architecture has ten structural root causes that prevent reaching reference quality. Parameter tuning alone cannot close this gap — the system needs architectural changes.

**Current renders score approximately 4–5/10 against reference.**  
**Target: ≥7.0 silhouette/turnaround/emotion, ≥8.0 technical across all 9 characters.**

---

## Root Cause Analysis

### RCA-1 — Body Aspect Ratio Is Fundamentally Too Narrow
`torso_hw_s = 0.5` gives a shoulder half-width of 0.5 units against a body height of 6.8 units — a 6.8:1 height:width ratio. The reference is approximately 2.5:1. Characters read as needles. `shoulder_scale` tuning cannot fix a base that is already 2–3× too narrow.

**Fix:** Recalibrate the anatomy landmark model. Widen the torso base so that at default anatomy, shoulder width is roughly 2–2.5× head width. This requires updating `compute_landmarks()` defaults and all per-character `torso_hw_s` values.

---

### RCA-2 — Hair Polygon Produces a Hexagonal Head Silhouette
`_bob_pts` generates a low-resolution polygon. At render size the head reads as a boxy helmet. Multiple CHANGELOG patches (crown flattening, CCW winding) fixed winding artifacts but not shape quality. The bob outline needs bezier-quality curves and the volume must come from directional strokes, not a polygon fill.

**Fix:** Replace `_bob_pts` polygon outline with a high-resolution bezier spline (100+ points). Add `volume_strokes` directional strokes inside the hair mass driven by `hair.volume_strokes` in the registry JSON. Separate the hair silhouette (closed bezier) from the volume strokes (open catmull-rom lines following the flow direction).

---

### RCA-3 — Fill and Stroke Materials Share GP Layers
The GP `color` layer holds both filled area shapes and line-detail strokes simultaneously. GP v3's even-odd fill rule creates transparent holes wherever strokes cross or overlap. Three separate fixes in the CHANGELOG addressed symptoms; the root cause — mixing fills and lines in one layer — was never resolved.

**Fix:** Enforce strict layer separation:
- `fill` layer: closed fill strokes only, no line strokes, correct winding
- `line` layer: open/closed line strokes only, no fill materials
- `face` layer: face feature strokes (always drawn over fills)
- `shadow` layer: shadow shape fills (between `fill` and `line`)
- `fx` layer: glow/effect strokes (top)

No stroke may use a fill material in the `line` layer. No stroke may use a line material in the `fill` layer.

---

### RCA-4 — Costume Fills Don't Fully Cover the Body Template
The template body (skin oval, arm fills, torso, legs) is rendered underneath costume fills. Where costume geometry doesn't precisely match the body silhouette, skin bleeds through. The enforcer's golden skin circle under the visor is the extreme case; every humanoid character has this to varying degrees.

**Fix:** The body template skin fills are drawn as the base layer. Costume fill shapes must be authored to completely cover their zones — blazer covers full torso/arm extent, trousers cover full leg extent. Add a coverage check: each costume piece's fill convex hull must enclose the body geometry beneath it. Alternatively, make the body template fill invisible (alpha 0) and rely entirely on costume fills for all visible color areas.

---

### RCA-5 — Silhouette Stroke Weight Is Not Applied to Body Outline Strokes
The three-tier weight system (silhouette/seam/detail, added in `f49be54`) was applied to costume pieces only. The body outline strokes (head oval, arm outlines, leg outlines in the template) were never updated. These read at default weight alongside interior seam lines, destroying the thick/thin contrast that cel-shading depends on.

**Fix:** Apply `line_weights.silhouette` to all outer-body-boundary strokes in `gen_humanoid_template.py` — head oval, shoulder-to-hip outline, arm outer edge, leg outer edge. Apply `line_weights.seam` to internal division lines only. The reference uses approximately 45px silhouette / 12px seam / 8px detail.

---

### RCA-6 — Side View Has No Depth Silhouette
Side-view drawing generates a near-rectangular body. The reference side profile shows: chest protrusion, stomach curve, lower back curve, buttocks, jaw/chin profile, and hair mass extending behind the skull. None of these silhouette beats exist in `_outline_side` or `_fill_torso_side`.

**Fix:** Rewrite `_outline_side` to generate a proper lateral silhouette using anatomy landmarks. Minimum control points: front-of-chest, stomach tuck, hip front, buttocks, lower back, upper back, neck front, chin, jaw, skull back. The hair side silhouette must extend behind the head by `hair.side_depth` units.

---

### RCA-7 — Face Feature Strokes Are Sized for Bust-Crop, Not Full-Body Turnaround
Face strokes (`_eyes`, `_nose`, `_mouth`) were calibrated for the emotion bust-crop render where the head fills ~60% of a 512px frame. In the full-body turnaround, the head is ~80–100px. All facial detail is near-invisible. This is why turnaround renders look blank-faced while emotion renders show features.

**Fix:** Face strokes must scale relative to the rendered head size in frame, not to world units. Drive all face feature geometry from `face` JSON params so per-character scale can be tuned. Add a `face.render_scale` multiplier applied at draw time that compensates for the head's fraction of the full-body frame.

---

### RCA-8 — No Shadow Shapes Exist — Fills Read as Flat Plastic
All characters have solid flat fills with zero shadow shapes. The reference's cel-shading quality comes almost entirely from hard-edge shadow zones: jaw crescent, under-nose wedge, cheekbone plane, neck shadow, clothing wrinkle shadows. This layer is structurally absent.

**Fix:** Add a `shadow` GP layer. Implement `_draw_skin_shadows(frame, lm, skin_cfg)` that draws hard-edge filled shadow shapes for each enabled zone in `skin.shadow_zones`. Shadow colour auto-derived as `skin.tone` darkened by `skin.shadow_intensity` unless `skin.shadow_color` is explicitly set. Add clothing shadow shapes inside costume draw functions (lapel shadow, sleeve underside shadow).

---

### RCA-9 — Clothing Geometry Uses Too Few Control Points
Blazer, trousers, lapels, and sleeves use 5–8 vertex polylines. The reference uses organic curves: tapered sleeves, curved lapel edges, gentle trouser drape. 5-point polylines cannot represent these.

**Fix:** Replace critical costume polylines with catmull-rom curves (infrastructure already exists in `gp_utils.catmull_rom`). Minimum control point counts: blazer body outline 16 points, lapel edge 10 points, sleeve 12 points, trouser leg 10 points. Use `catmull_rom()` for all curves that define silhouette or major seam shapes.

---

### RCA-10 — Even-Odd Fill Rule Was Worked Around, Not Solved
Three separate CHANGELOG patches addressed GP v3 even-odd hole artifacts. The pattern of fix → new artifact → fix will continue as long as fills are authored in the same layer as crossing strokes. This is a consequence of RCA-3 and is fully resolved by its fix.

---

## Architecture Changes

### New GP Layer Stack (ordered bottom to top)
```
fill        — closed fill shapes, correct winding, no line strokes
shadow      — hard-edge shadow fill shapes (skin + clothing)
line        — open/closed line strokes, no fill materials
face        — eyes, brows, nose, mouth, ear strokes
fx          — glow, scan-line, aura effects
```

### New File: `pipeline/gp/infrastructure/shadow_shapes.py`
Contains `draw_skin_shadows(frame, lm, skin_cfg)` and per-zone shadow polygon generators. No bpy-only code in the signature — testable via mock frame.

### Extended `pipeline/character/domain/body/geometry.py`
Add side-profile landmark points: `chest_front_z`, `stomach_tuck_z`, `hip_front_x`, `buttock_back_x`, `lower_back_x` — derived from anatomy fractions, not hardcoded.

### Extended `pipeline/gp/application/draw_registry.py`
All registered costume draw functions receive `line_weights` dict. Functions that currently hardcode stroke widths switch to `lw.get("seam", 12)` etc.

---

## JSON Schema Extension

### `face` block (replaces near-empty stub)
```json
"face": {
  "scale": 1.15,
  "jaw_softness": 0.6,
  "cheekbone_prominence": 0.55,
  "render_scale": 1.0,
  "eyes": {
    "shape": "almond",
    "rx": 0.125,
    "rz": 0.09,
    "spacing": 0.195,
    "iris_color": "#5A7A6A",
    "lash_weight": 10,
    "highlight": true
  },
  "brows": {
    "shape": "arched",
    "weight": 35,
    "color": "#1A1008",
    "arch_height": 0.05
  },
  "nose": {
    "type": "button",
    "width": 0.10,
    "bridge_height": 0.18,
    "nostril_flare": 0.03
  },
  "mouth": {
    "width": 0.145,
    "fullness": 0.6,
    "lip_color": "#8A6A5A"
  }
}
```
Eye params (`eye_rx`, `eye_rz`, `brow_weight`) migrated from `anatomy` to `face.eyes` and `face.brows`. `anatomy` versions kept as fallback during migration, removed once all 9 JSONs are updated.

### `skin` block extension
```json
"skin": {
  "tone": "#B89870",
  "shadow_intensity": 0.65,
  "shadow_color": null,
  "shadow_zones": {
    "under_jaw": true,
    "nose_bridge": true,
    "upper_lid": true,
    "cheekbone": true,
    "neck": true
  }
}
```

### `hair` block extension
```json
"hair": {
  "style": "bob",
  "volume_strokes": 10,
  "flow_direction": "under",
  "part": "left",
  "side_depth": 0.25,
  "color": "#3D2B1A",
  "shadow_color": "#1E150D",
  "highlight_color": "#6B4A2A",
  "highlight_width": 15,
  "highlight_pts": [...]
}
```

### New top-level `line_weights` block
```json
"line_weights": {
  "silhouette": 45,
  "seam": 12,
  "detail": 8,
  "face_feature": 10
}
```

### `anatomy` block — torso width recalibration
Default `torso_hw_s` raised from 0.50 to 0.72 to correct the needle-body aspect ratio. All 9 per-character JSONs updated. `shoulder_scale` values re-evaluated against new base.

---

## Quality Thresholds (unchanged from existing spec)

| Category | Pass threshold |
|---|---|
| Silhouettes (front/side/quarter) | avg ≥ 7.0 |
| Turnarounds | avg ≥ 7.0 |
| Emotions | avg ≥ 7.0 |
| Technical | avg ≥ 8.0 |

All thresholds must be met per character before that character is considered complete.

---

## Implementation Order

The 10 RCAs are sequenced so that each fix unblocks the next:

1. **Layer separation (RCA-3, RCA-10)** — establish fill/shadow/line/face/fx layer stack. Unblocks all subsequent visual work.
2. **Torso width recalibration (RCA-1)** — fix aspect ratio. Unblocks proportion scoring.
3. **Silhouette stroke weights (RCA-5)** — apply thick/thin contrast. Immediately visible.
4. **Clothing geometry curves (RCA-9)** — catmull-rom on all silhouette-defining costume strokes.
5. **Costume fill coverage (RCA-4)** — ensure fills cover body template fully.
6. **Shadow shape system (RCA-8)** — new shadow layer, skin + clothing shadows.
7. **Side view silhouette (RCA-6)** — proper lateral profile with depth landmarks.
8. **Hair volume (RCA-2)** — bezier crown spline + directional volume strokes.
9. **Face scale + feature quality (RCA-7)** — face params from JSON, scale calibrated for full-body frame.
10. **Per-character JSON extension + MCP tuning loop** — extend all 9 JSONs with new face/shadow/hair params, tune via MCP visual loop until all characters pass thresholds.

---

## Files Affected

| File | Change |
|---|---|
| `pipeline/character/domain/body/geometry.py` | Add side-profile landmark points |
| `pipeline/character/infrastructure/gen_humanoid_template.py` | Layer stack, silhouette weights, face scale, hair bezier |
| `pipeline/gp/infrastructure/shadow_shapes.py` | New — shadow zone polygon generators |
| `pipeline/gp/application/draw_registry.py` | Pass `line_weights` to all draw functions |
| `pipeline/costume/infrastructure/costume_pieces.py` | Catmull-rom curves, `line_weights` param, fill coverage |
| `registry/characters/*.json` | Extended `face`, `skin`, `hair`, `line_weights` blocks; `torso_hw_s` recalibration |
| `tests/` | New tests for shadow shapes, layer separation, line weight propagation |
