# Sasha Character Generation V2 — Design Spec

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the current rectangle-based Sasha generator with a fully procedural, reference-driven character that produces an organic body, simplified face, and two costume variants (office + field) in a single `.blend` file with frame-based variant switching.

**Scope:** Sasha only. Other characters are unaffected unless explicitly noted.

**References:** All stroke geometry must be derived from the following source images:
- `characters/sasha/office_turnaround.jpeg` — office costume proportions and detail
- `characters/sasha/office_silhouette.jpeg` — office silhouette shape language
- `characters/sasha/field_turnaround.jpeg` — field costume proportions and detail
- `characters/sasha/field_equipment.jpeg` — field equipment closeup
- `characters/sasha/expressions.jpeg` — facial expression range
- `characters/sasha/wardrobe_variants.jpeg` — full variant overview

---

## Architecture

Three separated concerns, each with its own file:

1. **Body + face** — `pipeline/gen_humanoid_template.py` (rewritten)
2. **Costume pieces** — `pipeline/gen_costume_library.py` (new)
3. **Assembly + variant frames** — `pipeline/assemble_characters.py` (updated)

The render and validation pipeline then handles both variants automatically.

---

## 1. Body & Face — `gen_humanoid_template.py`

### Landmark System

The entire body is built from a set of named anatomical landmark coordinates computed from `head_count`. All costume pieces and face features are positioned relative to these landmarks — not hardcoded positions.

| Landmark | Description |
|----------|-------------|
| `head_top` | Top of skull |
| `chin` | Bottom of jaw (= `head_top` minus 1 head unit) |
| `neck_top` | Where neck meets jaw |
| `neck_bottom` | Where neck meets shoulders |
| `shoulder_left`, `shoulder_right` | Outer shoulder points (~1.5 head widths apart) |
| `waist_left`, `waist_right` | Narrowest torso point (~0.85 head widths apart) |
| `hip_left`, `hip_right` | Hip flare (~1.1 head widths apart) |
| `knee_left`, `knee_right` | Mid-leg |
| `ankle_left`, `ankle_right` | Bottom of leg |
| `elbow_left`, `elbow_right` | Mid-arm |
| `wrist_left`, `wrist_right` | End of arm |

All coordinates expressed in GP canvas units (XZ plane, Y=0 depth offset per layer).

### Body Layers

| Layer | Contents | Line weight |
|-------|----------|-------------|
| `body_outline` | Full silhouette — head oval, neck, torso contour (shoulder→waist→hip), legs, arms | 2.5pt |
| `body_detail` | Internal lines — centre torso, arm seam, leg seam | 1.0pt |
| `face` | Simplified face features (see below) | 1.0pt |
| `hair` | Power bob strokes (see below) | 1.5pt |

### Body Outline Construction

The body contour is a single closed polyline using enough points to approximate organic curves — minimum 8 points per curved segment (shoulder arc, waist taper, hip flare). It is NOT a series of separate rectangles.

Female athletic proportions per `character_spec.md`:
- Shoulders: ~1.5× head width
- Waist: ~0.85× head width (visible taper)
- Hips: ~1.1× head width (slight flare)
- Legs: tapered from hip to ankle
- Arms: tapered from shoulder to wrist

### Simplified Face

Positioned relative to `head_top` and `chin` landmarks. All strokes on the `face` layer.

| Feature | Stroke type | Notes |
|---------|-------------|-------|
| Eyes | Two short thick strokes (radius ~0.04) | Placed at 40% down from head_top, spaced 0.3 head widths apart |
| Eyebrows | Two short arc strokes above eyes | Slight upward angle, 1.0pt |
| Nose | Small inverted-V polyline | Placed at 60% down from head_top |
| Mouth | Single curved arc stroke | Placed at 75% down from head_top |

The `face` layer is written to frame 1. The existing `emotion_frames.py` system copies and offsets these strokes to generate all 6 emotion keyframes. No changes needed to `emotion_frames.py`.

### Power Bob Hair

The power bob is a set of layered arc strokes wrapping the head oval — not a single blob. Strokes follow the reference: volume at the sides, slight inward curve at the ends, fringe across the forehead.

Minimum stroke count: 6 strokes (fringe, left side volume, right side volume, left under-layer, right under-layer, nape).

---

## 2. Costume Library — `gen_costume_library.py`

**Output:** `library/costume_library.blend`

Each costume piece is a standalone GP object. Pieces are positioned in neutral space centred at the origin. The assembler translates them to align with the body's landmark coordinates after appending.

Each piece carries its own GP materials. Colours that match registry keys (`suit`, `undershirt`, `glow`, etc.) are overridden by the assembler at assembly time using the registry `colors` block.

### Office Variant Pieces

All geometry derived from `office_turnaround.jpeg` and `office_silhouette.jpeg`.

| Object name | Contents | Key geometry notes |
|-------------|----------|--------------------|
| `costume.office_blazer` | Blazer body + lapels | Lapel angle matches reference front view; single notch lapel; two button positions as small strokes |
| `costume.office_shirt_detail` | Collar points + cuffs | Collar sits above blazer neckline; cuffs extend 0.5cm below sleeve |
| `costume.office_trousers` | Straight-leg trouser outline + centre crease seam | Sits below waist landmark, tapers slightly to ankle |
| `costume.office_shoes` | Heeled shoe silhouette | Block heel, practical height per reference; separate stroke for sole edge |
| `costume.office_lapel_pin` | Small filled circle | Cyan glow material; positioned on left lapel |
| `costume.office_tablet` | Thin bezel-less rectangle + cyan glow edge stroke | Held at 45-degree angle in right hand per spec |

### Field Variant Pieces

All geometry derived from `field_turnaround.jpeg` and `field_equipment.jpeg`.

| Object name | Contents | Key geometry notes |
|-------------|----------|--------------------|
| `costume.field_shirt` | Light blue shirt — collar, torso, full sleeves, cuffs | Base layer underneath vest; collar visible above vest neckline |
| `costume.field_vest` | Tactical vest body + shoulder straps + MOLLE pouch rectangles | Chest panel with 4 pouch strokes; shoulder strap strokes per reference; cable loop stroke on right shoulder |
| `costume.field_trousers` | Cargo pants outline + side cargo pocket strokes + knee articulation | Wider leg than office trousers; two cargo pocket rectangles per leg |
| `costume.field_shoes` | Shorter block-heeled shoe silhouette | Lower heel than office; same toe shape |
| `costume.field_belt` | Utility belt strap + badge holder + device pouch strokes | Badge on left hip; device pouch on right hip; small tool strokes on belt |

---

## 3. Registry Schema — `characters/characters_registry.json`

Sasha's entry is updated as follows:

```json
"sasha": {
  "archetype": "humanoid",
  "faction": "crew",
  "palette": "crew_cyan",
  "colors": {
    "suit": "#003366",
    "undershirt": "#A2CFFE",
    "glow": "#00FFFF"
  },
  "gen": {
    "head_count": 6.8,
    "build": "athletic",
    "hair": "power_bob",
    "accessories": [],
    "silhouette": "clean_severe"
  },
  "costumes": {
    "office": {
      "frame": 1,
      "pieces": [
        "office_blazer",
        "office_shirt_detail",
        "office_trousers",
        "office_shoes",
        "office_lapel_pin",
        "office_tablet"
      ]
    },
    "field": {
      "frame": 20,
      "pieces": [
        "field_shirt",
        "field_vest",
        "field_trousers",
        "field_shoes",
        "field_belt"
      ]
    }
  }
}
```

**Changes from current registry:**
- `head_count` corrected from 5.5 → 6.8 (spec says 6.8 heads)
- `colors.suit` updated from `#2C2C2C` → `#003366` (navy, matches office reference)
- `accessories` cleared (costume pieces replace the old accessory system for Sasha)
- `costumes` block added (new)

Characters without a `costumes` block are unaffected by all assembler changes.

---

## 4. Assembler Changes — `assemble_characters.py`

The assembler gains a `build_costume_variants(char_name, cfg, scene, gp_obj, library_dir)` function:

```
for each variant in cfg["costumes"]:
    set scene frame to variant["frame"]
    for each piece_name in variant["pieces"]:
        append costume.<piece_name> from costume_library.blend
        translate piece origin to its anchor landmark:
            blazer/shirt/vest/trousers → neck_bottom (top of torso)
            shoes → ankle_left / ankle_right
            lapel_pin → shoulder_left offset inward
            tablet/belt → waist landmark
        apply color overrides from cfg["colors"]
```

Characters without a `costumes` block skip this function entirely — their code path is unchanged.

The body base (HUM.GP) is always assembled first. Costume pieces are appended on top. Emotion frames are written last (face layer only, independent of costume variant).

---

## 5. Render Pipeline Changes — `render_batch.py`

For characters with a `costumes` block, renders are variant-aware:

| Frame | Pass | Output files |
|-------|------|-------------|
| 1 (office) | Turnaround | `turnaround_office_front.png`, `turnaround_office_side.png`, `turnaround_office_quarter.png` |
| 1 (office) | Silhouette | `silhouette_office_front.png`, `silhouette_office_side.png`, `silhouette_office_quarter.png` |
| 20 (field) | Turnaround | `turnaround_field_front.png`, `turnaround_field_side.png`, `turnaround_field_quarter.png` |
| 20 (field) | Silhouette | `silhouette_field_front.png`, `silhouette_field_side.png`, `silhouette_field_quarter.png` |
| per emotion | Front only | `emotion_neutral.png` … `emotion_defeated.png` (unchanged) |

Characters without a `costumes` block render exactly as before.

---

## 6. File Change Summary

| File | Status | Notes |
|------|--------|-------|
| `pipeline/gen_humanoid_template.py` | Rewritten | Organic body, landmark system, simplified face |
| `pipeline/gen_costume_library.py` | New | All costume piece GP objects |
| `pipeline/gen_hair_library.py` | Updated | Power bob — layered arc strokes, 6+ strokes |
| `pipeline/assemble_characters.py` | Updated | `build_costume_variants()`, frame-based assembly |
| `pipeline/render_batch.py` | Updated | Variant-aware render passes |
| `pipeline/build_all.py` | Updated | Add costume library step |
| `characters/characters_registry.json` | Updated | Sasha costumes block, corrected head_count |
| `library/costume_library.blend` | New (generated) | Output of gen_costume_library.py |

---

## 7. Quality Gates

For this spec to be considered complete, the generated output must be reviewed against the reference images using the visual quality loop in `docs/workflows/character_build_workflow.md`.

Pass thresholds:
- Silhouettes (office + field): avg ≥ 7.0
- Turnarounds (office + field): avg ≥ 7.0
- Emotions: avg ≥ 7.0
- Technical: avg ≥ 8.0

The body silhouette must read as an organic human figure — not as rectangles. The office and field variants must be visually distinct from each other in silhouette alone.

---

## 8. Out of Scope

- Face detail upgrade (irises, lip definition, nose bridge) — deferred to future spec
- Other characters — no changes to trevor, neil, lynx, steve, enforcer, cryptolocker, syndicate, auditor
- Animation loops, walk cycles, sprite sheets — Phase 3
- Kitsu integration — Phase 3
