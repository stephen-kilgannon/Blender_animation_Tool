# DevSecOps Skills System — Design Spec
**Date:** 2026-07-03
**Status:** Approved for implementation

---

## Goal

Create 9 invocable skills at `C:\Users\Stephen\.claude\skills\` covering the full professional workflow needed to produce high-quality Grease Pencil characters for the DevSecOps animated series — artist principles, GP v3 technical knowledge, and pipeline development patterns. All knowledge is self-contained within each skill; heavy reference sections use supporting files within the skill directory.

---

## Skill Inventory

**Location:** `C:\Users\Stephen\.claude\skills\<skill-name>\SKILL.md`

### Tier 1 — Artist

| Skill | Triggers |
|---|---|
| `gp-visual-score` | Scoring renders — 0-10 checklist, pass thresholds, fail→fix routing |
| `gp-character-design` | Proportions, silhouette, build types, expression grids, personality through posture |
| `gp-line-quality` | Stroke taper, point density, cyclic rules, rim highlight, shadow technique |

### Tier 2 — Technical

| Skill | Triggers |
|---|---|
| `gp-material-setup` | Any fill/material/render issue — GP v3 flag gotchas, layer separation, FX |
| `gp-stroke-geometry` | Writing or debugging stroke generators — bezier, catmull-rom, density, taper |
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
  • Technical artifacts  → gp-material-setup
  • Fill/stroke wrong    → gp-stroke-geometry
  • Proportions off      → gp-character-design
  • Line quality poor    → gp-line-quality
  • Live MCP needed      → blender-mcp-iteration
  • New character        → character-registry
  • Pipeline code        → pipeline-testing
```

`gp-character-build` is the only skill you need to remember — it routes to specialists at each failure point.

---

## Skill Content Specifications

### `gp-visual-score`

- Scoring protocol: view all 12 evidence images (`renders/<name>/`), score 0–10 per criterion
- Pass thresholds: silhouette/turnaround/emotion avg ≥ 7.0; technical avg ≥ 8.0
- Criteria per category:
  - **Silhouette**: readability, shape language, distinctiveness
  - **Turnaround**: proportions, line weight, color blocking, composition
  - **Emotions**: expression clarity, pose support, emotional range
  - **Technical**: stroke quality, artifacts, intersections, material behavior
- Reference comparison: always compare against `characters/<name>/*.jpeg` at every pass
- Fail→fix decision table (maps failure mode to parameter/skill)

### `gp-character-design`

- Head count system: humanoids 6.2–7.2 heads; above 7.0 reads tall/elegant, below 6.5 reads grounded/sturdy
- Three build archetypes: lean (narrow shoulders, elongated limbs), athletic (squared shoulders, defined waist), stocky (wide torso, shorter limbs)
- Silhouette rule: readable at thumbnail size, instantly distinguishable from other crew members
- Color palette: crew = cyan/teal family (`#00B4D8` range), corp = magenta/red family; always flat, no gradients except sky
- Expression grid: 6 canonical emotions — neutral/angry/stressed/happy/focused/defeated; brow angle + mouth shape drive 80% of read
- Character personality signatures: Sasha (confident upright), Trevor (relaxed swagger), Lynx (precise tension), Neil (forward-lean paranoia), Steve (rigid mechanical)
- Costume variant rules: `office_*` vs `field_*` prefix — same body, different outfit, same palette family

### `gp-line-quality`

- Stroke types:
  - **Fill strokes**: cyclic, uniform radius ~0.005, 300–2200 pts, `stroke.use_cyclic = True`
  - **Outline strokes**: non-cyclic, tapered 0→peak→0, 10–127 pts for detail lines
  - **Shadow strokes**: non-cyclic, 1000–1500 pts, slight taper
- Taper rule: outlines taper to `radius = 0` at both tips — the single biggest quality differentiator from polyline placeholders
- Point density targets: head/torso 128–256 pts; limbs 64–128 pts; detail lines 10–30 pts; hair 30–80 pts per tuft
- Fill approach: `stroke.fill_color = (0,0,0,0)` — let the material `fill_color` render; never set fill per-stroke
- Rim highlight: separate layer, bright fill material, open non-cyclic stroke tracing the lit edge of the silhouette
- Shadow: semi-transparent dark fill material (alpha ≈ 0.054), REGULAR blend mode (not MULTIPLY), separate layer above fill layers
- Source: verified against `anim-hero-p13.blend`, `cutout-rig-pepe.blend`, `pineapple/sc_01.blend`

### `gp-material-setup`

- **Critical gotcha**: `mat.grease_pencil.show_stroke` and `show_fill` default to `False` in GP v3 — must be set explicitly or nothing renders
- Layer architecture (from pineapple robot + pepe rig):
  - `body_fill` layer: `show_fill=True, show_stroke=False`
  - Detail layers: per body part, same fill-only setup
  - `outline` layer: `show_stroke=True, show_fill=False`
- Never set `mat.use_nodes = False` — this breaks color rendering
- `stroke.fill_color` must always be `(0,0,0,0)` — material `fill_color` is authoritative
- Blend modes: REGULAR for all character layers; MULTIPLY only for specific compositing (rare)
- FX: `obj.shader_effects.new(type='FX_RIM')` for rim light; `FX_GLOW` for glow — placed on character object, not individual layers
- Shadow material: `fill_color ≈ (0.05, 0.05, 0.1, 0.054)`, `show_fill=True, show_stroke=False`, REGULAR blend
- Source: `pineapple/sc_01.blend` (robot), `cutout-rig-pepe.blend` (Pepe), `anim-hero-p13.blend` (Hero)

### `gp-stroke-geometry`

- Use `bezier_oval(cx, cy, rx, ry, n=64)` not `_oval(n=16)` — 16 pts produces visible polygon edges on camera
- `catmull_rom(points, tension=0.5)` for organic shapes (hair, cloth folds, irregular silhouettes)
- Radius taper: build per-point pressure array `[0.0, …ramp up… peak …ramp down… 0.0]`, assign to `stroke.points[i].pressure`
- Cyclic rule: `stroke.use_cyclic = True` for closed fill shapes; `False` for outlines and hair
- Minimum viable point counts (from production reference inspection):
  - Head oval: 64 pts; torso: 128 pts; arm: 64 pts; hand: 32 pts; foot: 32 pts; hair tuft: 48 pts
- Shadow shape: trace body fill shape with 10–15% inset, non-cyclic, slightly tapered
- Source: production range 309–2217 pts per shape across reference files

### `blender-mcp-iteration`

- Startup: Blender → N panel → MCP tab → Start MCP Server (localhost:9876)
- Use `mcp__blender__execute_blender_code` for all inspection and modification in a live session
- GP inspection pattern:
  ```python
  gp = bpy.data.grease_pencils['CharacterName']
  for layer in gp.layers:
      for frame in layer.frames:
          for stroke in frame.strokes:
              print(stroke.points[0].radius)
  ```
- Mode management: set `bpy.context.view_layer.objects.active = obj` + `bpy.ops.object.mode_set(mode='OBJECT')` before material work
- Reload updated Python without Blender restart: `importlib.reload(module)` inside `execute_blender_code`
- Visual confirmation: `mcp__blender__render_viewport_to_path` after every change — don't guess, confirm visually
- Operator vs data API: prefer `bpy.ops` for standard actions (handles context/defaults); use `bpy.data` for precise control or when avoiding side effects

### `gp-character-build`

The orchestrator. Always the entry point for character work.

- **Step 0** — Understand target: read `characters/<name>/character_spec.md`, view all reference JPEGs, note head count + build type + palette + costume variant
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
- **Step 3** — Score: invoke `gp-visual-score` on all 12
- **Step 4** — Route by failure:
  - Technical artifacts/fill wrong → `gp-material-setup`
  - Stroke geometry issues → `gp-stroke-geometry`
  - Silhouette/proportion off → `gp-character-design` + adjust `head_count`/`build` in registry
  - Line quality poor → `gp-line-quality`
  - Need live inspection → `blender-mcp-iteration`
- **Step 5** — Update `registry/characters.json`, return to Step 1
- **Step 6** — When all pass: open `.blend` in Blender GUI, confirm visually, commit

### `character-registry`

- Full JSON schema for a character entry with all fields, types, and valid ranges
- Parameter semantics: `head_count` (6.2–7.2 humanoid range), `build` (lean/athletic/stocky), `colors` (primary/secondary/accent/skin), `accessories` (array, name-matched to geometry generators)
- Adding a character: JSON entry only, zero Python changes required
- Required minimum fields vs optional fields
- Crew vs corp conventions: crew = readable individuality, cyan palette family; corp = archetype, magenta/red palette family
- Costume variant prefix rules: `office_*` / `field_*` — same body geometry, different costume layer set
- Example entries: reference Sasha (crew, office+field variants), Enforcer (corp, single variant)

### `pipeline-testing`

- Venv rule: always `.venv\Scripts\python.exe -m pytest tests/ -v`; system Python lacks `fake-bpy-module`
- The bpy boundary: pure Python logic tested directly; bpy-dependent code patched via `with patch("pipeline.module.bpy")`
- Conftest fixtures: `tests/conftest.py` provides mock bpy hierarchy — import from there, don't build your own
- What to test: parameter calculations, registry loading, shot expansion, stroke geometry math, color validation logic
- What NOT to test: bpy internals, Blender operator side effects, render output pixel values
- New pipeline script checklist: separate pure-Python core from bpy calls so tests can reach pure logic without mocking the world
- Test file naming: `tests/test_<module_name>.py` matching the pipeline module

---

## What Replaces What

| Existing | Replaced by | Action |
|---|---|---|
| `docs/workflows/character_build_workflow.md` | `gp-character-build` | Retire workflow doc (or keep as human-readable summary) |
| Visual checklist in `CLAUDE.md` | `gp-visual-score` | Prune CLAUDE.md to a one-liner pointer |
| GP knowledge in design specs | `gp-material-setup` + `gp-stroke-geometry` + `gp-line-quality` | Design specs remain as historical record |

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

1. Tier 1 + Tier 2 + `character-registry` + `pipeline-testing` (no cross-references — all independent)
2. `gp-character-build` last (orchestrator references all Tier 1 + 2 skills by name)

All 9 skills can be written in a single implementation pass using subagent-driven-development.

---

## Source Material

All embedded knowledge is derived from:
- `manuals/examples/` — 7 reference `.blend` files fully inspected via MCP
- `characters/*/character_spec.md` — character design targets
- `characters/*/front.jpeg` + `side.jpeg` + `back.jpeg` — visual reference
- `docs/superpowers/specs/2026-06-14-gp-quality-overhaul-design.md` — GP v3 API findings
- Blender 5.1 GP v3 Python API (`bpy.data.grease_pencils`, `mat.grease_pencil`, `obj.shader_effects`)
