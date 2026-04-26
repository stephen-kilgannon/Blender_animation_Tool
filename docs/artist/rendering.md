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
