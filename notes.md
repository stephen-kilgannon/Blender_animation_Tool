claude --resume 44bdcb50-1447-4984-b378-19aa7521b891

# Render Quality Fix Notes

---

## Known Pipeline Bugs

### 1. Color Darkness (all 9 characters)

All GP material fill colors render ~4x too dark — fills appear near-black against the grey background.

**Hypothesis:** EEVEE world/ambient light is too dim.

**Fix options (try in order):**
- In `render_batch.py`, increase `world.color` to a brighter value (e.g. `(1.0, 1.0, 1.0, 1.0)`) or add a sun lamp before rendering
- If lighting isn't the root cause, pre-brighten the fill color hex values in `gen_humanoid_template.py` and `gen_bot_template.py` to compensate

**Affected files:** `pipeline/render_batch.py`, `pipeline/gen_humanoid_template.py`, `pipeline/gen_bot_template.py`, `pipeline/gen_heavy_mech_template.py`

---

### 2. Steve (bot companion) Camera Framing

Steve's CRT head + wheel base geometry sits at a different Z height and scale than humanoids. The shared orthographic camera (Z=2.5, ortho_scale=7.0) cuts the character off — only the top half is visible.

**Fix:** In `pipeline/render_batch.py`, add bot-specific camera position and ortho_scale values. Key on character archetype or `bot_class: "companion"` from the registry to switch camera settings before rendering.

**Affected files:** `pipeline/render_batch.py`

---

### 3. Cryptolocker (heavy mech) Camera Framing

Same problem as Steve but more severe — the heavy mech template (safe-chassis body + industrial-lock head) was built independently and never had cameras tuned to its geometry. The character is almost entirely out of frame.

**Fix:** Same approach as #2 — add `bot_class: "heavy_mech"` camera settings in `render_batch.py` with appropriate ortho_scale and camera Z to fit the larger geometry.

**Affected files:** `pipeline/render_batch.py`

---

## Reference vs Render Comparison

### Sasha
- **Expected:** Professional woman, dark navy suit + light blue shirt, visible skin tone, bob haircut, heeled shoes, lapels/buttons/pocket details visible
- **Actual:** Correct silhouette shape, but all fills near-black — no color differentiation between blazer, shirt, skin, or shoes. Hair reads as a dark blob.
- **Gap:** Color (critical). Once lighting is fixed this should be closest to target.

### Trevor
- **Expected:** Biker — black leather jacket open over grey t-shirt, torn jeans, boots, wide tousled hair, hands-on-hips confident pose, stocky build
- **Actual:** Generic humanoid standing in A-pose, hat/hair blob, no jacket vs shirt differentiation, build identical to others
- **Gap:** Pose (arms down not on hips), tousled hair not reading as distinct from other hairs, leather jacket detail lost, build not noticeably broader

### Neil
- **Expected:** Lanky, anxious — grey hoodie, dark jeans, sneakers, thick glasses, messy hair, wide eyes
- **Actual:** Identical silhouette to Trevor render. No glasses, no hoodie kangaroo pocket visible.
- **Gap:** Glasses entirely missing from render (accessory not attaching or not visible at this scale), hoodie vs jacket reads the same, lean build not distinct

### Lynx
- **Expected:** Dark hoodie + cargo pants, undercut hair (long one side, short other), smirk, lean athletic
- **Actual:** Same generic silhouette as Neil/Trevor. Distinctive undercut not readable.
- **Gap:** Hair style not distinguishable from other characters at render resolution

### Steve (bot)
- **Expected:** CRT TV head with antennae, metal box torso with stickers + glowing cyan button, mechanical claw arms, single large wheel, cyan/teal colour scheme, smiley face on screen
- **Actual:** Out of frame. Wrong colour (maroon/purple). Character concept entirely lost.
- **Gap:** Framing (critical), colour completely wrong, no expression, no stickers/detail

### Enforcer
- **Expected:** Red (#DC143C) rigid humanoid suit, blank matte-black visor, "Anti-Steve" silhouette, no secondary motion, projects red "Access Denied" symbol
- **Actual:** Dark grey humanoid with rectangular head box. No red at all.
- **Gap:** Colour completely wrong — should be striking red, not grey. This is the most visually distinctive corp character and reads as nobody.

### Cryptolocker
- **Expected:** Massive safe-like box body on heavy legs, magenta (#FF00FF) encryption cage, latches + industrial details, dark chassis
- **Actual:** Dark green blob, out of frame.
- **Gap:** Colour wrong (green vs magenta), framing critical, safe aesthetic lost entirely

### Syndicate
- **Expected:** Power Suit #111111 (near-black), confident smirk, professional predator lean stance, casual but threatening
- **Actual:** Generic humanoid, similar to Neil/Trevor/Auditor. Actually the near-black may be correct given colour issue — hard to tell.
- **Gap:** Pose (should be lean/casual not A-pose), looks identical to other humanoids

### Auditor
- **Expected:** Grey shirt, dark tie, compliance shield accessory (physically blocking posture), glasses, never looks directly at camera, extremely slow rhythmic movement implied
- **Actual:** Generic humanoid with some equipment at feet. No tie detail, no shield.
- **Gap:** Compliance shield should be a prominent prop in front of character, tie/shirt detail lost

---

## Additional Suggestions

### 4. Character Differentiation — All Humanoids Look Identical
All 6 humanoid characters render with the same silhouette and no visible distinguishing features. Without colour and accessories working, Trevor, Neil, Lynx, Syndicate, and Auditor are indistinguishable.

**Root cause:** Hair library append may not be attaching correctly in the assembled .blend files (or the appended hair objects have the same dark colour issue). Accessories (glasses for Neil/Auditor) are not visible at render resolution.

**Fix:** After fixing colour, verify hair objects are actually present in assembled .blends by opening one in Blender GUI. Consider increasing accessory scale so glasses/props read at small render sizes.

### 5. Corp Colour Palette Completely Wrong
The reference model sheet defines two distinct palettes:
- **Crew:** Cyan, Navy, Construction Orange
- **Corp:** Magenta, Crimson, Terminal (dark)

Enforcer should be **red/crimson**, Cryptolocker **magenta**, Syndicate **near-black**. Currently all corp characters render in the same dark grey as the crew. Check that `assemble_characters.py` is correctly applying the `costumes` colour block from the registry to the corp characters' materials.

### 6. Pose — All Characters in A-Pose
References show character-specific poses (Trevor hands on hips, Syndicate casual lean, Enforcer rigid upright). All renders show a neutral A-pose regardless of character.

**Note:** This is a design gap, not a bug — the procedural template uses one pose. Fixing this would require per-character armature poses baked into the assembly step. Low priority vs colour and framing.

### 7. Detail Level vs Reference
The references are fully illustrated characters with clothing wrinkles, anatomical detail, and textured surfaces. Our GP output will always be a simplified procedural approximation — that's expected and fine. The goal is correct colour blocking, correct hair silhouette, and correct key prop presence (shield, glasses, antennae), not photorealism.

---

## Fix Order

1. **Colour/lighting** — unlocks honest assessment of everything else
2. **Bot camera framing** (Steve + Cryptolocker together)
3. **Verify hair library attachment** — open assembled .blend in GUI, confirm hair objects present
4. **Corp colour palette** — check assemble_characters colour application for corp archetype
5. **Accessory scale/visibility** — glasses etc. need to read at render resolution
