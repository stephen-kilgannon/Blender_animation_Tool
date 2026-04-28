# Sasha Character Generation V2 — Design Spec

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the current rectangle-based Sasha generator with a fully procedural, reference-driven character that produces an organic body, simplified face, and two costume variants (office + field) in a single `.blend` file with frame-based variant switching.

**Scope:** Sasha only. Other characters are unaffected unless explicitly noted.

**References:** All stroke geometry must be derived from the following available source images:
- `characters/sasha/office_turnaround.jpeg` — office costume proportions and detail
- `characters/sasha/office_silhouette.jpeg` — office silhouette shape language
- `characters/sasha/field_turnaround.jpeg` — field costume proportions and detail
- `characters/sasha/field_equipment.jpeg` — field equipment closeup
- `characters/sasha/expressions.jpeg` — facial expression range
- `characters/sasha/wardrobe_variants.jpeg` — full variant overview

---

## Guiding Principles

These principles govern all implementation decisions in this spec:

1. **Isolate Sasha from the shared template.** Use `gen_sasha_body.py` (new file) rather than rewriting `gen_humanoid_template.py`. This protects the other 8 characters from any changes, allows free experimentation, and lets us generalise the approach later once it's validated on Sasha.

2. **Start simple, iterate visually.** Do not aim for a perfect reference match in the first pass. Use 4–6 control points per curved segment rather than trying to perfectly trace the reference art. Run the visual quality loop after each build and adjust from real renders — not from code inspection alone.

3. **Build body before costume.** Generate the body with visible debug landmark markers first. Render it and verify proportions against the reference before writing a single costume stroke. Building body and costume simultaneously creates misalignment risk that is hard to debug.

4. **Face placement requires iteration.** The percentages given for eye/nose/mouth placement are starting points, not final values. Plan for 2–3 rebuild cycles comparing renders against `expressions.jpeg` before the face reads correctly.

5. **Phased implementation.** Phase A = body + landmarks + face. Phase B = costume pieces. Phase C = assembly + render. Do not start Phase B until Phase A passes visual review.

---

## Architecture

Three separated concerns, each with its own file:

1. **Body + face** — `pipeline/gen_sasha_body.py` (new — Sasha-specific)
2. **Costume pieces** — `pipeline/gen_costume_library.py` (new)
3. **Assembly + variant frames** — `pipeline/assemble_characters.py` (updated)

`gen_humanoid_template.py` is **not changed**. The other 8 humanoid characters continue using it unmodified.

The render and validation pipeline handles both variants automatically once assembly is complete.

---

## Phase A: Body & Face — `gen_sasha_body.py`

### Landmark System

The entire body is built from named anatomical landmark coordinates computed from `head_count` (6.8 for Sasha). All costume pieces and face features are positioned relative to these landmarks — not hardcoded positions.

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

**Debug landmark pass:** Before building the full body, the script writes a `landmarks` layer with a small cross stroke at each landmark position. This layer is hidden before final save but can be toggled visible in Blender to verify proportions are correct before moving to costume work.

### Body Layers

| Layer | Contents | Line weight |
|-------|----------|-------------|
| `body_outline` | Full silhouette — head oval, neck, torso contour (shoulder→waist→hip), legs, arms | 2.5pt |
| `body_detail` | Internal lines — centre torso, arm seam, leg seam | 1.0pt |
| `face` | Simplified face features (see below) | 1.0pt |
| `hair` | Power bob strokes (see below) | 1.5pt |
| `landmarks` | Debug crosses at each landmark (hidden before save) | 0.5pt |

### Body Outline Construction

The body contour is a single closed polyline approximating organic curves. Use **4–6 points per curved segment** in the first pass (shoulder arc, waist taper, hip flare). Increase point count only if the visual quality loop shows the curves reading as faceted.

Female athletic proportions per `character_spec.md`:
- Shoulders: ~1.5× head width
- Waist: ~0.85× head width (visible taper inward)
- Hips: ~1.1× head width (slight outward flare)
- Legs: tapered from hip to ankle
- Arms: tapered from shoulder to wrist

The body contour is NOT a series of separate rectangles. It is one continuous closed stroke with organic transitions between body segments.

### Simplified Face

Positioned relative to `head_top` and `chin` landmarks. All strokes on the `face` layer. These positions are starting points — expect to adjust after comparing renders against `expressions.jpeg`.

| Feature | Stroke type | Starting position |
|---------|-------------|-------------------|
| Eyes | Two short thick strokes (radius ~0.04) | 40% down from `head_top`, spaced 0.3 head widths apart |
| Eyebrows | Two short arc strokes above eyes | ~10% above eye position, slight upward angle outward |
| Nose | Small inverted-V polyline (3 points) | 60% down from `head_top` |
| Mouth | Single curved arc stroke (4 points) | 75% down from `head_top` |

The `face` layer is written to frame 1. The existing `emotion_frames.py` system copies and offsets these strokes to generate all 6 emotion keyframes — no changes needed to `emotion_frames.py`.

### Power Bob Hair

The power bob is a set of layered arc strokes wrapping the head oval — not a single blob. Strokes follow `office_turnaround.jpeg`: volume at the sides, slight inward curve at the ends, fringe across the forehead.

Starting stroke count: 6 strokes (fringe, left-side volume, right-side volume, left under-layer, right under-layer, nape curve). Adjust count based on visual quality loop results.

---

## Phase B: Costume Library — `gen_costume_library.py`

**Only begin Phase B after Phase A passes visual review (body silhouette reads as organic human figure, ≥ 7.0).**

**Output:** `library/costume_library.blend`

Each costume piece is a standalone GP object positioned at the origin. The assembler translates it to align with the body's landmark coordinates after appending. Each piece carries its own GP materials; colours that correspond to registry keys are overridden at assembly time.

### Office Variant Pieces

All geometry derived from `office_turnaround.jpeg` and `office_silhouette.jpeg`.

| Object name | Contents | Key geometry notes |
|-------------|----------|--------------------|
| `costume.office_blazer` | Blazer body + lapels | Single notch lapel angle from reference front view; two button strokes |
| `costume.office_shirt_detail` | Collar points + cuffs | Collar sits above blazer neckline; cuffs at wrist |
| `costume.office_trousers` | Straight-leg outline + centre crease stroke | Tapers slightly from hip to ankle |
| `costume.office_shoes` | Block-heeled shoe silhouette + sole edge stroke | Practical heel height per reference |
| `costume.office_lapel_pin` | Small filled circle | Cyan glow material; left lapel |
| `costume.office_tablet` | Thin rectangle + cyan glow edge stroke | 45-degree angle, right hand |

### Field Variant Pieces

All geometry derived from `field_turnaround.jpeg` and `field_equipment.jpeg`.

| Object name | Contents | Key geometry notes |
|-------------|----------|--------------------|
| `costume.field_shirt` | Shirt collar, torso, full sleeves, cuffs | Collar visible above vest neckline |
| `costume.field_vest` | Vest body + shoulder straps + pouch rectangles | 4 chest pouches; shoulder straps; cable loop on right shoulder |
| `costume.field_trousers` | Cargo pants outline + side pocket strokes | Wider leg than office; two pocket rectangles per leg |
| `costume.field_shoes` | Shorter block-heeled silhouette | Lower heel than office variant |
| `costume.field_belt` | Belt strap + badge holder + device pouch strokes | Badge left hip; device right hip |

---

## Phase C: Assembly & Render

### Assembler Changes — `assemble_characters.py`

Gains `build_costume_variants(char_name, cfg, scene, gp_obj, library_dir)`:

```
for each variant in cfg["costumes"]:
    set scene frame to variant["frame"]
    for each piece_name in variant["pieces"]:
        append costume.<piece_name> from costume_library.blend
        translate piece origin to its anchor landmark:
            blazer/shirt/vest/trousers → neck_bottom
            shoes                      → ankle_left / ankle_right
            lapel_pin                  → shoulder_left (offset inward)
            tablet/belt                → waist landmark
        apply color overrides from cfg["colors"]
```

Characters without a `costumes` block skip this function — their path is unchanged.

Body is assembled first. Costume pieces appended second. Emotion frames written last (face layer only, independent of costume variant).

### Registry Update — `characters/characters_registry.json`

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
      "pieces": ["office_blazer", "office_shirt_detail", "office_trousers", "office_shoes", "office_lapel_pin", "office_tablet"]
    },
    "field": {
      "frame": 20,
      "pieces": ["field_shirt", "field_vest", "field_trousers", "field_shoes", "field_belt"]
    }
  }
}
```

Changes from current: `head_count` 5.5 → 6.8, `suit` colour `#2C2C2C` → `#003366`, `accessories` cleared, `costumes` block added.

### Render Pipeline Changes — `render_batch.py`

| Frame | Pass | Output |
|-------|------|--------|
| 1 (office) | Turnaround | `turnaround_office_front/side/quarter.png` |
| 1 (office) | Silhouette | `silhouette_office_front/side/quarter.png` |
| 20 (field) | Turnaround | `turnaround_field_front/side/quarter.png` |
| 20 (field) | Silhouette | `silhouette_field_front/side/quarter.png` |
| per emotion | Front | `emotion_neutral/angry/stressed/happy/focused/defeated.png` |

Characters without a `costumes` block render exactly as before.

---

## File Change Summary

| File | Status | Notes |
|------|--------|-------|
| `pipeline/gen_sasha_body.py` | **New** | Sasha-specific body, landmark system, face |
| `pipeline/gen_costume_library.py` | **New** | All costume piece GP objects |
| `pipeline/gen_hair_library.py` | Updated | Power bob — layered arc strokes |
| `pipeline/assemble_characters.py` | Updated | `build_costume_variants()`, frame-based assembly |
| `pipeline/render_batch.py` | Updated | Variant-aware render passes |
| `pipeline/build_all.py` | Updated | Add sasha body + costume library steps |
| `characters/characters_registry.json` | Updated | Sasha costumes block, corrected head_count |
| `pipeline/gen_humanoid_template.py` | **Unchanged** | Other 8 characters unaffected |
| `library/costume_library.blend` | New (generated) | Output of gen_costume_library.py |

---

## Quality Gates

Output is reviewed against references using `docs/workflows/character_build_workflow.md`.

**Phase A gate (body only — must pass before Phase B begins):**
- Body silhouette reads as organic human figure, not rectangles
- Proportions visually approximate `office_turnaround.jpeg` and `office_silhouette.jpeg`
- Landmark debug layer shows correct anchor positions

**Final gates:**
- Silhouettes (office + field): avg ≥ 7.0
- Turnarounds (office + field): avg ≥ 7.0
- Emotions: avg ≥ 7.0
- Technical: avg ≥ 8.0
- Office and field variants must read as visually distinct silhouettes

---

## Out of Scope

- Face detail upgrade (irises, lip definition, nose bridge) — future spec
- Other characters (trevor, neil, lynx, steve, enforcer, cryptolocker, syndicate, auditor) — untouched
- Animation loops, walk cycles, sprite sheets — Phase 3
- Kitsu integration — Phase 3
- Missing reference images (office_equipment.jpeg, field_silhouette.jpeg) — not required for this spec
