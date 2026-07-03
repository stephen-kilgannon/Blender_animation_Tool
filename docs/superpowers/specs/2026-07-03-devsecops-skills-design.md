# DevSecOps Skills System — Design Spec
**Date:** 2026-07-03
**Status:** Approved for implementation (updated after manual + pipeline research)

---

## Goal

Create 9 invocable skills at `C:\Users\Stephen\.claude\skills\` covering the full professional workflow needed to produce high-quality Grease Pencil characters for the DevSecOps animated series — artist principles, GP v3 technical knowledge, and pipeline development patterns. All knowledge is self-contained; heavy reference tables use inline sections within SKILL.md (no separate files needed at this scale).

---

## What the Blender 5.1 Manual Actually Covers

The bundled HTML manual (`manuals/blender_manual_html/blender_manual_v510_en.html`) documents:
- VFX effects system (FX_RIM, FX_GLOW, FX_BLUR, FX_SHADOW and 5 more)
- Layer blend modes (REGULAR, MULTIPLY, ADD, etc.)
- GP rendering in EEVEE/CYCLES
- Geometry Nodes for GP
- Dope Sheet for GP animation

**What the manual does NOT document:** The `show_stroke`/`show_fill` default-to-False behaviour, modifier enum names (`GREASE_PENCIL_THICKNESS`), per-stroke API access patterns, or stroke geometry conventions. This knowledge is in the reference `.blend` files — not the manual. Skills embed the production-derived knowledge.

---

## What Is Already in Code (Do Not Duplicate)

Skills reference these — they do not re-explain them:

| Already exists | Location |
|---|---|
| `bezier_oval(cx, cz, rx, rz, n=200)` | `pipeline/gp_utils.py` |
| `catmull_rom(ctrl_pts, subdivisions=12)` | `pipeline/gp_utils.py` |
| `add_curve_stroke(frame, pts, mat_idx, base_radius, taper, cyclic)` | `pipeline/gp_utils.py` |
| `make_gp_material(name, fill_color, stroke_color, show_stroke, show_fill)` | `pipeline/gp_utils.py` |
| `StrokeSpec` dataclass + `GpAdapter.apply()` | `pipeline/stroke_spec.py` |
| 22 costume draw functions | `pipeline/costume_pieces.py` |
| `anatomy_profiles.resolve_anatomy()` | `pipeline/anatomy_profiles.py` |
| 5 canonical LAYERS definition | `pipeline/gen_humanoid_template.py` |

---

## Skill Inventory

**Location:** `C:\Users\Stephen\.claude\skills\<skill-name>\SKILL.md`

### Tier 1 — Artist

| Skill | Triggers |
|---|---|
| `gp-visual-score` | Scoring renders — 0-10 checklist, pass thresholds, fail→fix routing |
| `gp-character-design` | Proportions, silhouette, build types, face presets, expression grids, hair styles, personality through posture |
| `gp-line-quality` | Per-layer stroke conventions — taper values, cyclic rules, base_radius ranges, shadow/highlight patterns |

### Tier 2 — Technical

| Skill | Triggers |
|---|---|
| `gp-material-setup` | Any fill/material/render issue — GP v3 flag gotchas, material table, layer architecture, FX thresholds |
| `gp-stroke-geometry` | Writing or debugging stroke generators — point count targets, taper formula, cyclic rules, body shadow regions |
| `blender-mcp-iteration` | Any live Blender session — startup, inspection, reload, visual confirmation |

### Tier 3 — Pipeline

| Skill | Triggers |
|---|---|
| `gp-character-build` | **Entry point for all character work** — orchestrates Tier 1 + 2 |
| `character-registry` | Adding or modifying characters — JSON schema, parameters, conventions |
| `pipeline-testing` | Writing or fixing pipeline Python — bpy mock pattern, test scope |

---

## Skill Interactions

```
User starts character work
        ↓
  gp-character-build  ←── always the entry point
        ↓
  [Step 0: read spec + view refs]
        ↓
  [Step 1: fast rebuild]
        ↓
  [Step 2: render 12-image evidence set]
        ↓
  gp-visual-score  ←── called every iteration
     ↙       ↘
FAIL          PASS
  ↓               ↓
  Route by failure type:        Final .blend check → commit
  • Material/fill wrong   → gp-material-setup
  • Geometry/smoothness   → gp-stroke-geometry
  • Proportions/silhouette → gp-character-design
  • Line taper/weight     → gp-line-quality
  • Live MCP inspection   → blender-mcp-iteration
  • New character         → character-registry
  • Pipeline code         → pipeline-testing
```

---

## Skill Content Specifications

### `gp-visual-score`

- Scoring protocol: view all 12 evidence images in `renders/<name>/`, score 0–10 per criterion
- Pass thresholds: silhouette/turnaround/emotion avg ≥ 7.0; technical avg ≥ 8.0
- Criteria per category:
  - **Silhouette**: readability, shape language, distinctiveness
  - **Turnaround**: proportions, line weight, color blocking, composition
  - **Emotions**: expression clarity, pose support, emotional range
  - **Technical**: stroke quality, artifacts, intersections, material behavior
- Reference comparison: always compare against `characters/<name>/*.jpeg` at every pass
- Fail→fix decision table:

| Score fails | Symptom | Fix |
|---|---|---|
| Silhouette < 7 | Boxy, unreadable at thumbnail | Increase `head_count` +0.25–0.5 or change `build` |
| Silhouette < 7 | Generic, not distinctive | Switch `build` variant (lean/athletic/stocky) |
| Turnaround < 7 | Wrong proportions | Adjust `head_count` ±0.25 increments |
| Turnaround < 7 | Equipment missing | Check `accessories` array in registry |
| Emotions < 7 | Expressions unclear | Remove face-covering accessories; check emotion rig |
| Technical < 8 | Fills not rendering | → `gp-material-setup` (show_fill flag) |
| Technical < 8 | Polygon edges visible | → `gp-stroke-geometry` (point count too low) |
| Technical < 8 | Lines too uniform, no taper | → `gp-line-quality` (taper=0 on outline layer) |

---

### `gp-character-design`

**Head count system** — humanoids range 6.2–7.2 heads:
- < 6.5 reads grounded/sturdy (Neil: 6.5 for hoodie+anxious energy)
- 6.5–6.8 reads proportional/professional (Sasha: 6.8, Lynx: 6.7, Auditor: 6.6, Enforcer: 6.8)
- > 6.8 reads tall/confident (Trevor: 7.0 for broad-shouldered field technician)
- Steve and Cryptolocker are non-humanoid — separate generators

**Three build archetypes:**
- `lean`: narrow shoulders, elongated limbs, visual tension
- `athletic`: squared shoulders, defined waist, practical confidence (Trevor default)
- `stocky`: wide torso, shorter limbs, imposing mass (Enforcer)

**Silhouette rule:** readable at thumbnail size; each crew member is instantly distinguishable:
- Sasha: sharp blazer + upright posture
- Trevor: wide-open motorcycle jacket + hip pouch = T-shape
- Lynx: slim hoodie + wallet chain = precise vertical
- Neil: oversized hoodie + forward-lean = cautious C-curve
- Steve: CRT head + server torso + single wheel = unique tri-stack

**Color palette:**
- Crew cyan family: `#00FFFF` for accent glow; suits/outfits in muted supporting colors
- Corp magenta family: `#FF00FF` range for accents; suits in dark supporting colors
- All fills flat — no gradients except sky backgrounds
- Glow threshold 0.34 in linear RGB: cyan (`#00FFFF` ≈ 0.8 linear) and magenta (≈ 0.7) trigger glow; skin and suit colors (0.04–0.4 linear) do not

**Face preset table** (`face.preset` field in registry):

| Preset | head_rx/rz | eye_x_offset | jaw_taper | brow_arch | Characters |
|---|---|---|---|---|---|
| `oval_sharp` | 0.80/1.00 | ±0.22 | 0.68 | 1.1 | Sasha |
| `square_jaw` | 0.90/1.00 | ±0.24 | 0.85 | 0.9 | Trevor |
| `round_soft` | 0.88/0.95 | ±0.20 | 0.75 | 0.8 | Neil |
| `angular_lean` | 0.75/1.00 | ±0.21 | 0.62 | 1.2 | Lynx |
| `narrow_aged` | 0.72/1.00 | ±0.19 | 0.70 | 0.7 | Auditor, Syndicate |
| `blank_visor` | 0.88/1.00 | — | 1.00 | — | Enforcer (no face features) |

**Expression grid — 6 emotions (frames 61–66):**

Brow drives 60% of emotion read; mouth drives 40%.

| Emotion | Frame | Brow | Mouth key | Notes |
|---|---|---|---|---|
| Neutral | 61 | level | `closed` | baseline |
| Angry | 62 | inner down, outer level | `grimace` | inner corner drops |
| Stressed | 63 | inner up, outer down | `open_o` | inverted V arch |
| Happy | 64 | slight arch | `smile` | corners up |
| Focused | 65 | flat, set low | `closed` | compressed, purposeful |
| Defeated | 66 | outer down | `frown` | inner up, outer drops |

**Mouth shape table** (catmull_rom ctrl points relative to mouth_center):

| Key | Shape |
|---|---|
| `parted` | Cupid's bow upper; relaxed lower; 3mm gap |
| `grimace` | Flat/compressed both lips; no gap |
| `open_o` | Rounded open; lower lip fuller |
| `smile` | Upturned corners; fuller lower |
| `closed` | Neutral bow; lips touching |
| `frown` | Downturned corners; lower lip pulled in |

**Hair styles** (6 types, all emit to `color` + `face` layers):

| Style | Characters | Front | Internal strokes |
|---|---|---|---|
| `bob` | Sasha | Chin-length oval, slightly wider than head | 3 direction strokes, slight taper |
| `tousled` | Trevor, Neil | Jagged catmull_rom, 6 outward spikes | 5 wild internal strokes |
| `undercut` | Lynx | Short flat crown, faded sides | 2 crown strokes |
| `visor` | Enforcer | No hair strokes | — |
| `none` | Auditor | 2 fringe strokes at temples only | — |
| `styled` | Syndicate | Swept back, elongated | 3 smooth direction strokes |

Each style: `color` layer — main fill `GP.Hair` ~150 pts + highlight sub-shape `GP.Hair.Hi` ~48 pts upper-left; `face` layer — internal strokes `GP.Detail`, 3–5 × ~24 pts, `taper=0.8`.

**Personality through posture (register in turnaround poses):**
- Sasha: straight spine, weight balanced, occupies space with authority
- Trevor: slight backward lean, relaxed arms — "I've seen worse"
- Lynx: weight forward, arms close — coiled precision
- Neil: shoulders slightly hunched, weight forward — perpetual low-grade alertness
- Steve: perfectly rigid, mechanical — no organic lean at all

---

### `gp-line-quality`

**The one rule that matters most:** outline strokes taper to `radius = 0` at both tips. This single characteristic separates organic hand-drawn line art from pipeline placeholders. Confirmed in all 7 reference `.blend` files.

**Per-layer stroke conventions** (exact values from production reference):

| Layer | taper | cyclic | base_radius | Material type |
|---|---|---|---|---|
| `color` (fills) | 0.0 | True | 0.005–0.01 | show_fill only; stroke invisible under fill |
| `shadow` | 0.0 | True | 0.005 | semi-transparent dark fill; open edge shapes use cyclic=False |
| `line` (outlines) | 1.0 | False | 0.003–0.006 | show_stroke only |
| `face` (detail) | 0.7–0.9 | False | 0.001–0.004 | show_stroke only; finer than body lines |
| `fx` (highlights) | 0.7 | False | 0.003 | show_fill bright material; open strokes along lit edge |

**Shadow compositing:** semi-transparent dark material alpha=0.25–0.4, REGULAR blend mode. This darkens covered region without blend mode complexity. Never MULTIPLY — no production file uses MULTIPLY.

**Rim highlight technique:** separate `fx` layer, bright `GP.*.Light` material, open non-cyclic stroke tracing the lit edge of each body part silhouette. Matches `rim_robot` layer in Pineapple sc_02.

**FX shadow alternative:** `FX_SHADOW` effect on the GP object (documented in manual under visual_effects/shadow.html) — useful for drop shadows on the whole character, not per-body-part cel shading.

---

### `gp-material-setup`

**Critical gotcha:** `mat.grease_pencil.show_stroke` and `show_fill` default to `False` in GP v3. If not set explicitly, nothing renders. This is the single highest-impact fix.

**Correct `make_gp_material()` signature:**
```python
make_gp_material(name, fill_color=None, stroke_color=(0,0,0,1),
                 show_stroke=True, show_fill=True)
```
Both flags must be passed explicitly. Never rely on defaults.

**Never set `mat.use_nodes = False`** — breaks color rendering. Remove from any existing code.

**`stroke.fill_color` must be `(0,0,0,0)` on all strokes.** Material `fill_color` is authoritative. The old `propagate_fill_colors()` workaround is removed.

**Complete material table** (all characters share this set):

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

Color arithmetic: shadow = `darken(base, 0.55)` (multiply RGB channels); highlight = `lighten(base, 1.35)` (multiply, clamped at 1.0). Both in `gp_utils.py`.

**5 canonical layers (bottom → top):**
```python
LAYERS = [
    ("color",  "REGULAR", 1.0),  # base fill shapes
    ("shadow", "REGULAR", 1.0),  # semi-transparent dark overlays
    ("line",   "REGULAR", 1.0),  # outlines + internal detail
    ("face",   "REGULAR", 1.0),  # eyes/brows/nose/mouth
    ("fx",     "REGULAR", 1.0),  # rim highlight fills
]
```
All REGULAR. No MULTIPLY. Confirmed across all 7 production reference files.

**Frame numbering:**
- Front: 1 | Side: 10 | Quarter: 20 | Field offset: +30
- Emotions (face layer only): 61 (Neutral) → 66 (Defeated)

**Shader effects** (added after assembly in `assemble_characters.py`):
```python
# Glow — triggers only on cyan/magenta accents (linear ≈ 0.7–0.8), not skin/suit (0.04–0.4)
glow.mode = 'LUMINANCE'
glow.threshold = 0.34
glow.size = (40, 0)
glow.samples = 16
glow.opacity = 0.6

# Rim — subtle warm edge light
rim.mode = 'ADD'
rim.rim_color = (0.15, 0.12, 0.10)
rim.offset = (5, 7)
```

**Thickness modifier** (added after assembly):
```python
gp_obj.modifiers.new("Thickness", type='GREASE_PENCIL_THICKNESS')
```
Base stroke radii stay small (0.001–0.005 world-space); modifier provides global scale handle without touching geometry.

Source: `pineapple/sc_01.blend` (robot), `cutout-rig-pepe.blend` (Pepe), `anim-hero-p13.blend` (Hero), `anim-grease_pencil_basics_tutorial.blend`.

---

### `gp-stroke-geometry`

**Point count targets** (calibrated against Pepe, Pineapple robot, tutorial):

| Shape | Current | Target | Method |
|---|---|---|---|
| Head oval | 16 | 200 | `bezier_oval(n=200)` |
| Ear | 8 | 64 | `bezier_oval` half |
| Torso | 8–12 | 300 | `catmull_rom(~8 ctrl, subdiv=12)` |
| Arm / forearm | 4–8 | 150 | `catmull_rom` |
| Hand | 4 | 48 | `bezier_oval` |
| Leg / shin | 4–8 | 150 | `catmull_rom` |
| Shoe | 4–8 | 64 | `catmull_rom` |
| Hair silhouette | 18 | 150 | `catmull_rom(6 spike ctrl pts)` |
| Hair highlight sub-shape | — | 48 | `bezier_oval` |
| Shadow per body region | 4–9 | 100 | sub-region of body shape |
| Costume fill (jacket, per half) | 7 | 100 | `catmull_rom` |
| Costume fill (shirt, trousers) | 7 | 80 | `catmull_rom` |
| Detail line stroke | 2–4 | 24–40 | `catmull_rom` |
| Main silhouette outline | 4–8 | 100 | `catmull_rom` |

**Taper formula** (implemented in `add_curve_stroke()` in `gp_utils.py`):
```python
t = i / max(n - 1, 1)
envelope = 4 * t * (1 - t)          # bell curve: 0 → 1 → 0
pt.radius = base_radius * (1 - taper + taper * envelope)
```
`taper=1.0` → full bell curve (radius 0 at both tips). `taper=0.0` → uniform `base_radius`. `taper=0.7` → partial taper for fx/face strokes. `add_curve_stroke()` already implements this — call it correctly, don't re-implement.

**Cyclic rules:**
- `cyclic=True`: closed fill shapes (`color` and `shadow` layers)
- `cyclic=False`: all outlines, hair internal strokes, fx highlights

**Body shadow regions** (light from upper-left, 10 o'clock):

| Region | Material | Target pts | Coverage |
|---|---|---|---|
| Neck right | `GP.Skin.Shadow` | 32 | Right ~40% of neck |
| Torso right | `GP.Suit.Shadow` | 100 | Right ~35% + inside arm gap |
| Right arm inner | `GP.Skin.Shadow` | 64 | Inner/right face |
| Left arm inner | `GP.Skin.Shadow` | 64 | Inner face |
| Leg inner thighs | `GP.Suit.Shadow` | 80 | Between legs + right side |

Shadow shapes are sub-regions of body fill shapes — right/inner portion of each bezier_oval or catmull_rom shape, closed with a vertical edge line.

**Face feature point counts:**

| Feature | Layer | Material | ~pts | Notes |
|---|---|---|---|---|
| Eye white (×2) | face | GP.Eye.White | 80 | `catmull_rom` almond |
| Iris (×2) | face | GP.Eye.Iris | 48 | `bezier_oval` 55% eye_rx |
| Pupil (×2) | face | GP.Eye.Pupil | 24 | `bezier_oval` 30% eye_rx |
| Upper eyelid (×2) | face | GP.Outline | 28 | taper=0.8, base_radius=0.002 |
| Lower lash (×2) | face | GP.Detail | 14 | taper=0.9, base_radius=0.001 |
| Eyebrow (×2) | face | GP.Outline | 24 | taper=0.7, base_radius=0.004 |
| Nose bridge shadow | face | GP.Skin.Shadow | 20 | narrow fill |
| Nostril hints (×2) | face | GP.Detail | 12 | taper=0.9, base_radius=0.0015 |
| Upper lip | face | GP.Outline | 28 | Cupid's bow catmull_rom |
| Lower lip | face | GP.Outline | 22 | fuller curve |
| Cheek/jaw shadow | shadow | GP.Skin.Shadow | 40 | right ~30% of face oval |
| Chin shadow | shadow | GP.Skin.Shadow | 20 | under jaw |

---

### `blender-mcp-iteration`

- Startup: Blender → N panel → MCP tab → Start MCP Server (localhost:9876)
- Use `mcp__blender__execute_blender_code` for all inspection and modification
- GP inspection pattern:
  ```python
  gp = bpy.data.grease_pencils['CharacterName']
  for layer in gp.layers:
      print(layer.name, layer.blend_mode)
      for frame in layer.frames:
          for stroke in frame.strokes:
              pts = stroke.points
              print(f"  pts={len(pts)} cyclic={stroke.use_cyclic} r0={pts[0].radius:.4f}")
  ```
- Material inspection:
  ```python
  for mat in bpy.data.materials:
      if mat.grease_pencil:
          gp = mat.grease_pencil
          print(mat.name, gp.show_stroke, gp.show_fill, gp.fill_color[:])
  ```
- Mode management: set `bpy.context.view_layer.objects.active = obj` + `bpy.ops.object.mode_set(mode='OBJECT')` before material work
- Reload updated Python without Blender restart: `importlib.reload(module)` inside `execute_blender_code`
- Visual confirmation: `mcp__blender__render_viewport_to_path` after every change — don't guess, confirm visually
- Operators (`bpy.ops`) for standard actions; data API (`bpy.data`) for precise control or to avoid side effects
- Shader effect inspection: `for fx in obj.shader_effects: print(fx.name, fx.type, fx.threshold if hasattr(fx,'threshold') else '')`

---

### `gp-character-build`

The orchestrator. Always the entry point for character work.

- **Step 0** — Understand target:
  - Read `characters/<name>/character_spec.md` — note head_count, build, palette, costume variant, face preset, hair style
  - View all reference JPEGs (front/side/back/silhouette/expressions)
  - Watch MP4 if present (movement personality)
- **Step 1** — Fast rebuild:
  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character <name>
  ```
- **Step 2** — Render evidence set:
  ```powershell
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character <name>
  ```
  Produces 12 images in `renders/<name>/`
- **Step 3** — Score: invoke `gp-visual-score` on all 12; record scores per category
- **Step 4** — Route by failure (see `gp-visual-score` fail→fix table):
  - Technical artifacts / fills not showing → invoke `gp-material-setup`
  - Stroke edges visible / geometry coarse → invoke `gp-stroke-geometry`
  - Proportions off / silhouette wrong → invoke `gp-character-design` + adjust `head_count`/`build` in registry
  - Lines uniform, no taper → invoke `gp-line-quality`
  - Need live inspection → invoke `blender-mcp-iteration`
- **Step 5** — Update `registry/characters.json`, return to Step 1
- **Step 6** — When all pass: open `.blend` in Blender GUI, confirm visually, commit + update CHANGELOG.md

**Note for Phase 3:** The current 5-layer architecture is correct for Phase 2 static renders. Cutout animation (Phase 3) requires one GP layer per animatable body part (head, body, armL/R, earL/R, eyeL/R, pupilL/R, eyelidL/R, mouth, nose) each parented to an armature bone. This is a separate architecture pass — do not conflate with Phase 2 character work.

---

### `character-registry`

**JSON entry schema** (all fields):
```json
{
  "name": "trevor",
  "faction": "crew",
  "head_count": 7.0,
  "build": "athletic",
  "colors": {
    "primary":   "#181C14",
    "secondary": "#4A5575",
    "accent":    "#00FFFF",
    "skin":      "#B8926A"
  },
  "face": {
    "preset": "square_jaw",
    "eye_color": "#7A9080"
  },
  "hair": "tousled",
  "accessories": ["leather_jacket", "cargo_trousers", "combat_boots", "hip_pouch"]
}
```

**Parameter semantics:**
- `head_count`: 6.2–7.2 for humanoids (Trevor=7.0, Sasha=6.8, Lynx=6.7, Neil=6.5)
- `build`: `lean` / `athletic` / `stocky`
- `colors.primary`: main garment / largest color block
- `colors.accent`: faction color — crew `#00FFFF`, corp `#FF00FF`; used on glowing devices/accents only
- `face.eye_color`: crew default `#7A9080`, corp default `#4A4A4A`
- `accessories`: array of draw-function names in `costume_pieces.py` — zero Python changes for new combinations

**Adding a character:** JSON entry only, no Python changes needed.

**Required minimum fields:** `name`, `faction`, `head_count`, `build`, `colors` (primary, secondary, accent, skin), `face.preset`.

**Crew vs corp conventions:**
- Crew: readable individuality, cyan accent, distinct silhouette per member
- Corp: archetype legibility, magenta accent, silhouette reflects role (Enforcer=imposing, Auditor=bureaucratic, Cryptolocker=massive, Syndicate=sleek)

**Costume variant prefix:** `office_*` / `field_*` — same body geometry, different `accessories` list per variant.

---

### `pipeline-testing`

- **Venv rule:** always `.venv\Scripts\python.exe -m pytest tests/ -v`; system Python lacks `fake-bpy-module`; from a worktree use `../../.venv/Scripts/python.exe`
- **The bpy boundary:** pure Python logic tested directly; bpy-dependent code patched via `with patch("pipeline.module.bpy")`
- **Conftest fixtures:** `tests/conftest.py` provides the mock bpy hierarchy — import from there, don't build your own mocks
- **What to test:** parameter calculations, registry loading, shot expansion, stroke geometry math (bezier_oval, catmull_rom point counts), color validation logic, StrokeSpec layer routing
- **What NOT to test:** bpy internals, Blender operator side effects, render output pixel values
- **New script rule:** separate pure-Python core from bpy calls — pure logic in a function that takes plain data, bpy wrapper calls it with Blender objects; tests only reach the pure function
- **Test file naming:** `tests/test_<module_name>.py` matching the pipeline module (e.g. `tests/test_gp_utils.py` for `pipeline/gp_utils.py`)
- **Expected test count:** 621 baseline — all must pass before and after any change

---

## What Replaces What

| Existing | Replaced by | Action |
|---|---|---|
| `docs/workflows/character_build_workflow.md` | `gp-character-build` | Keep as human-readable reference; skill is authoritative |
| Visual checklist in `CLAUDE.md` | `gp-visual-score` | Prune CLAUDE.md checklist to one-liner pointer to skill |
| GP knowledge in 2026-06-14 design spec | Tier 2 skills | Design spec remains historical record |

Existing docs are not deleted until skills are verified working in at least one character session.

---

## Deployment

```
C:\Users\Stephen\.claude\skills\
  gp-visual-score\SKILL.md
  gp-character-design\SKILL.md
  gp-line-quality\SKILL.md
  gp-material-setup\SKILL.md
  gp-stroke-geometry\SKILL.md
  blender-mcp-iteration\SKILL.md
  gp-character-build\SKILL.md
  character-registry\SKILL.md
  pipeline-testing\SKILL.md
```

Runtime: superpowers 6.1.1 (updated 2026-07-03). No plugin changes needed.

---

## Build Order

1. All Tier 1 + Tier 2 + `character-registry` + `pipeline-testing` in parallel (no cross-references)
2. `gp-character-build` last (orchestrator references all by name)

---

## Source Material

All embedded knowledge derived from:
- `manuals/examples/` — 7 reference `.blend` files inspected via MCP
- `docs/superpowers/specs/2026-06-14-gp-quality-overhaul-design.md` — full GP v3 API findings + production values
- `characters/*/character_spec.md` — character design targets
- `pipeline/gp_utils.py`, `stroke_spec.py`, `costume_pieces.py`, `gen_humanoid_template.py` — existing code baseline
- Blender 5.1 HTML manual — VFX effects documentation
