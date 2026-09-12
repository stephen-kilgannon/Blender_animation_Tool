# Character Pipeline Operators

The character pipeline automates per-character Blender file setup for the DevSecOps show. Each character has its own self-contained source-of-truth file at `registry/characters/<name>.json` — adding a new character is just adding a JSON file and running **Create Character**.

---

## Create Character — `pipeline.create_character`

Reads the character registry, locates the correct rig template, and links it into the current file via Blender's native library linking.

**When to use:** When setting up a new character blend file for the first time. Run once per character.

**How to use:**
1. Open **Operator Search** (`F3`) and run **Create Character**.
2. In the operator panel set:
   - **Character Name** — must exactly match the filename under `registry/characters/` (e.g. `sasha`, `steve`, `enforcer`)
   - **Registry Path** — path to the `registry/characters/` directory (defaults to the project-relative path)
   - **Library Dir** — path to the `library/` folder containing the template blend files

The operator reads the registry entry for the named character, determines the archetype (`humanoid` or `bot`), and calls `wm.link` to bring in the template collection. The linked collection is named after the character.

**Archetypes:**
- `humanoid` → `humanoid_template.blend` (FK/IK rig, prop bones, emotion shape key slots)
- `bot` → `bot_template.blend` (wheel base, CRT screen layer, antenna rig)

**Note on Cryptolocker:** Cryptolocker is registered as archetype `bot` (gyroscopic wheel base). The spec describes a 4-legged tank — artists must replace the wheel rig after template duplication.

---

## Apply Faction Palette — `pipeline.apply_faction_palette`

Applies the faction's primary color to all `BSDF_Principled` nodes on selected mesh objects.

**When to use:** After making mesh changes to a character, or when re-syncing materials to the latest palette definition.

**Palettes:**

| Palette | Primary | Secondary | Accent |
|---|---|---|---|
| `crew_cyan` | Cyan `#00FFFF` | Navy `#003060` | Construction Orange `#FF6B00` |
| `corp_grey` | Charcoal `#2C2C2C` | Crimson `#DC143C` | Magenta `#FF0080` |

**How to use:**
1. Select the mesh objects to update.
2. Open **Operator Search** (`F3`) and run **Apply Faction Palette**.
3. Set **Palette Name** to `crew_cyan` or `corp_grey`.

---

## Build Emotion Map — `pipeline.build_emotion_map`

Adds the 6 standard emotion shape keys to the active mesh object. If no Basis key exists it is created first.

**Emotion states:** Neutral · Angry · Stressed · Happy · Focused · Defeated

**When to use:** After duplicating a template into a character file, before sculpting face shapes.

**How to use:**
1. Select the character's head or face mesh and make it active.
2. Open **Operator Search** (`F3`) and run **Build Emotion Map**.

Shape keys appear in the **Object Data Properties → Shape Keys** panel. Each key starts at 0 — sculpt the face shape at value 1.

---

## Setup Sprite Cameras — `pipeline.setup_sprite_cameras`

Creates three turnaround cameras (front, side, quarter) and configures the scene for 512 × 512 / 12-frame sprite sheet rendering.

**When to use:** When preparing a character file for the sprite sheet render pass.

**How to use:**
1. Open **Operator Search** (`F3`) and run **Setup Sprite Cameras**.
2. Set **Character Name** — cameras are named `{character}_front_cam`, `{character}_side_cam`, `{character}_quarter_cam`.

Scene render settings are updated automatically: resolution 512 × 512, frame end 12.

---

## Link Library VFX — `pipeline.link_library_vfx`

Links the faction VFX node group from the shared library blend file into the current file.

**VFX groups:**
- Crew → `data_steam_blue`
- Corp → `laser_grid_red`

**When to use:** When setting up a character file that needs faction VFX (data steam for crew, laser grid for corp).

**How to use:**
1. Open **Operator Search** (`F3`) and run **Link Library VFX**.
2. Set:
   - **Faction** — `crew` or `corp`
   - **Library Path** — path to `library/devsecops_library.blend`

The node group is linked (not appended) so it stays in sync with the shared library.
