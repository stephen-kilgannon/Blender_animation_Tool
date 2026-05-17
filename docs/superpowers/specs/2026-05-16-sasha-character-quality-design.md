# Sasha Character Quality — Design Spec

**Date:** 2026-05-16
**Goal:** Close the visual gap between current Sasha renders and the `characters/sasha/front.jpeg` reference by improving costume geometry, hair shape, and adding hand details — all config-driven and backward-compatible with the other 8 characters.

---

## Context

Current renders are functional but visually weak compared to the reference illustration. The reference shows a professional comic-style character: wide notched lapels with visible shirt collar points, hip welt pockets with flaps, styled curved bob hair with a highlight, and skin-tone hands. Current output has narrow lapel strokes, no pockets, a rectangular hair blob, and no hands.

Pilot on Sasha only. Once renders pass visual review against `front.jpeg`, the same changes benefit all characters whose registry entries use the `office` costume and `bob` hair style. No changes are required to other characters' registry entries.

---

## Reference Analysis (`characters/sasha/front.jpeg`)

| Element | Reference | Current |
|---------|-----------|---------|
| Lapel gap | ~40% of chest width (wide open V) | ~28% (too narrow) |
| Collar points | Two shirt collar triangles above lapel V | Missing |
| Blazer buttons | 2, at lower chest / upper abdomen | 2 dots but wrong position |
| Shirt buttons | 4 visible down centre front | 2 dots only |
| Hip pockets | Welt pocket + flap, both sides at hip_z + 0.10 | Missing |
| Shirt cuffs | Light blue band (~0.10 unit) below each sleeve | Single line only |
| Hair shape | Curved polyline bob, widens at cheek, narrows at chin | Rectangle |
| Hair parting | Left parting, asymmetric volume | None |
| Hair highlight | Thin lighter stroke across crown centre | Missing |
| Hands | Skin-tone oval at wrist, both sides | Missing |

---

## Scope

Four files change. No assembler changes. No scene/animation pipeline changes. No other character registry entries change.

| File | Changes |
|------|---------|
| `pipeline/costume_pieces.py` | Wider lapel gap, collar points, hip pockets, correct button positions, shirt buttons, cuff bands |
| `pipeline/gen_hair_library.py` | `_draw_bob` — curved shape, left parting stroke, highlight stroke |
| `pipeline/gen_humanoid_template.py` | `_fill_hand()` — skin-tone oval at wrist, both sides |
| `pipeline/gen_params.py` | Defaults for `hair.highlight_color` (null) and `hair.strand_count` (2) |
| `pipeline/character_schema.py` | Add `highlight_color` and `strand_count` to allowed hair fields |
| `characters/characters_registry.json` | Sasha entry: `hair.highlight_color`, `hair.strand_count` |

---

## Section 1: `costume_pieces.py` — `draw_office_blazer`

### 1a. Wider lapel gap

`gap` constant changes from `0.28` to `0.40`. This is the X coordinate of the inner blazer panel edge — widening it opens the shirt-visible V.

### 1b. Shirt collar points

Two small downward-pointing triangles drawn at the top of the lapel V, in the `GP.Shirt` material. Positioned just inside the lapel opening at neck_z:

```python
def draw_office_collar_points(frame, lm, shirt_mat_idx):
    _, neck_z = lm["neck_bottom"]
    gap = 0.40
    tip_dz = 0.12   # how far collar point drops below neck_z
    w = 0.07        # half-width of each collar point
    for side in (-1, 1):
        cx = side * (gap - 0.04)
        pts = [
            (cx - side * w, 0, neck_z),
            (cx,            0, neck_z - tip_dz),
            (cx + side * w, 0, neck_z),
        ]
        add_polyline_stroke(frame, pts, mat_idx=shirt_mat_idx, line_width=10, cyclic=True)
```

### 1c. Hip welt pockets with flaps

Two pockets, one each side. Each pocket is a horizontal slit stroke with a small rectangular flap above it:

```python
def draw_office_hip_pockets(frame, lm, suit_mat_idx, out_mat_idx):
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    pocket_w = 0.14
    flap_h   = 0.05
    slit_z   = hl_z + 0.10   # pocket slit sits above hip landmark
    for side, hx in ((-1, hl_x), (1, hr_x)):
        px = side * (abs(hx) * 0.65)   # inset from outer hip
        # slit
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z),
             (px + pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=10, cyclic=False)
        # flap
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z),
             (px - pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=8, cyclic=True)
```

### 1d. Blazer buttons — correct positions

Currently buttons are at `waist_z` and `waist_z - 0.18`. Reference shows 2 buttons at lower chest / upper abdomen. Reposition:

```python
button_z_top = waist_z + 0.15   # upper button
button_z_bot = waist_z - 0.05   # lower button
```

### 1e. Shirt buttons (in `draw_office_shirt_detail`)

Add 4 small dot strokes down the shirt centre front, evenly spaced between chin and waist:

```python
def draw_office_shirt_buttons(frame, lm, out_mat_idx):
    _, chin_z = lm["chin"]
    _, waist_z = lm["waist_left"]
    n = 4
    for i in range(n):
        bz = chin_z - 0.10 - i * ((chin_z - 0.10 - waist_z) / (n - 1))
        add_polyline_stroke(frame, [(0.0, -0.01, bz), (0.0, -0.01, bz)],
                            mat_idx=out_mat_idx, line_width=14)
```

### 1f. Shirt cuff bands (in `draw_office_shirt_detail`)

Replace the single cuff line with a filled rectangle band at each wrist:

```python
cuff_h = 0.08
# left cuff
add_polyline_stroke(frame,
    [(wl_x + 0.02, -0.01, wl_z + cuff_h),
     (wl_x + 0.16, -0.01, wl_z + cuff_h),
     (wl_x + 0.16, -0.01, wl_z),
     (wl_x + 0.02, -0.01, wl_z)],
    mat_idx=shirt_mat_idx, line_width=12, cyclic=True, fill_color=shirt_fill)
# right cuff (mirror)
```

---

## Section 2: `gen_hair_library.py` — `_draw_bob`

Replace the rectangle with a closed polyline that reads as a styled chin-length bob.

### Shape (fill mass)

```python
pts_fill = [
    (-0.10, 0, 5.12),   # crown — left of centre (parting side has less volume)
    ( 0.18, 0, 5.10),   # crown right — slightly higher volume
    ( 0.42, 0, 4.95),   # right side upper
    ( 0.40, 0, 4.18),   # right lower — starts curving in
    ( 0.22, 0, 4.05),   # right chin — inward curve
    (-0.22, 0, 4.05),   # left chin
    (-0.40, 0, 4.18),   # left lower
    (-0.42, 0, 4.95),   # left side upper
]
add_polyline_stroke(fill_frame, pts_fill, mat_idx=mat_idx, line_width=1, cyclic=True)
```

### Outline (same pts, heavier weight)

```python
add_polyline_stroke(outline_frame, pts_fill, mat_idx=mat_idx, line_width=25, cyclic=True)
```

### Left parting stroke

```python
add_polyline_stroke(outline_frame,
    [(-0.08, 0, 5.12), (-0.05, 0, 4.85)],
    mat_idx=mat_idx, line_width=10, cyclic=False)
```

### Volume lines (`strand_count`)

`strand_count` strokes following the fall of the hair on each side, evenly distributed across the hair mass width:

```python
for i in range(strand_count):
    t = (i + 1) / (strand_count + 1)
    sx = -0.38 + t * 0.76   # spread across hair width
    add_polyline_stroke(outline_frame,
        [(sx, 0, 5.05 - abs(sx) * 0.05),
         (sx * 0.95, 0, 4.15)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
```

### Highlight stroke

Drawn using a separate material or by overriding stroke color at draw time. Color comes from `hair.highlight_color`; if absent, auto-lighten the base color by 40%.

```python
add_polyline_stroke(highlight_frame,
    [(-0.05, 0, 5.10), (0.18, 0, 5.08), (0.30, 0, 4.90)],
    mat_idx=highlight_mat_idx, line_width=10, cyclic=False)
```

---

## Section 3: `gen_humanoid_template.py` — `_fill_hand`

Small skin-tone oval drawn at wrist position on the `fill.skin` layer. Called from `build_template` after `_fill_neck`.

```python
def _fill_hand(frame, lm, mat_idx, side: int):
    import math
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    hw_hand, hh_hand = 0.07, 0.12
    pts = []
    n = 10
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((wx + hw_hand * math.cos(a), 0, wz - 0.06 + hh_hand * math.sin(a)))
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

---

## Section 4: Registry and Schema

### `gen_params.py` — new optional defaults

```python
"hair.highlight_color": None,   # null → auto-lighten from hair.color
"hair.strand_count":    2,
```

### `character_schema.py`

Add `"highlight_color"` and `"strand_count"` to the set of allowed keys under the `hair` field validator.

### `characters_registry.json` — Sasha entry

```json
"hair": {
  "style": "bob",
  "color": "#3D2B1A",
  "highlight_color": "#6B4A2A",
  "strand_count": 3
}
```

---

## Validation

1. Run `build_all.py` (or fast rebuild — humanoid template + assemble Sasha + render Sasha)
2. Open `renders/sasha/turnaround_office_front.png`
3. Compare against `characters/sasha/front.jpeg`
4. Score using CLAUDE.md checklist — silhouette/turnaround ≥ 7.0 to pass

---

## Success Criteria

- Wide lapel V visible in front render
- Shirt collar points visible above lapel opening
- Hip welt pocket flaps visible on both sides
- Shirt cuff bands visible at both wrists
- Bob hair reads as a styled curved shape, not a rectangle
- Highlight visible on hair crown
- Skin-tone hand shapes visible at both wrists
- All existing 461 tests continue to pass
- No other character's render changes (no other registry entries modified)
 