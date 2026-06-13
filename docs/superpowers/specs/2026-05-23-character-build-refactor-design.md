# Character Build Refactor — Design Spec
**Date:** 2026-05-23  
**Scope:** Character BUILD system only (Phase 2.5 — between procedural gen and animation)  
**Status:** Approved for implementation planning

---

## Problem Statement

The current character generation pipeline has three compounding failures:

1. **All 9 characters share the same geometry.** The only per-character variation is `head_count` scaling and shoulder-scale from `build`. No face shape variation, no body proportion differences beyond those two parameters. Every character renders with the same face, same proportions, same silhouette shape.

2. **The registry describes intent the engine ignores.** The `pieces` array in each costume block is declared but never consumed — `draw_office_costume()` always draws everything. The `silhouette` field is stored but never acted on. The registry makes promises the Python cannot keep.

3. **The costume model uses a broken mental model.** Characters are defined as "base body + swappable wardrobe variants tied to frame numbers." But looking at the 9 reference images, each character IS their look. Trevor is the leather jacket. Neil is the hoodie. The "office/field" frame coupling is a render pipeline concern that should not live in the character definition.

---

## Vision Alignment

This refactor is Phase 1 of the data-driven engine described in `notes.md`. That vision has two applications of the same pattern:

| Phase | System | Registry | Pure Function Output | Adapter |
|---|---|---|---|---|
| BUILD (this spec) | Character assembly | `DRAW_REGISTRY` | `list[StrokeSpec]` | `GpAdapter.apply()` → writes to frame |
| ANIMATION (Phase 3) | Clip generation | `ANIMATION_REGISTRY` | `{channel, property, delta}` dict | `KeyframeAdapter.apply()` → writes to rig |

The architecture is identical: cascade-resolve params → registry lookup → **pure function returns output block** → adapter writes to target. The key constraint is that registered functions are pure — they never mutate Blender state directly. One adapter owns all Blender writes. This is an explicit adaptation of the `notes.md` architecture (see `notes.md:119`) rather than a literal port — BUILD has no time dimension or channel blending — but the execution contract (pure function → output block → adapter) is preserved faithfully.

---

## New Mental Model

**A character IS their look.** The registry describes what a character is, not what they could wear.

```
character
  ├── gen (anatomy — body proportions, face shape, skin, hair)
  └── look (what they wear — pieces[] + colors{})
```

Frame numbers are removed from the character definition entirely. The render pipeline owns frame assignment.

For characters that genuinely need two looks in the show (e.g. Sasha office + field), those are named looks under a `looks` key. Most characters have a single `look`.

---

## Data Model

### New `gen` keys

Two new keys added to the `gen` block. Everything else stays:

```json
"gen": {
  "head_count": 5.5,
  "build": "athletic",
  "gender": "female",
  "face_shape": "oval_sharp",
  "face_scale": 1.15,
  "skin_tone": "#B89870",
  "hair": { "style": "bob", "color": "#3D2B1A", "highlight_color": "#6B4A2A" }
}
```

`gender` and `face_shape` are **preset names** — they resolve to parameter bundles in Python, not inline geometry coordinates. The JSON stays flat.

### Replaced `costumes` → `look` / `looks`

**Single look (most characters):**
```json
"trevor": {
  "gen": { ... },
  "look": {
    "pieces": ["leather_jacket", "tshirt", "jeans_ripped", "boots_combat", "belt_holster"],
    "colors": {
      "jacket": "#181C14",
      "shirt":  "#747A6A",
      "jeans":  "#4A5575",
      "boots":  "#2A2015"
    }
  }
}
```

**Multiple looks (only when the show genuinely requires it):**
```json
"sasha": {
  "gen": { ... },
  "looks": {
    "office": {
      "pieces": ["blazer", "shirt_v", "lapels", "collar_points",
                 "trousers_slim", "shoes_heeled", "cuffs", "shirt_buttons", "lapel_pin"],
      "colors": { "blazer": "#2A3447", "shirt": "#B8D0E4", "shoes": "#1E2535", "accent": "#00FFFF" }
    },
    "field": {
      "pieces": ["field_vest", "shirt_collar", "cargo_trousers", "boots_tactical", "belt_glow"],
      "colors": { "vest": "#2A3447", "shirt": "#B8D0E4", "trousers": "#3A4A5A" }
    }
  }
}
```

**Bot archetype (no change to archetype key, look replaces costumes):**
```json
"steve": {
  "archetype": "bot",
  "gen": { "bot_class": "companion", "locomotion": "gyro_single" },
  "look": {
    "pieces": ["crt_head", "box_torso", "claw_arms", "wheel_base", "antenna", "chest_display", "stickers"],
    "colors": { "chassis": "#8B8B7A", "display": "#00FFFF", "accent": "#00FFFF" }
  }
}
```

### Cascade Resolution Order
  
```
BASE_HUMANOID profile (all keys, all defaults)
  ← GENDER_PRESETS[gen.gender]   (hip_hw, torso_hw_s, waist_pinch, leg_w)
  ← FACE_PRESETS[gen.face_shape] (jaw_taper, head_w, brow_weight, eye_rx)
  ← gen.anatomy{}                (explicit float overrides, only when truly needed)
```

CSS-style: child wins on explicit keys, inherits everything else. The resolved dict is flat — no nesting, no surprises.

---

## Execution Contract

This is the single most important architectural decision. It aligns the BUILD system with `notes.md:119`:

> "Primitives shouldn't write directly to the final rig. They return a localized transformation delta block."

For BUILD the equivalent is: **draw primitives never touch `gp_data` or `frame` directly. They return a `list[StrokeSpec]`. One adapter owns all Blender writes.**

### `StrokeSpec` — the BUILD equivalent of an animation delta block

```python
@dataclass(frozen=True)
class StrokeSpec:
    points:     list[tuple[float, float, float]]
    material:   str        # e.g. "GP.Suit" — resolved to mat_idx by adapter
    line_width: int  = 25
    cyclic:     bool = True
    fill_color: tuple | None = None  # override material fill if set
```

### Pure draw primitive signature

Every registered draw function must match this contract:

```python
def draw_blazer(lm: dict, params: BlazerParams) -> list[StrokeSpec]:
    ...
    return [
        StrokeSpec(points=[...], material="GP.Suit",    line_width=25, cyclic=True),
        StrokeSpec(points=[...], material="GP.Outline", line_width=28, cyclic=False),
    ]
```

- No `gp_data` argument. No `frame` argument.
- Same inputs → same outputs, always.
- Fully unit-testable without Blender by comparing returned `StrokeSpec` lists.

### `GpAdapter` — the single Blender write boundary

```python
class GpAdapter:
    def apply(self, frame, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            fill = spec.fill_color or self._get_fill_color(gp_data, spec.material)
            add_polyline_stroke(frame, spec.points,
                                mat_idx=mat_idx,
                                line_width=spec.line_width,
                                cyclic=spec.cyclic,
                                fill_color=fill)
```

This mirrors the `notes.md` Adapter Pattern (Phase 4 in the animation roadmap) — one boundary between pure data and the target system.

---

## New Python Files

### `pipeline/anatomy_profiles.py`

Replaces all scattered magic number constants from `gen_humanoid_template.py` and `costume_pieces.py`. Contains:

- `BASE_HUMANOID` — complete default parameter dict for all humanoid body geometry
- `GENDER_PRESETS` — `female`, `male`, `neutral` overlays
- `FACE_PRESETS` — `oval_sharp`, `square_jaw`, `round_soft`, `narrow_aged`, `blank_visor`, `angular_lean`
- `resolve_anatomy(gen: dict) -> dict` — four-line cascade resolver, pure Python, no bpy

```python
def resolve_anatomy(gen: dict) -> dict:
    params = BASE_HUMANOID.copy()
    params.update(GENDER_PRESETS.get(gen.get("gender", "neutral"), {}))
    params.update(FACE_PRESETS.get(gen.get("face_shape", ""), {}))
    params.update(gen.get("anatomy", {}))
    return params
```

`compute_landmarks(anatomy: dict)` in `gen_humanoid_template.py` is updated to accept the full anatomy dict instead of just `head_count`.

### `pipeline/draw_registry.py`

Maps piece name strings to draw functions. This is what makes the `pieces` array drive actual draw calls.

**Signature contract** — every registered function must match:
```python
def draw_piece(frame, lm: dict, anatomy: dict, colors: dict, gp_data) -> None
```

**Registry (complete humanoid piece inventory):**

| Piece key | Description |
|---|---|
| `blazer` | Tailored jacket body + shadow |
| `shirt_v` | V-open shirt / undershirt |
| `lapels` | Jacket lapels (left + right) |
| `collar_points` | Shirt collar points |
| `trousers_slim` | Fitted trousers with crease line |
| `trousers_wide` | Pleated/wide-leg trousers |
| `shoes_heeled` | Heeled pumps |
| `shoes_dress` | Flat dress shoes |
| `shoes_canvas` | Canvas sneakers (Converse-style) |
| `boots_combat` | Lace-up combat boots |
| `boots_tactical` | Low tactical boots |
| `cuffs` | Shirt cuffs at wrists |
| `shirt_buttons` | Button line detail |
| `lapel_pin` | Glowing accent pin |
| `leather_jacket` | Motorcycle jacket with zipper + panels |
| `tshirt` | Crew neck t-shirt collar |
| `jeans_slim` | Slim-cut jeans |
| `jeans_ripped` | Ripped jeans with knee tears |
| `cargo_trousers` | Cargo pants with side pockets |
| `belt_holster` | Belt with side holster |
| `belt_glow` | Tactical belt with glow accent |
| `hoodie` | Pullover hoodie with kangaroo pocket + drawcords |
| `glasses_thick` | Black-rimmed thick glasses |
| `glasses_wire` | Wire-frame glasses |
| `tie` | Necktie with knot |
| `dress_shirt` | Dress shirt with chest pocket |
| `bodysuit_seamless` | Full seamless bodysuit (Enforcer) |
| `visor_head` | Blank matte visor replacing face |
| `field_vest` | Tactical vest with pouches |
| `shirt_collar` | Crew shirt collar showing above vest |
| `crt_head` | CRT monitor head (Steve) |
| `box_torso` | Rectangular box torso with panels (Steve) |
| `claw_arms` | Mechanical claw arms (Steve) |
| `wheel_base` | Single large wheel base (Steve) |
| `antenna` | Dual antenna (Steve) |
| `chest_display` | Glowing chest screen (Steve) |
| `stickers` | Decorative sticker pack (Steve) |

### Per-piece parameter overrides (child specialization)

The `pieces` array supports both plain strings and inline override objects, matching the `notes.md` node structure:

```json
"look": {
  "pieces": [
    "blazer",
    { "type": "lapels", "params": { "notch_angle": 0.65, "peak_lapel": true } },
    "trousers_slim"
  ],
  "colors": { "blazer": "#2A3447" }
}
```

A plain string is shorthand for `{"type": "piece_name", "params": {}}`. This is structurally equivalent to the animation tree's `node_id + parameters` pattern and enables per-character piece specialization from JSON alone — no Python changes needed.

### Dispatch

```python
def draw_look(frame, lm: dict, anatomy: dict, look: dict, gp_data) -> None:
    adapter = GpAdapter()
    colors  = look.get("colors", {})

    for entry in look.get("pieces", []):
        piece_name   = entry if isinstance(entry, str) else entry["type"]
        piece_params = {} if isinstance(entry, str) else entry.get("params", {})

        if piece_name not in DRAW_REGISTRY:
            print(f"[draw_registry] Unknown piece: {piece_name!r} — skipped")
            continue

        param_class, draw_fn = DRAW_REGISTRY[piece_name]
        resolved = param_class.resolve(anatomy, colors, piece_params)  # piece_params override last
        specs    = draw_fn(lm, resolved)                               # pure — returns StrokeSpec list
        adapter.apply(frame, specs, gp_data)                           # single Blender write boundary
```

### Parameter Dataclasses (honouring the notes.md pattern)

Each piece primitive has a frozen dataclass gatekeeper. Resolves in three layers: anatomy defaults → color hex → per-piece param overrides. Strips unknown keys. Enables unit testing with no Blender dependency.

```python
@dataclass(frozen=True)
class BlazerParams:
    suit_color:   tuple = (0.102, 0.204, 0.400, 1.0)
    shadow_color: tuple = (0.055, 0.110, 0.216, 1.0)
    waist_pinch:  float = 0.85

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BlazerParams":
        from pipeline.gp_utils import hex_to_rgba
        return cls(
            suit_color=hex_to_rgba(colors.get("blazer", "#1A3366")),
            shadow_color=hex_to_rgba(colors.get("blazer_shadow", "#0D1A33")),
            waist_pinch=overrides.get("waist_pinch", anatomy.get("waist_pinch", 0.85)),
        )
```

Registry tuple: `{"blazer": (BlazerParams, draw_blazer)}`.

---

## Modified Existing Files

### `gen_humanoid_template.py`
- `compute_landmarks(head_count)` → `compute_landmarks(anatomy: dict)` — all proportion constants come from anatomy dict, not module-level globals
- Module-level constants (`HEAD_H`, `TORSO_HW_S`, `HIP_HW`, etc.) removed — live in `anatomy_profiles.py`
- `_EMOTION_SPECS` stays here for now (face animation, not costume)

### `costume_pieces.py`
- All draw functions refactored to match new signature: `(frame, lm, anatomy, colors, gp_data)`
- Duplicate body-shape constants removed (replaced by anatomy dict)
- Registered in `draw_registry.py`

### `assemble_characters.py`
- `build_costume_variants()` replaced by `draw_look()` dispatch
- Reads `look` or `looks` key (with backward-compat shim for `costumes` during migration)
- Calls `resolve_anatomy(gen)` → `compute_landmarks(anatomy)` → `draw_look()`
- Frame assignment moved here from character JSON

### `characters_registry.json`
- All 9 characters updated: `costumes` → `look`/`looks`
- `gender` and `face_shape` added to each `gen` block
- Frame numbers removed from character entries

---

## Assembly Flow

```
characters_registry.json
       ↓
load_registry()
       ↓
for each character:
  resolve_anatomy(gen)                    → anatomy dict
       ↓
  compute_landmarks(anatomy)             → lm dict (all geometry positions)
       ↓
  for each look:
    for each view (front / side / quarter):
      draw_base_body(frame, lm, anatomy, gp_data)   ← refactored _draw_front/_draw_side/_draw_quarter
                                                       draws: head oval, neck, torso outline,
                                                       arms, legs, hands, shoes — shared by all humanoids
      draw_look(frame, lm, anatomy, look, gp_data)  ← piece registry dispatch (costume on top)
    for each emotion:
      draw_face(frame, lm, anatomy, emotion_spec, gp_data)  ← refactored face layer drawing
```

The anatomy dict flows through every pure function. `GpAdapter` is the only place Blender state is written. No module-level constants imported across files. No global state in draw functions.

---

## Face Presets — Reference Mapping

| Character | `face_shape` preset | Key visual differences |
|---|---|---|
| Sasha | `oval_sharp` | Pointed chin, arched brows, defined cheekbones |
| Trevor | `square_jaw` | Wide jaw, heavy brows, stubble line |
| Neil | `round_soft` | Rounder features, wide eyes, softer chin |
| Lynx | `angular_lean` | Angular jaw, narrow, smirk-ready |
| Auditor | `narrow_aged` | Narrow face, pinched brow, older geometry |
| Enforcer | `blank_visor` | No face geometry drawn — visor piece handles head |
| Syndicate | `oval_sharp` | Same base as Sasha, different expression register |
| Cryptolocker | n/a (bot archetype) | No face — full bot render path |

Note: a `hacker` reference image exists in `characters/hacker/` but the character is not in the current 9-character registry. If added, `angular_lean` is the correct preset.

---

## What This Does NOT Cover

- Animation clips (Phase 3) — TimeContext, Channel Blender Engine, ANIMATION_REGISTRY
- Bot template internals (Steve, Cryptolocker) — architecturally consistent but geometry is separate work
- Scene assembly, camera rigs, render profiles — unchanged
- Expression/emotion specs per character — all characters currently share `_EMOTION_SPECS`; per-character emotion styles are a future extension

---

## Success Criteria

After implementation, a full render of all 9 characters must show:

1. **Visually distinct silhouettes** — Sasha, Trevor, Neil, Lynx, Auditor are immediately differentiable by body shape alone
2. **Visually distinct faces** — each character's face shape reads correctly at the head-crop scale used in expressions renders
3. **Piece selection working** — adding or removing a piece name from the `pieces` array in the registry produces a visible change in the next render, no Python changes required
4. **Clean render of Steve** — bot pieces render via the same dispatch loop, not a separate code path
5. **Pure function contract enforced** — every registered draw function takes `(lm, params)` and returns `list[StrokeSpec]`. No function in `DRAW_REGISTRY` imports or touches `bpy` directly. `GpAdapter` is the only file allowed to call `add_polyline_stroke`.
6. **Unit-testable primitives** — at least the 5 most complex piece draw functions have passing tests that call the function directly with a dict and assert on the returned `StrokeSpec` list — no Blender, no mocking.
