# Next Session: GP Fill Color Fix + Reference-Driven Character Quality

## What This Session Must Accomplish

1. Fix GP v3 fill colors so characters render with correct warm skin tones, navy suits, etc.
2. Load character reference JPEGs and use them to score/iterate renders to quality threshold
3. Produce passing renders for Sasha (silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0)

---

## The Unsolved Fill Color Problem

### What Works
- CDT triangulation fires for **freshly created GP objects** in the current Blender session → fills render correctly (confirmed by standalone circle test: warm brown skin circle rendered)
- `refresh_strokes_for_cdt` + `propagate_fill_colors` is wired into `render_batch.py` and will call before each render

### What Doesn't Work
- HUM.GP loaded from `characters/sasha/sasha.blend` renders ALL fills as **blue-gray shades**, not the correct material colors (warm tan, dark navy, light blue)
- This persists even after:
  - Disabling Tint modifier
  - Disabling Glow shader effect
  - Setting `mat.use_nodes = False` on all materials
  - Setting `scene.view_settings.view_transform = "Standard"`
  - Setting `scene.view_settings.exposure = 0, gamma = 1`
  - Calling `refresh_strokes_for_cdt` + `propagate_fill_colors` in MCP session

### Root Cause Hypothesis
The materials in `humanoid_template.blend` (and therefore `sasha.blend`) were generated in a prior Blender session with some state that causes their GP fill colors to render incorrectly. The user confirmed: **"we faced this kind of issue before and the underlying blend files were the problem."**

**Most likely cause**: `make_gp_material` in `gp_utils.py` creates materials via `bpy.data.materials.new()` which in Blender 5.1 may default to some state (possibly `use_nodes=True` with Principled BSDF) that overrides `mat.grease_pencil.fill_color` at render time. The fix `mat.use_nodes = False` was added to `make_gp_material` but hasn't been tested with a FULL REBUILD yet (only on the already-loaded stale file).

### What to Try First
**Full rebuild with the `use_nodes = False` fix in place:**
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```
Then read `renders/sasha/turnaround_office_front.png` — if skin appears warm tan, the fix works.

**If still wrong — try this in MCP with sasha.blend loaded:**
```python
# Check if mat.grease_pencil still exists after use_nodes=False
# and whether gp_mat.fill_color is honoured
import bpy
mat = bpy.data.materials["GP.Skin"]
print(mat.use_nodes)
print(mat.grease_pencil.fill_color[:])
# Then set to bright cyan and render to confirm what controls color:
mat.grease_pencil.fill_color = (0, 1, 1, 1)
# If renders cyan → fill_color works. If still gray → something else.
```

**If fill_color is still ignored — READ THE MANUALS AND EXAMPLE FILES FIRST:**

The repo ships with Blender 5.1 docs and working GP example blend files in `manuals/`:
```
manuals/blender_manual_html/blender_manual_v510_en.html   ← full 5.1 manual
manuals/examples/anim-grease_pencil_basics_tutorial.blend ← GP tutorial with fills
manuals/examples/anim-hero-p13.blend                      ← animated GP character
manuals/examples/anim-walter-test_v12.blend               ← GP character with costume
manuals/examples/still-replicant-by-daniel-martinez-lara.blend  ← stylised GP fills
manuals/examples/still-sketch-2-demo-by-brain-graft.blend
manuals/examples/pineapple_extracted/                     ← pineapple GP scene
```

**Do this in MCP — open each example and inspect how their GP materials are set up:**
```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\manuals\examples\anim-grease_pencil_basics_tutorial.blend")
for mat in bpy.data.materials:
    gp = getattr(mat, "grease_pencil", None)
    if gp:
        print(mat.name, "use_nodes=", mat.use_nodes, "fill=", list(gp.fill_color), "show_fill=", gp.show_fill)
```

Compare the example material properties (use_nodes, fill_color, any extra flags) against what `make_gp_material` produces. The working examples tell you exactly what state a GP material needs to be in for fills to render correctly in Blender 5.1.

Also search the manual for the GP v3 fill color API:
```powershell
Select-String -Path "manuals\blender_manual_html\blender_manual_v510_en.html" -Pattern "fill_color|grease_pencil.*fill|CDT" | Select-Object -First 30
```

The issue may be that Blender 5.1 GP v3 requires a specific material type flag or surface_render_method. The examples will show the correct setup.

### Alternative Bypass If Color Fix Proves Too Complex
Instead of CDT fills, generate fills as **separate GP objects** (one per character) using a background-plane approach — solid colored rectangles masked by the character silhouette. This is heavier but avoids the CDT color issue entirely. Only fall back to this if the material color fix cannot be resolved.

---

## Reference-Driven Quality Approach

### Character Reference Files
All reference images are in `characters/<name>/`:
- `characters/sasha/office_turnaround.jpeg` — front/side/quarter turnaround
- `characters/sasha/office_silhouette.jpeg` — clean silhouette shape
- `characters/sasha/expressions.jpeg` — emotion range

**At the start of the session, READ THESE FILES** using the image viewer to understand:
1. Sasha's exact color palette (skin tone, suit navy, shirt blue)
2. Silhouette shape language (proportions, head-to-body ratio, shoulder width)
3. Emotion expression range (what changes between neutral/happy/stressed etc.)

### Scoring Loop (per CLAUDE.md)
After each render, score 0-10 against reference:
- **Silhouette**: readability, shape match, distinctiveness
- **Turnaround**: proportions, color blocking, equipment match
- **Emotions**: expression clarity, personality match
- **Technical**: stroke quality, artifacts, fill coverage

Thresholds: Silhouette/Turnaround/Emotion ≥ 7.0, Technical ≥ 8.0

### Registry Parameters to Adjust
If scores are below threshold, adjust `registry/characters.json` for Sasha:
- `head_count`: controls overall height proportion
- `build`: lean/athletic/stocky — affects shoulder/waist width
- Accessory list: remove face-covering items if emotion score is low

---

## Key File State Going Into Next Session

### Recently Modified (in this session)
- `pipeline/gp_utils.py` — added `refresh_strokes_for_cdt()`, added `mat.use_nodes = False` to `make_gp_material()`
- `pipeline/render_batch.py` — calls `refresh_strokes_for_cdt` + `propagate_fill_colors` before each render
- `pipeline/assemble_characters.py` — removed duplicate `_refresh_template_strokes`, uses `refresh_strokes_for_cdt` from gp_utils

### Test Suite
621 tests pass. Run before and after any changes:
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

### Blender MCP
Start MCP: Blender 5.1 → 3D viewport → N → MCP tab → Start MCP Server (localhost:9876)
Use `mcp__blender__execute_blender_code` for live inspection and render tests.

---

## What a Good Sasha Turnaround Should Look Like
Based on the character spec:
- **Skin**: warm tan/bronze (#C49D6C sRGB → should appear as a warm medium-light brown)
- **Blazer/Suit**: dark navy (#2A3447 sRGB → very dark blue, almost charcoal)
- **Shirt**: light blue (#B8D0E4 sRGB → soft powder blue)
- **Hair**: near-black dark brown
- **Eyes**: white sclera, dark iris — the only currently working fills
- **Accent/Glow**: cyan (#00FFFF)

The current renders show ALL areas as blue-gray. The skin should be visually WARM and DISTINCT from the suit.

---

## Session Start Checklist
1. Read `docs/next_session_prompt.md` (this file)
2. **READ CHARACTER REFERENCES** — view these with the image tool:
   - `characters/sasha/office_turnaround.jpeg`
   - `characters/sasha/office_silhouette.jpeg`
   - Any `characters/sasha/*.jpeg` or `*.mp4` in that folder
3. **READ THE MANUAL EXAMPLES** — open each in MCP and inspect GP material setup:
   - `manuals/examples/anim-grease_pencil_basics_tutorial.blend`
   - `manuals/examples/still-replicant-by-daniel-martinez-lara.blend`
   - `manuals/examples/anim-walter-test_v12.blend`
   - Compare their material properties against ours to find what's different
4. Run the full rebuild (commands above) with the `use_nodes=False` fix
5. Read `renders/sasha/turnaround_office_front.png` — score 0-10 against reference JPEG
6. If fill colors still wrong, apply lessons from example .blend inspection
7. Iterate on proportions/colors via registry until scores pass thresholds
8. Commit once renders pass (silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0)
