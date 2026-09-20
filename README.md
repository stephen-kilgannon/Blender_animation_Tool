# DEVSECOPS: The Animated Series — Pipeline Toolkit

A Blender 5.1 Python extension that procedurally generates all assets for a 2D satirical sci-fi animated show. Every character, prop, and library file is built entirely from Python — no manual modelling required.

---

## What This Is

This project generates 9 Grease Pencil characters in Blender's 2D animation style, ready for rigging, animation, and compositing. The pipeline runs headlessly (no GUI needed) to produce `.blend` files you can then open and work with interactively.

**The 9 characters:**

| Name | Faction | Type |
|------|---------|------|
| Sasha | Crew | Humanoid |
| Trevor | Crew | Humanoid |
| Neil | Crew | Humanoid |
| Lynx | Crew | Humanoid |
| Steve | Crew | Bot |
| Enforcer | Corp | Humanoid |
| Cryptolocker | Corp | Bot |
| Syndicate | Corp | Humanoid |
| Auditor | Corp | Humanoid |

---

## Requirements

- **Blender 5.1** — [Download here](https://www.blender.org/download/)
- **Python 3.11+** — Used to run the build orchestrator (Blender 5.1 ships its own Python for scripts; this is for running `build_all.py` outside Blender)

---

## Step 1: Clone and set up

```bash
git clone <repo-url>
cd DevSecOps_2
```

No `pip install` needed — all third-party dependencies are bundled as `.whl` files inside the extension package.

---

## Step 2: Point the pipeline at your Blender installation

The build pipeline calls Blender headlessly. Set the `BLENDER_BIN` environment variable to your Blender 5.0 executable before running any pipeline command.

**Windows (Command Prompt):**
```bat
set BLENDER_BIN=C:\Program Files\Blender Foundation\Blender 5.1\blender.exe
```

**Windows (PowerShell):**
```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
```

**macOS / Linux:**
```bash
export BLENDER_BIN=/Applications/Blender.app/Contents/MacOS/Blender
```

If you skip this step, the pipeline will try to find `blender` on your `PATH`.

---

## Step 3: Build all characters

Run the build orchestrator from the project root. This generates every template library and all 9 character `.blend` files in sequence.

```bash
.venv\Scripts\python.exe pipeline/build_all.py
```

**What it does, in order:**

| Step | Script | Output |
|------|--------|--------|
| 1 | `gen_humanoid_template.py` | `library/humanoid_template.blend` |
| 2 | `gen_bot_template.py` | `library/bot_template.blend` |
| 3 | `gen_library.py` | `library/devsecops_library.blend` |
| 4 | `gen_hair_library.py` | `library/hair_library.blend` |
| 5 | `gen_props_library.py` | `library/props_library.blend` |
| 6 | `assemble_characters.py` | `characters/<name>/<name>.blend` × 9 |
| 7 | `render_batch.py` | `renders/<name>/` — PNG turnarounds |
| 8 | `validate_blend_colors.py` | `validation_blend/<name>_report.json` |
| 9 | `scene_builder.py` | `scenes/<shot_name>.blend` — assembled scenes |
| 10 | `render_scenes.py` | `output/<shot_name>/frame_####.png` — rendered frames |

The full build takes roughly **5–8 minutes** on a modern machine.

Once it finishes, you will have a `characters/` folder with one subdirectory per character, each containing a ready-to-open `.blend` file.

---

## Step 4: Open a character in Blender

Open any character's `.blend` file directly with Blender:

**Windows (PowerShell):**
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" "characters\sasha\sasha.blend"
```

**macOS:**
```bash
/Applications/Blender.app/Contents/MacOS/Blender "characters/sasha/sasha.blend"
```

Replace `sasha` with any character name: `trevor`, `neil`, `lynx`, `steve`, `enforcer`, `cryptolocker`, `syndicate`, `auditor`.

---

## Step 5: View the character correctly in the Blender viewport

When Blender first opens the file, the character may appear as flat black outlines. This is normal — Grease Pencil in Solid mode shows stroke geometry without fill colors. Do these four steps to see the full character:

| Shortcut | What it does |
|----------|-------------|
| **A** | Select all objects in the scene |
| **Numpad .** | Zoom the viewport to fit all selected objects |
| **Numpad 1** | Switch to front orthographic view |
| **Z**, then click **Material Preview** | Show Grease Pencil fill colors (suit, skin, hair, accents) |

The character will now show their full color scheme as defined in their registry file under `registry/characters/`.

---

## Mandatory quality feedback loop (for all build changes)

For any change that affects generated visuals (geometry, rigging, shading, camera, render output, animation), do not stop at script success alone.

1. Run the relevant build step and tests.
2. Open the generated `.blend` in Blender.
3. Do a zoomed-out pass (silhouette, readability, composition, color blocking).
4. Do a zoomed-in pass (stroke quality, overlaps/intersections, material behavior, artifacts).
5. Iterate: adjust code or generation parameters, rebuild, and re-open until quality is acceptable.

PowerShell launch reminder:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" "characters\sasha\sasha.blend"
```

A build change is complete only when both are true:

- The pipeline works functionally (scripts/operators run and tests pass).
- The result passes visual QA in Blender at both zoom levels.

---

## Rebuilding a single character

To re-assemble just one character without running the full build:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path

& $b --factory-startup --background --python-expr "import sys; sys.path.insert(0, r'$root')" --python pipeline/character/infrastructure/assemble_characters.py `
  -- registry/characters library characters --character sasha
```

## Iterative quality loop (build -> render -> validate -> review)

Use the loop runner to enforce iteration with measurable gates and Blender visual review:

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"

.venv\Scripts\python.exe pipeline/iterate_quality.py `
  --character sasha `
  --max-iterations 3 `
  --pause-for-edits
```

What this does per iteration:

1. Re-assembles the selected character.
2. Renders the required turnaround/silhouette/emotion evidence set.
3. Validates blend colors and computes an automated score from `pipeline/quality_contract.json`.
4. Opens Blender GUI for zoomed-out and zoomed-in visual QA.
5. Writes per-iteration reports to `validation_blend/<character>_iteration_<n>.json` and summary to `validation_blend/<character>_quality_loop_summary.json`.

---

## Adding or modifying a character

Each character has its own self-contained JSON file — the single source of truth for everything about that character:

```
registry/characters/<name>.json
```

The registry follows a **Domain-Driven Design (DDD)** layout:

```
registry/
  characters/          ← one .json per character (9 files)
    sasha.json
    trevor.json
    neil.json
    lynx.json
    steve.json
    enforcer.json
    cryptolocker.json
    syndicate.json
    auditor.json
  scenes/              ← shot lists, layouts, animations
    shots.json
    layouts.json
    animations.json
  render/              ← render profiles
    render_profiles.json
  materials.json       ← pipeline-level material config
```

Each character JSON specifies archetype, faction, anatomy, skin tone, hair, color palette, accessories, signature FX, and looks/costumes. **No Python changes are needed** to add a new character — add a JSON file under `registry/characters/` and re-run the build.

Example entry (humanoid):
```json
{
  "archetype": "humanoid",
  "faction": "crew",
  "anatomy": {
    "head_count": 5.5,
    "build": "lean",
    "face_width": 0.78
  },
  "skin": { "tone": "#C49D6C" },
  "hair": {
    "mode": "procedural",
    "color": "#3D2B1A",
    "cap_top_z": 5.05,
    "cap_bottom_z": 4.15,
    "cap_half_w": 0.38,
    "strand_count": 3
  },
  "colors": {
    "suit": "#2C2C2C",
    "undershirt": "#A2CFFE",
    "glow": "#00FFFF"
  },
  "accessories": [
    { "type": "executive_tablet" }
  ],
  "fx": [
    { "type": "lapel_glow", "color": "#00FFFF", "attach": "chest_left", "default_size": 0.08 }
  ]
}
```

Hair modes: `"none"`, `"procedural"` (geometry params inline), `"library"` (appends a library asset).  
FX attach points: `chest_left`, `chest_right`, `torso_front`, `face_centre`, `forearm_left`, `forearm_right`, `body_centre`.

---

## Installing as a Blender extension

To use the pipeline operators interactively inside Blender:

1. Zip the project folder (excluding `.worktrees/`, `library/`, `characters/`, `renders/`).
2. In Blender: **Edit → Preferences → Extensions → Install from Disk…**
3. Select the `.zip` and click **Install Extension**.
4. Enable **Sci-Fi Pipeline Toolkit** in the Extensions list.

The operators then appear in the **N-panel** (press **N** in the viewport) under the **Pipeline** tab.

---

## Operator reference

| Operator | Category | Purpose |
|----------|----------|---------|
| `pipeline.create_character` | Characters | Assemble a character from the registry into the current scene |
| `pipeline.build_emotion_map` | Characters | Add 6 emotion keyframes (Neutral, Angry, Stressed, Happy, Focused, Defeated) |
| `pipeline.setup_sprite_cameras` | Characters | Create front, side, and quarter-turn turnaround cameras at 512×512 |
| `pipeline.set_render_settings` | Rendering | Configure engine, resolution, frame range, and output path |
| `pipeline.build_shot_collections` | Shots | Create `.anim`, `.fx`, and `.lighting` collections |
| `pipeline.mark_asset` | Assets | Mark the active object as a Blender Asset |
| `pipeline.build_camera_rig` | Animation | Attach a camera to a curve with Follow Path + Damped Track |
| `pipeline.create_pbr_shader` | Shading | Generate a procedural PBR material |

---

## Development

```powershell
# Install dev dependencies
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Run the full test suite (638 tests)
.venv\Scripts\python.exe -m pytest tests/ -v
```

See [docs/developer/README.md](docs/developer/README.md) for architecture, testing patterns, and how to add new operators.
