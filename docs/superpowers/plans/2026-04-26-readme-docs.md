# README, Docs & Manifest Completion — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finalize the Sci-Fi Pipeline Toolkit extension for studio use by adding `wheels`/`permissions` to the manifest, creating a root `README.md`, and building audience-split docs under `docs/artist/` and `docs/developer/`.

**Architecture:** Flat documentation split by audience: `docs/artist/` for workflow-oriented operator guides, `docs/developer/` for architecture, manifest, testing, and extension development reference. Root `README.md` is the universal entry point linking both sections. No pipeline code is modified.

**Tech Stack:** Markdown, `blender_manifest.toml` TOML schema (Blender 5.0 Extensions Platform)

---

## File Map

| Action | Path | Purpose |
|---|---|---|
| Modify | `blender_manifest.toml` | Add `wheels` and `[permissions]` |
| Create | `README.md` | Root entry point for all audiences |
| Create | `docs/artist/README.md` | Artist section index |
| Create | `docs/artist/modeling.md` | Boolean, greeble, UV operators |
| Create | `docs/artist/rigging.md` | Bone chain, IK, driver operators |
| Create | `docs/artist/animation.md` | Keyframe, camera rig, dolly zoom operators |
| Create | `docs/artist/assets-and-shots.md` | Asset marking and shot collection operators |
| Create | `docs/artist/rendering.md` | PBR shader and render settings operators |
| Create | `docs/developer/README.md` | Developer section index |
| Create | `docs/developer/architecture.md` | Module map and registration lifecycle |
| Create | `docs/developer/manifest.md` | Manifest schema, wheels, permissions, dev setup |
| Create | `docs/developer/testing.md` | Test suite guide |
| Create | `docs/developer/adding-an-operator.md` | End-to-end operator walkthrough |

---

## Task 1: Update blender_manifest.toml

**Files:**
- Modify: `blender_manifest.toml`

- [ ] **Step 1: Add wheels and permissions to the manifest**

Replace the contents of `blender_manifest.toml` with:

```toml
schema_version = "1.0.0"
id = "scifi_pipeline"
version = "0.1.0"
name = "Sci-Fi Pipeline Toolkit"
tagline = "Production automation tools for sci-fi animation"
maintainer = "Studio Pipeline <pipeline@studio.com>"
type = "add-on"
blender_version_min = "5.0.0"
license = ["SPDX:GPL-2.0-or-later"]
category = "Pipeline"
wheels = ["wheels/gazu-0.8.25-py3-none-any.whl"]

[permissions]
network = "Communicate with Kitsu production server"
files = "Read/write shot files and asset libraries"
```

- [ ] **Step 2: Verify the file**

Run:
```bash
cat blender_manifest.toml
```
Expected: file contains `wheels = [...]`, `[permissions]`, `network = ...`, `files = ...`

- [ ] **Step 3: Commit**

```bash
git add blender_manifest.toml
git commit -m "feat: add wheels and permissions to blender_manifest.toml"
```

---

## Task 2: Create README.md

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
# Sci-Fi Pipeline Toolkit

A [Blender](https://www.blender.org/) 5.0 extension providing production automation tools for sci-fi animation pipelines. Covers the full production arc: hard-surface modeling, mechanical rigging, data-driven animation, asset management, Kitsu integration, shot assembly, procedural shading, and headless rendering.

## Requirements

- Blender 5.0 or later
- Python 3.11 or later (bundled with Blender 5.0)

## Installation

1. Download the latest `.zip` release from the repository.
2. In Blender: **Edit → Preferences → Extensions → Install from Disk…**
3. Select the `.zip` file and click **Install Extension**.
4. Enable **Sci-Fi Pipeline Toolkit** in the Extensions list.

The Gazu SDK (required for Kitsu integration) is bundled in the package — no separate installation needed.

## Feature Overview

| Operator | Category | Purpose |
|---|---|---|
| `pipeline.apply_booleans` | Modeling | Apply all boolean modifiers on selected mesh objects |
| `pipeline.greebify` | Modeling | Scatter greeble instances from a `GreebleDetails` collection onto the active mesh |
| `pipeline.smart_unwrap` | Modeling | UV-unwrap selected meshes and warn on high texel density |
| `pipeline.build_bone_chain` | Rigging | Build a 3-bone robot arm chain on the active armature |
| `pipeline.add_ik_constraint` | Rigging | Add an IK constraint to a named bone targeting `IK_Target` |
| `pipeline.add_driver` | Rigging | Link a property on the active object to a source object via an expression driver |
| `pipeline.insert_keyframes` | Animation | Insert keyframes on the active object (safe or bulk mode) |
| `pipeline.build_camera_rig` | Animation | Attach selected camera to a curve with Follow Path + Damped Track |
| `pipeline.dolly_zoom` | Animation | Keyframe a dolly zoom effect on the active camera |
| `pipeline.mark_asset` | Assets | Mark the active object as a Blender Asset with catalog/description/author |
| `pipeline.clear_asset` | Assets | Remove asset status from the active object |
| `pipeline.build_shot_collections` | Shots | Create `.anim`, `.fx`, and `.lighting` collections in the current scene |
| `pipeline.create_pbr_shader` | Shading | Generate a procedural PBR material and assign it to the active object |
| `pipeline.set_render_settings` | Rendering | Configure engine, resolution, frame range, and output path on the current scene |

## Documentation

- **[Artist Guide](docs/artist/README.md)** — Workflow-oriented operator reference for animators, modelers, and lighters
- **[Developer Guide](docs/developer/README.md)** — Architecture, manifest schema, testing, and extension development reference

## Development

See [docs/developer/README.md](docs/developer/README.md) to get started.
```

- [ ] **Step 2: Verify**

```bash
cat README.md | grep "pipeline\." | wc -l
```
Expected: `14` (one line per operator in the table)

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add root README.md with feature overview and doc links"
```

---

## Task 3: Create docs/artist/README.md

**Files:**
- Create: `docs/artist/README.md`

- [ ] **Step 1: Write the file**

```markdown
# Artist Guide

Workflow-oriented reference for using the Sci-Fi Pipeline Toolkit operators in Blender 5.0.

## Contents

| Guide | Description |
|---|---|
| [Modeling](modeling.md) | Apply booleans, scatter greeble detail, UV-unwrap |
| [Rigging](rigging.md) | Build bone chains, add IK constraints, wire expression drivers |
| [Animation](animation.md) | Insert keyframes, build camera rigs, create dolly zooms |
| [Assets & Shots](assets-and-shots.md) | Mark assets, clear asset status, build shot collections |
| [Rendering](rendering.md) | Generate PBR shaders, configure render settings |

## How to Access the Operators

All operators are accessible via the **Operator Search** (`F3`) in the Blender viewport. Search for `Pipeline` to list every operator in this toolkit.
```

- [ ] **Step 2: Verify**

```bash
cat docs/artist/README.md | grep "\.md" | wc -l
```
Expected: `5` (one link per guide)

- [ ] **Step 3: Commit**

```bash
git add docs/artist/README.md
git commit -m "docs: add artist guide index"
```

---

## Task 4: Create docs/artist/modeling.md

**Files:**
- Create: `docs/artist/modeling.md`

- [ ] **Step 1: Write the file**

```markdown
# Modeling Operators

## Apply All Booleans — `pipeline.apply_booleans`

Applies every Boolean modifier on every selected mesh object, baking the live boolean cuts into static geometry. Run this before handing off to the animation department — live booleans force constant dependency graph recalculation on every frame update.

**When to use:** After the modeling phase is approved and before layout or animation begins.

**How to use:**
1. Select one or more mesh objects in the viewport.
2. Open **Operator Search** (`F3`) and run **Apply All Booleans**.
3. The status bar reports how many modifiers were applied.

---

## Greebify Selected — `pipeline.greebify`

Scatters instanced mechanical detail objects from the `GreebleDetails` collection across the faces of the active mesh. Scale is randomised between **Min Scale** and **Max Scale**; rotation is clamped to **Rotation Clamp (deg)** around the face normal to maintain a manufactured appearance.

**When to use:** After primary forms are approved. Requires a collection named `GreebleDetails` in the scene containing the detail meshes to instance.

**How to use:**
1. Populate a collection called `GreebleDetails` with the mechanical props to scatter (heat sinks, conduits, panels, etc.).
2. Select the target mesh and make it the **active object**.
3. Open **Operator Search** (`F3`) and run **Greebify Selected**.
4. In the operator panel (bottom-left of viewport) adjust:
   - **Min Scale** / **Max Scale** — scale randomisation range (default 0.8–1.2)
   - **Rotation Clamp (deg)** — maximum rotation away from face normal (default 30°)

---

## Smart Unwrap Selected — `pipeline.smart_unwrap`

UV-unwraps all selected mesh objects using Smart UV Project and warns if any object exceeds the target texel density.

**When to use:** Before texturing or shader assignment. Run on final geometry after all booleans are applied.

**How to use:**
1. Select all mesh objects to unwrap.
2. Open **Operator Search** (`F3`) and run **Smart Unwrap Selected**.
3. In the operator panel adjust:
   - **Texture Size** — reference texture resolution in pixels (default 1024)
   - **Max Texel Density** — objects exceeding this value are listed as warnings (default 10.0)
4. A warning appears in the status bar listing any objects with high texel density.
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/artist/modeling.md
```
Expected output:
```
## Apply All Booleans — `pipeline.apply_booleans`
## Greebify Selected — `pipeline.greebify`
## Smart Unwrap Selected — `pipeline.smart_unwrap`
```

- [ ] **Step 3: Commit**

```bash
git add docs/artist/modeling.md
git commit -m "docs: add artist modeling guide"
```

---

## Task 5: Create docs/artist/rigging.md

**Files:**
- Create: `docs/artist/rigging.md`

- [ ] **Step 1: Write the file**

```markdown
# Rigging Operators

## Build Robot Arm Chain — `pipeline.build_bone_chain`

Creates a 3-bone robot arm hierarchy (upper_arm → forearm → hand) on the active armature with correct pivot points and axis locks for rigid mechanical motion.

**When to use:** Starting a new robotic limb rig from scratch on an armature object.

**How to use:**
1. Add an **Armature** object and make it active.
2. Open **Operator Search** (`F3`) and run **Build Robot Arm Chain**.
3. The armature gains three bones. Enter **Pose Mode** to test rotation — each bone only rotates on its unlocked axes.

---

## Add IK Constraint — `pipeline.add_ik_constraint`

Adds an Inverse Kinematics constraint to a named bone, targeting an object called `IK_Target` in the scene. Moving `IK_Target` drives the whole chain.

**When to use:** After the bone chain is built. Requires an object named `IK_Target` in the scene.

**How to use:**
1. Create an empty (or any object) and rename it `IK_Target`.
2. Select the armature and make it active.
3. Open **Operator Search** (`F3`) and run **Add IK Constraint**.
4. In the operator panel set:
   - **Bone Name** — name of the bone to receive the IK constraint (e.g. `hand`)
   - **Chain Count** — number of bones in the IK chain (default 2)
   - **Iterations** — IK solver iterations (default 500; increase for tighter precision)

---

## Add Expression Driver — `pipeline.add_driver`

Links a property on the active object to a property on a second selected object via a Python expression. Use this to synchronise mechanical parts — e.g. drive a door panel's X location from a control slider's custom property.

**When to use:** When you need one property to automatically follow another across different objects.

**How to use:**
1. Select the **source object** (the one providing the value) first.
2. Shift-select the **target object** (the one being driven) and make it active.
3. Open **Operator Search** (`F3`) and run **Add Expression Driver**.
4. In the operator panel set:
   - **Target Path** — data path on the active object to drive (e.g. `location.x`)
   - **Source Path** — data path on the source object to read (e.g. `["door_open"]`)
   - **Expression** — Python expression evaluated each frame (e.g. `var * 2.5`)
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/artist/rigging.md
```
Expected:
```
## Build Robot Arm Chain — `pipeline.build_bone_chain`
## Add IK Constraint — `pipeline.add_ik_constraint`
## Add Expression Driver — `pipeline.add_driver`
```

- [ ] **Step 3: Commit**

```bash
git add docs/artist/rigging.md
git commit -m "docs: add artist rigging guide"
```

---

## Task 6: Create docs/artist/animation.md

**Files:**
- Create: `docs/artist/animation.md`

- [ ] **Step 1: Write the file**

```markdown
# Animation Operators

## Insert Keyframes — `pipeline.insert_keyframes`

Inserts a keyframe on the active object at the current frame. Supports two modes: **safe mode** (evaluates all constraints and drivers, slower) and **bulk mode** (writes directly to the F-Curve array, faster for large datasets).

**When to use:** Programmatic keyframe insertion from a script or when animating data-driven motion. For standard hand-animation use Blender's built-in `I` key.

**How to use:**
1. Select and activate the object to keyframe.
2. Move the playhead to the desired frame.
3. Open **Operator Search** (`F3`) and run **Insert Keyframes**.
4. In the operator panel set:
   - **Data Path** — property to key (e.g. `location`, `rotation_euler`, `["custom_prop"]`)
   - **Use Bulk Mode** — enable for large-scale keyframe batches (skips constraint evaluation)
   - **Interpolation** — `LINEAR` for mechanical motion, `BEZIER` for organic motion

---

## Build Camera Rig — `pipeline.build_camera_rig`

Attaches a camera to a curve using **Follow Path** (the camera tracks the curve tangent) and **Damped Track** (the lens stays soft-locked on the curve origin, simulating crane weight). The result is a smooth, physically plausible arc shot.

**When to use:** Setting up any programmatic fly-through or crane shot. Requires one camera and one curve selected.

**How to use:**
1. Add a **Bézier or NURBS curve** defining the camera path.
2. Add a **Camera**.
3. Select both (camera + curve) in the viewport.
4. Open **Operator Search** (`F3`) and run **Build Camera Rig**.
5. In the operator panel set:
   - **Path Offset** — starting position along the curve (0.0 = start, 1.0 = end)
6. Animate the **Evaluation Time** on the curve to move the camera along the path.

---

## Dolly Zoom — `pipeline.dolly_zoom`

Keyframes a Hitchcock/Vertigo dolly zoom effect: the focal length shifts between two values over a frame range while the camera moves along its path, creating a parallax-distortion effect.

**When to use:** Cinematic dramatic reveals or scale-establishing shots. Apply after building the camera rig.

**How to use:**
1. Select the camera and make it active.
2. Open **Operator Search** (`F3`) and run **Dolly Zoom**.
3. In the operator panel set:
   - **Start Frame** — frame where the effect begins
   - **End Frame** — frame where the effect ends
   - **Start Focal Length (mm)** — initial focal length (default 50 mm)
   - **End Focal Length (mm)** — final focal length (default 24 mm; go lower for a more extreme effect)
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/artist/animation.md
```
Expected:
```
## Insert Keyframes — `pipeline.insert_keyframes`
## Build Camera Rig — `pipeline.build_camera_rig`
## Dolly Zoom — `pipeline.dolly_zoom`
```

- [ ] **Step 3: Commit**

```bash
git add docs/artist/animation.md
git commit -m "docs: add artist animation guide"
```

---

## Task 7: Create docs/artist/assets-and-shots.md

**Files:**
- Create: `docs/artist/assets-and-shots.md`

- [ ] **Step 1: Write the file**

```markdown
# Assets & Shots Operators

## Mark Asset — `pipeline.mark_asset`

Registers the active object in Blender's Asset Browser with catalog, description, and author metadata. Marked assets are indexed locally and available for drag-and-drop across blend files in the Asset Browser.

**When to use:** When finalising a prop, character, or environment asset for distribution to the shot department.

**How to use:**
1. Select the object and make it active.
2. Open **Operator Search** (`F3`) and run **Mark Asset**.
3. In the operator panel set:
   - **Catalog** — asset browser catalog path (e.g. `Props/Vehicles/Ships`)
   - **Description** — one-line description shown in the Asset Browser tooltip
   - **Author** — your name or department

---

## Clear Asset — `pipeline.clear_asset`

Removes asset status and metadata from the active object. The object remains in the scene but is no longer visible in the Asset Browser.

**When to use:** When an asset is superseded, deprecated, or incorrectly marked.

**How to use:**
1. Select the object and make it active.
2. Open **Operator Search** (`F3`) and run **Clear Asset**.

---

## Build Shot Collections — `pipeline.build_shot_collections`

Creates the three standard department collections in the current scene:

| Collection | Department | Contents |
|---|---|---|
| `.anim` | Animation | Rigged assets; all animation data exported here |
| `.fx` | FX / Simulation | Volumes, particles, rigid bodies; links in `.anim` |
| `.lighting` | Lighting | Lights, shadow catchers, compositor nodes; links `.anim` and `.fx` |

This collection structure is required for the downstream linking workflow — FX links the latest `.anim`, Lighting links the latest `.anim` and `.fx`.

**When to use:** When setting up a new shot file from scratch (before the Shot Builder does it automatically).

**How to use:**
1. Open the shot blend file.
2. Open **Operator Search** (`F3`) and run **Build Shot Collections**.
3. Three new collections appear in the Outliner: `.anim`, `.fx`, `.lighting`.

### Kitsu Integration

The `pipeline/kitsu.py` module connects to your Kitsu server to sync shot metadata. To use it from a script:

```python
from pipeline.kitsu import connect, get_shots, update_task_status

connect("https://your-kitsu.studio", "user@studio.com", "password")
shots = get_shots("project-uuid")
update_task_status("task-uuid", "Approved")
```

Network access must be declared in `blender_manifest.toml` (already configured in this extension).
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/artist/assets-and-shots.md
```
Expected:
```
## Mark Asset — `pipeline.mark_asset`
## Clear Asset — `pipeline.clear_asset`
## Build Shot Collections — `pipeline.build_shot_collections`
```

- [ ] **Step 3: Commit**

```bash
git add docs/artist/assets-and-shots.md
git commit -m "docs: add artist assets and shots guide"
```

---

## Task 8: Create docs/artist/rendering.md

**Files:**
- Create: `docs/artist/rendering.md`

- [ ] **Step 1: Write the file**

```markdown
# Rendering Operators

## Create PBR Shader — `pipeline.create_pbr_shader`

Generates a procedural Physically-Based Rendering material and assigns it to the active object. The shader uses Noise and Voronoi textures to produce unique weathering, carbon scoring, and surface variation. Two integer seeds control the roughness pattern and base colour independently — identical seeds always produce the same result, so materials are deterministic across renders.

**When to use:** When you need unique surface variation across a fleet of assets without painting texture maps. One operator run = one unique material instance.

**How to use:**
1. Select the object and make it active.
2. Open **Operator Search** (`F3`) and run **Create PBR Shader**.
3. In the operator panel set:
   - **Roughness Seed** — integer seed for roughness/weathering variation (0 = default)
   - **Color Seed** — integer seed for base colour variation (0 = default)
4. The material appears in the object's material slot. Inspect it in the Shader Editor.

---

## Set Render Settings — `pipeline.set_render_settings`

Configures the scene's render engine, resolution, frame range, output path, and file format in one operation. Intended for shot setup and headless render farm submission.

**When to use:** Before submitting a shot to the render farm, or when setting up a scene to match studio output specifications.

**How to use:**
1. Open **Operator Search** (`F3`) and run **Set Render Settings**.
2. In the operator panel set:
   - **Engine** — `CYCLES` for cinematic path tracing; `BLENDER_EEVEE_NEXT` for fast previs
   - **Width / Height** — output resolution in pixels (default 1920 × 1080)
   - **Frame Start / Frame End** — render frame range (default 1–250)
   - **Output Path** — file system path for rendered frames (use `//render/` for relative to blend file)
   - **File Format** — `PNG` for lossless frames, `OPEN_EXR` for compositing

### Headless Rendering

To render without a GUI (on a render farm or CI node), use `build_render_command` from a script:

```python
from pipeline.render_utils import build_render_command
import subprocess

cmd = build_render_command(
    blender_exe="/opt/blender/blender",
    blend_file="/shots/SC01_010/SC01_010.blend",
    frame_start=1,
    frame_end=100,
    output_path="/renders/SC01_010/frame_####",
)
subprocess.run(cmd, check=True)
```
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/artist/rendering.md
```
Expected:
```
## Create PBR Shader — `pipeline.create_pbr_shader`
## Set Render Settings — `pipeline.set_render_settings`
```

- [ ] **Step 3: Commit**

```bash
git add docs/artist/rendering.md
git commit -m "docs: add artist rendering guide"
```

---

## Task 9: Create docs/developer/README.md

**Files:**
- Create: `docs/developer/README.md`

- [ ] **Step 1: Write the file**

```markdown
# Developer Guide

Architecture, tooling, and workflow reference for extending or integrating the Sci-Fi Pipeline Toolkit.

## Contents

| Guide | Description |
|---|---|
| [Architecture](architecture.md) | Module layout, dependency map, and registration lifecycle |
| [Manifest](manifest.md) | `blender_manifest.toml` schema, `wheels`, `permissions`, local dev setup |
| [Testing](testing.md) | Running the test suite, test structure, adding new tests |
| [Adding an Operator](adding-an-operator.md) | End-to-end walkthrough: logic → operator → registration → tests |

## Quick Start

```bash
# Install dev dependencies (fake-bpy-module for IDE completion + pytest)
pip install -r requirements-dev.txt

# Run the full test suite
pytest tests/ -v
```
```

- [ ] **Step 2: Verify**

```bash
grep "\.md" docs/developer/README.md | wc -l
```
Expected: `4`

- [ ] **Step 3: Commit**

```bash
git add docs/developer/README.md
git commit -m "docs: add developer guide index"
```

---

## Task 10: Create docs/developer/architecture.md

**Files:**
- Create: `docs/developer/architecture.md`

- [ ] **Step 1: Write the file**

```markdown
# Architecture

## Repository Layout

```
scifi_pipeline/
├── blender_manifest.toml     # Extension metadata, wheels, permissions
├── pipeline/
│   ├── __init__.py           # Register/unregister all operator classes
│   ├── context.py            # bpy.data / bpy.context helpers
│   ├── handlers.py           # bpy.app.handlers event listeners
│   ├── depsgraph.py          # Evaluated dependency graph utilities
│   ├── operators.py          # PipelineModalOperator base class
│   ├── boolean_tools.py      # apply_booleans, create_proxy
│   ├── greebling.py          # greebify algorithm
│   ├── uv_tools.py           # smart_unwrap_selected, find_overdense_objects
│   ├── modeling_operators.py # ApplyBooleansOperator, GreebifyOperator, SmartUnwrapOperator
│   ├── rigging.py            # build_bone_chain, add_ik_constraint
│   ├── drivers.py            # add_driver
│   ├── rigging_operators.py  # BuildBoneChainOperator, AddIKConstraintOperator, AddDriverOperator
│   ├── fcurves.py            # insert_keyframes_safe, insert_keyframes_bulk
│   ├── camera_rig.py         # build_camera_rig, add_dolly_zoom
│   ├── animation_operators.py# InsertKeyframesOperator, BuildCameraRigOperator, DollyZoomOperator
│   ├── asset_library.py      # mark_asset, clear_asset, discover_libraries
│   ├── asset_operators.py    # MarkAssetOperator, ClearAssetOperator
│   ├── kitsu.py              # connect, get_shots, update_task_status (Gazu SDK)
│   ├── shot_utils.py         # shot filename and path formatters
│   ├── shot_builder.py       # build_shot_collections, link_asset
│   ├── shot_operators.py     # BuildShotCollectionsOperator
│   ├── shading.py            # create_pbr_shader
│   ├── render_utils.py       # set_render_settings, build_render_command
│   └── render_operators.py   # CreatePBRShaderOperator, SetRenderSettingsOperator
└── tests/
    ├── conftest.py            # bpy + gazu mocks, autouse handler reset fixture
    └── test_*.py              # One test file per pipeline module
```

## Module Dependency Map

Each module imports only from its own layer. Logic modules have no inter-module dependencies; operators import from logic modules only.

```
bpy (Blender API)
 └── context.py, handlers.py, depsgraph.py, operators.py
      └── boolean_tools.py, greebling.py, uv_tools.py
           └── modeling_operators.py
      └── rigging.py, drivers.py
           └── rigging_operators.py
      └── fcurves.py, camera_rig.py
           └── animation_operators.py
      └── asset_library.py
           └── asset_operators.py
      └── kitsu.py (→ gazu SDK)
      └── shot_utils.py, shot_builder.py
           └── shot_operators.py
      └── shading.py, render_utils.py
           └── render_operators.py
```

## Registration Lifecycle

`pipeline/__init__.py` defines a `_classes` tuple containing every `bpy.types.Operator` subclass in the extension. Blender calls `register()` on install/enable and `unregister()` on disable.

```python
# pipeline/__init__.py (simplified)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    # ... all 14 operators ...
    SetRenderSettingsOperator,
)

def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()   # attaches bpy.app.handlers listeners

def unregister():
    handlers.unregister() # detaches listeners before class removal
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
```

`handlers.register()` / `handlers.unregister()` append and remove the persistent event listeners defined in `pipeline/handlers.py`. Handlers are always detached before operator classes are unregistered to prevent dangling callbacks.
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/developer/architecture.md
```
Expected:
```
## Repository Layout
## Module Dependency Map
## Registration Lifecycle
```

- [ ] **Step 3: Commit**

```bash
git add docs/developer/architecture.md
git commit -m "docs: add developer architecture guide"
```

---

## Task 11: Create docs/developer/manifest.md

**Files:**
- Create: `docs/developer/manifest.md`

- [ ] **Step 1: Write the file**

```markdown
# Manifest & Local Dev Setup

## blender_manifest.toml Schema

The manifest is the sole source of truth for extension metadata. Blender 5.0 validates it on install.

```toml
schema_version = "1.0.0"      # manifest format version — always "1.0.0"
id = "scifi_pipeline"          # globally unique snake_case identifier
version = "0.1.0"              # semantic version shown in the Extensions panel
name = "Sci-Fi Pipeline Toolkit"
tagline = "Production automation tools for sci-fi animation"
maintainer = "Studio Pipeline <pipeline@studio.com>"
type = "add-on"                # always "add-on" for operator/panel extensions
blender_version_min = "5.0.0"  # minimum Blender version; extension won't load below this
license = ["SPDX:GPL-2.0-or-later"]
category = "Pipeline"
wheels = ["wheels/gazu-0.8.25-py3-none-any.whl"]  # bundled Python packages

[permissions]
network = "Communicate with Kitsu production server"  # required for gazu HTTP calls
files = "Read/write shot files and asset libraries"   # required for asset library crawling
```

### wheels

The `wheels` list declares `.whl` files to bundle inside the extension archive. Blender extracts and installs them into an isolated environment when the extension is enabled — no `pip install` step is needed on artist machines or render nodes.

To bundle a package:
1. Download the wheel for your target platform: `pip download gazu==0.8.25 --no-deps -d wheels/`
2. Add the filename to the `wheels` list in `blender_manifest.toml`.
3. Commit the `.whl` file to the repository (or your package registry).

### [permissions]

Blender 5.0 requires extensions to declare any sensitive capability at install time. Users see these descriptions in the install confirmation dialog. The two capabilities used by this extension:

| Key | When required |
|---|---|
| `network` | Any `gazu` / HTTP call (Kitsu integration) |
| `files` | Reading or writing files outside the blend file (asset library crawling, render output) |

---

## Local Development Setup

### 1. Install fake-bpy-module

`fake-bpy-module` provides stub files so your IDE (VS Code, PyCharm) autocompletes `bpy.*` symbols without a running Blender instance.

```bash
pip install fake-bpy-module-latest
```

### 2. Symlink the repo into Blender's extensions directory

Blender loads extensions from a local directory. Symlink the repo so Blender reads it as an installed extension while you edit with your IDE.

**macOS / Linux:**
```bash
ln -s /path/to/scifi_pipeline \
  ~/Library/Application\ Support/Blender/5.0/extensions/user_default/scifi_pipeline
```

**Windows (run as Administrator):**
```powershell
New-Item -ItemType SymbolicLink `
  -Path "$env:APPDATA\Blender Foundation\Blender\5.0\extensions\user_default\scifi_pipeline" `
  -Target "C:\path\to\scifi_pipeline"
```

After symlinking, enable **Sci-Fi Pipeline Toolkit** in **Edit → Preferences → Extensions**. Changes to Python files take effect after reloading scripts (`App Menu → System → Reload Scripts`) or restarting Blender.

### 3. Packaging for distribution

```bash
cd ..
zip -r scifi_pipeline-0.1.0.zip scifi_pipeline/ \
  --exclude "scifi_pipeline/.git/*" \
  --exclude "scifi_pipeline/.venv/*" \
  --exclude "scifi_pipeline/tests/*"
```

The resulting `.zip` is installable via **Edit → Preferences → Extensions → Install from Disk**.
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/developer/manifest.md
```
Expected:
```
## blender_manifest.toml Schema
## Local Development Setup
```

- [ ] **Step 3: Commit**

```bash
git add docs/developer/manifest.md
git commit -m "docs: add developer manifest and local dev setup guide"
```

---

## Task 12: Create docs/developer/testing.md

**Files:**
- Create: `docs/developer/testing.md`

- [ ] **Step 1: Write the file**

```markdown
# Testing

## Running the Test Suite

```bash
# Full suite
pytest tests/ -v

# Single module
pytest tests/test_modeling_operators.py -v

# Single test
pytest tests/test_modeling_operators.py::test_apply_booleans_operator -v
```

All tests run outside Blender using `unittest.mock`. No Blender installation is required.

## Test Structure

One test file per `pipeline/` module:

```
tests/
├── conftest.py                     # bpy + gazu mocks, autouse fixtures
├── test_manifest.py                # blender_manifest.toml schema validation
├── test_registration.py            # register/unregister lifecycle
├── test_context_utils.py           # pipeline/context.py
├── test_handlers.py                # pipeline/handlers.py
├── test_depsgraph.py               # pipeline/depsgraph.py
├── test_operators.py               # pipeline/operators.py (modal base)
├── test_boolean_tools.py           # pipeline/boolean_tools.py
├── test_greebling.py               # pipeline/greebling.py
├── test_uv_tools.py                # pipeline/uv_tools.py
├── test_modeling_operators.py      # pipeline/modeling_operators.py
├── test_rigging.py                 # pipeline/rigging.py
├── test_drivers.py                 # pipeline/drivers.py
├── test_rigging_operators.py       # pipeline/rigging_operators.py
├── test_fcurves.py                 # pipeline/fcurves.py
├── test_camera_rig.py              # pipeline/camera_rig.py
├── test_animation_operators.py     # pipeline/animation_operators.py
├── test_asset_library.py           # pipeline/asset_library.py
├── test_asset_operators.py         # pipeline/asset_operators.py
├── test_kitsu.py                   # pipeline/kitsu.py
├── test_shot_utils.py              # pipeline/shot_utils.py
├── test_shot_builder.py            # pipeline/shot_builder.py
├── test_shot_operators.py          # pipeline/shot_operators.py
├── test_shading.py                 # pipeline/shading.py
├── test_render_utils.py            # pipeline/render_utils.py
└── test_render_operators.py        # pipeline/render_operators.py
```

## conftest.py — How Mocking Works

`tests/conftest.py` installs a `MagicMock`-based `bpy` module into `sys.modules` **before** any test file imports pipeline code. This means pipeline modules see a fake `bpy` with controllable return values.

Key fixtures and patches set up in `conftest.py`:

| Mock | Why it's special |
|---|---|
| `bpy.types.Operator` | A real Python class (not a MagicMock) so operator subclasses work |
| `bpy.app.handlers.persistent` | A pass-through decorator so decorated functions stay callable |
| `bpy.app.handlers.load_post` etc. | Real Python lists so `append`/`remove` work |
| `gazu` | MagicMock — return values set per-test |
| `_reset_handler_lists` | `autouse=True` fixture — clears all handler lists before and after every test |

## Adding Tests for a New Module

1. Create `tests/test_<module_name>.py`.
2. Import the function under test (not `bpy` directly — the mock is already in `sys.modules`).
3. Use `unittest.mock.patch` or configure `bpy_mock` return values in the test body.
4. Follow the pattern: arrange mock state → call function → assert return value and mock calls.

Example skeleton:

```python
# tests/test_my_module.py
from unittest.mock import MagicMock, patch
import sys

# bpy_mock is already injected by conftest.py
bpy_mock = sys.modules["bpy"]

from pipeline.my_module import my_function

def test_my_function_does_the_thing():
    bpy_mock.data.objects = {"Target": MagicMock()}
    result = my_function("Target")
    assert result == "expected"
```
```

- [ ] **Step 2: Verify**

```bash
grep "^##" docs/developer/testing.md
```
Expected:
```
## Running the Test Suite
## Test Structure
## conftest.py — How Mocking Works
## Adding Tests for a New Module
```

- [ ] **Step 3: Commit**

```bash
git add docs/developer/testing.md
git commit -m "docs: add developer testing guide"
```

---

## Task 13: Create docs/developer/adding-an-operator.md

**Files:**
- Create: `docs/developer/adding-an-operator.md`

- [ ] **Step 1: Write the file**

```markdown
# Adding an Operator — End-to-End Walkthrough

This guide walks through adding a new operator to the extension using the existing conventions. The example adds a `pipeline.tag_hard_surface` operator that sets a custom property on selected mesh objects.

---

## Step 1: Write the logic module

Create `pipeline/tagging.py`:

```python
def tag_hard_surface(obj, tag: str) -> None:
    obj["pipeline_tag"] = tag
```

No `bpy` import needed here — the function receives the object as an argument. Keep logic modules free of Blender operator boilerplate.

---

## Step 2: Write the operator

Create `pipeline/tagging_operators.py`:

```python
import bpy
from pipeline.tagging import tag_hard_surface


class TagHardSurfaceOperator(bpy.types.Operator):
    bl_idname = "pipeline.tag_hard_surface"
    bl_label = "Tag Hard Surface"
    bl_options = {"REGISTER", "UNDO"}

    tag: bpy.props.StringProperty(name="Tag", default="hard_surface")

    def execute(self, context):
        mesh_objects = [o for o in context.selected_objects if o.type == "MESH"]
        if not mesh_objects:
            self.report({"ERROR"}, "No mesh objects selected")
            return {"CANCELLED"}
        for obj in mesh_objects:
            tag_hard_surface(obj, self.tag)
        self.report({"INFO"}, f"Tagged {len(mesh_objects)} objects as '{self.tag}'")
        return {"FINISHED"}
```

---

## Step 3: Register in \_\_init\_\_.py

Edit `pipeline/__init__.py`:

```python
# Add import at the top with the other operator imports:
from pipeline.tagging_operators import TagHardSurfaceOperator

# Add to _classes tuple:
_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    # ... existing operators ...
    SetRenderSettingsOperator,
    TagHardSurfaceOperator,   # ← add here
)
```

---

## Step 4: Write tests

Create `tests/test_tagging.py`:

```python
from pipeline.tagging import tag_hard_surface
from unittest.mock import MagicMock

def test_tag_hard_surface_sets_property():
    obj = MagicMock()
    obj.__setitem__ = MagicMock()
    tag_hard_surface(obj, "hull_panel")
    obj.__setitem__.assert_called_once_with("pipeline_tag", "hull_panel")
```

Create `tests/test_tagging_operators.py`:

```python
import sys
from unittest.mock import MagicMock, patch

bpy_mock = sys.modules["bpy"]

from pipeline.tagging_operators import TagHardSurfaceOperator

def test_tag_operator_tags_mesh_objects():
    op = TagHardSurfaceOperator()
    op.tag = "engine_nacelle"

    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    context = MagicMock()
    context.selected_objects = [mesh_obj]

    with patch("pipeline.tagging_operators.tag_hard_surface") as mock_tag:
        result = op.execute(context)

    mock_tag.assert_called_once_with(mesh_obj, "engine_nacelle")
    assert result == {"FINISHED"}

def test_tag_operator_cancels_with_no_mesh():
    op = TagHardSurfaceOperator()
    op.tag = "test"
    non_mesh = MagicMock()
    non_mesh.type = "EMPTY"
    context = MagicMock()
    context.selected_objects = [non_mesh]

    result = op.execute(context)
    assert result == {"CANCELLED"}
```

---

## Step 5: Run tests

```bash
pytest tests/test_tagging.py tests/test_tagging_operators.py -v
```

Expected: all tests pass.

---

## Step 6: Commit

```bash
git add pipeline/tagging.py pipeline/tagging_operators.py pipeline/__init__.py \
        tests/test_tagging.py tests/test_tagging_operators.py
git commit -m "feat: add pipeline.tag_hard_surface operator"
```
```

- [ ] **Step 2: Verify**

```bash
grep "^## Step" docs/developer/adding-an-operator.md | wc -l
```
Expected: `6`

- [ ] **Step 3: Commit**

```bash
git add docs/developer/adding-an-operator.md
git commit -m "docs: add developer adding-an-operator walkthrough"
```

---

## Self-Review Checklist

- [x] **Spec coverage:** All 13 files from the spec file map are addressed by tasks 1–13
- [x] **Placeholder scan:** No TBD, TODO, or vague steps — every step contains full file content or exact commands
- [x] **Type consistency:** Operator `bl_idname` values match exactly across artist guides and the README table
- [x] **Links:** `README.md` links to `docs/artist/README.md` and `docs/developer/README.md`; both indexes link to their child files using relative paths
- [x] **No pipeline code modified:** All tasks touch only `blender_manifest.toml` and new `docs/` + `README.md` files
