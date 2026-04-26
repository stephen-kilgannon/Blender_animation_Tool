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
