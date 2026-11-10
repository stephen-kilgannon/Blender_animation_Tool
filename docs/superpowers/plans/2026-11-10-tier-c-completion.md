# Tier C Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish the Tier C quality lift. Every one of the nine characters passes the independent-scorer bar
(silhouette, turnaround and emotion averages ≥ 7.0, technical ≥ 8.0) and has six emotions that read distinctly.
Then merge `tier-c-quality` into `master`.

**Architecture:** Change the registry first and Python last, following the spec's change ladder. W1 (faces) is
finished by rung-1 value edits, one `enabled_by` extension that wires the dead `face.detail` keys, and a camera fix.
W2 and W3 are mostly rung 1–2 data work, each change gated by a blind pair. W4 adds the only new engine code:
per-emotion pose (`emotions.<E>.pose.targets`), pose-only emotions for the faceless characters, and screen glyphs
for steve. W5 is the scored checkpoint and the merge.

**Tech Stack:** Python 3.11 (pure `pipeline/draw/`), Blender 5.1 Grease Pencil v3 (only `adapter.py` and
`pipeline/*/infrastructure/` touch bpy), JSON Schema, pytest in `.venv`.

**Spec:** `docs/superpowers/specs/2026-10-21-tier-c-quality-lift-design.md`. Current state: `handoff.md` (local,
gitignored) and `docs/qa/tier-c-lift-result.md`.

## Global Constraints

- Change ladder, cheapest first; a rung needs the one above it shown insufficient: (1) `registry/characters/<name>.json`
  values, (2) a part in `registry/features|bodyparts|wardrobe`, with every character that uses it re-rendered,
  (3) a schema field plus generic engine code, (4) a new primitive.
- No per-character Python (`if name == ...`, character-keyed constants) in `pipeline/draw/`; no drawing constants
  outside the registry.
- Front IoU ≥ 0.85 and side IoU ≥ 0.84 for every character; the quarter view must keep interpolating.
- Goldens are regenerated only with a render review of the changed characters, committed in the same commit as that
  review's record.
- Scores count only from an independent scorer (a fresh subagent with `gp-visual-score`, the character's images and
  renders, no commit history). A shared-part change is kept only if it wins a blind pair on a majority of affected
  characters.
- Scoring uses the primary look (sasha `office`, everyone else `default`); sasha `field` must not regress.
- Character work starts with skills `gp-character-build` → `draw-engine-guardrails` → `face-construction` (faces) or
  `gp-character-design` (body).
- Edit character JSON in place, preserving formatting (no `json.dumps` re-dump).
- Rebuild in PowerShell with the CLAUDE.md fast-rebuild commands; judge a build by tracebacks, never the exit code.
- Long runs: at most 3 workers, in the background; never edit the registry while the suite runs.
- Branch `tier-c-quality`, no worktrees. CHANGELOG line with the short hash after every significant commit.
- Reviews are gates sized to the diff: Opus for the first pass on code or visual work, Sonnet for scoped re-reviews.

## Review Focus

1. **The emotion frames rebuild the body.** Once an emotion carries a pose, each emotion frame must key every layer
   with the posed body plus the face. A stale unposed body under a moved face breaks the frame. Pinned in Task 9.
2. **The emotion camera with tall hair or a lowered head.** The close-up must contain the hair top and the chin
   even when an emotion pose drops the head. Pinned in Tasks 3 and 9.
3. **A `face.detail` value of 0 or absent draws nothing**, and a styled feature still honours `enabled_by`. Pinned
   in Task 2.
4. **Characters with no emotion pose stay pixel-identical.** Neutral and every emotion without `pose` must produce
   the same goldens as before Task 9. Pinned in Task 9.
5. **The faceless schema rule.** cryptolocker and enforcer may declare pose-only `emotions` without `face`. A face
   transform in a faceless character's emotions must still be rejected. Pinned in Task 10.

---

## The tuning loop (used by every task marked LOOP)

1. Save "before": `cp -r renders/<name> renders/_<task>_before/<name>`.
2. Make the edit at the lowest rung that can do it.
3. Rebuild and render each affected character (CLAUDE.md fast rebuild); `scripts/contact_sheet.py <name>`.
4. Gates: `.venv\Scripts\python.exe -m pytest tests/test_character_migration.py tests/test_reference_metrics.py tests/test_draw_invariants.py -q`.
   All must pass.
5. Blind pair: build unlabelled A/B sheets (reference crop, front crop and `emotion_neutral` per version, in random
   order, with the key kept in the scratchpad). A fresh subagent gets only `gp-visual-score` and the sheets. Keep the
   change only on a majority. On a loss, revert and record it.
6. `scripts/regen_golden.py`. `git diff --name-only tests/golden/draw/` must list only the affected characters.
7. Record the vote and the gates in `docs/qa/tier-c-lift-result.md` under a new `##` section. Run the full suite in
   the background, logged to a file. Commit the goldens, registry and record together. Add the CHANGELOG line.

---

## W1 — finish faces

### Task 1: Open face items (rung 1, LOOP)

**Files:**
- Modify: `registry/characters/{sasha,trevor,auditor,lynx,neil,syndicate}.json`
- Modify: `registry/features/brow/sharp.json` (only lynx uses it)
- Record: `docs/qa/tier-c-lift-result.md`

- [ ] **Step 1:** lynx: thin the `sharp` brow to about half its current thickness by scaling the points' v-extent
  about the centreline. Keep the tail and the angle.
- [ ] **Step 2:** sasha and trevor: in `emotions.Neutral`, lower the inner brow ends (`brow.L.inner_dz` negative and
  mirrored) to give a slight squint. auditor: raise his inner ends. Check against each `characters/<name>/` front
  and expression images.
- [ ] **Step 3:** sasha: shrink the visible white under the iris, through `emotions.Neutral.eye.L.lid_cover` or the
  iris `dv` in `face.eyes`, whichever `face-construction` names as live.
- [ ] **Step 4:** neil: widen his eyes toward his reference's round stare (`face.eyes` width or `scale`; the brow
  must stay within the 1.05× eye-width cap).
- [ ] **Step 5:** syndicate: change `emotions.Happy` from an open grin to a tight one-sided smirk (`mouth.shape:
  "smirk"`, small corner lift, no open mouth).
- [ ] **Step 6:** Run the tuning loop on all six characters together. Use one blind pair per character and keep the
  winners per character.

### Task 2: Wire `face.detail` (stubble, lines, cleft chin, under-eye), rung 2–3

The dead keys `face/detail/stubble`, `face/detail/nasolabial` and `face/detail/under_eye` are listed in
`registry/measurement/dead_keys.json`. The spec says dead parameters are wired, not deleted.

**Files:**
- Modify: `pipeline/draw/face.py` (`_resolve_face_part` honours `enabled_by`, reusing `engine._gated`. Move `_gated`
  to a shared module, e.g. `pipeline/draw/gates.py`, if importing it from `engine` would be circular)
- Create: `registry/features/stubble.json`, `registry/features/nasolabial.json`,
  `registry/features/forehead_lines.json`, `registry/features/cleft.json`, `registry/features/under_eye.json`
- Modify: `registry/anatomy/humanoid.json` (`features` list), `registry/schemas/character.schema.json`
  (`face.detail` gets explicit numeric `forehead_lines` and `cleft` keys, minimum 0, maximum 1)
- Modify: `registry/characters/trevor.json` (stubble, nasolabial, forehead_lines),
  `registry/characters/auditor.json` (nasolabial, forehead_lines), `registry/characters/syndicate.json` (cleft),
  and set the others' unused values to 0 so they draw nothing
- Modify: `registry/measurement/dead_keys.json` (remove the three entries), the measurement vocabulary if a new
  feature needs its glob there (see the W1 step 3 lesson)
- Test: `tests/test_draw_face_detail.py`

**Interfaces:**
- Produces: every face feature part may carry `"enabled_by": "face.detail.<key>"`. The part is drawn only when
  that value is a positive number, and its line weight is multiplied by the value.

- [ ] **Step 1: Write the failing tests**

```python
def test_detail_feature_absent_when_value_zero(): ...      # trevor cfg with face.detail.stubble = 0 → no path sourced from features/stubble.json
def test_detail_feature_drawn_when_value_positive(): ...   # stubble = 0.6 → ≥1 path from features/stubble.json, all inside the skull outline
def test_detail_weight_scales_with_value(): ...            # stubble 0.3 vs 0.6 → line weight ratio 0.5
def test_styled_feature_honours_enabled_by(): ...          # a fixture style file with enabled_by is gated the same way
def test_detail_follows_emotion_anchors(): ...             # nasolabial moves with mouth anchor between Neutral and Happy
```

- [ ] **Step 2:** Run `.venv\Scripts\python.exe -m pytest tests/test_draw_face_detail.py -v`. Expected: FAIL
  (`features/stubble.json` not found).
- [ ] **Step 3:** Implement the gate in `_resolve_face_part`. Author the five feature files, each anchored to an
  existing anchor: stubble on the jaw, nasolabial on the nose and mouth, forehead lines on the brows, cleft on the
  jaw, under-eye on the eye. Shapes come from each character's reference face. Stubble is a `shading` or `patch`
  fill in a darkened skin role, not dots.
- [ ] **Step 4:** Run the new tests and `tests/test_dead_parameters.py`. Expected: PASS.
- [ ] **Step 5:** Run the tuning loop on trevor, auditor and syndicate. Confirm that the goldens of the other four
  humanoids do not move.

### Task 3: Emotion framing shows the whole head

Today `sprite_cameras` (`pipeline/character/domain/sprite_framing.py`) frames the close-up from figure-height
fractions (`_EMOTION_TOP_MARGIN`, `_EMOTION_SPAN`). Its top edge sits about 0.007 figure heights below `z_max`,
which clips the hair top.

**Files:**
- Modify: `pipeline/character/domain/sprite_framing.py`, `pipeline/character/infrastructure/assemble_characters.py`
  (the `_add_sprite_cameras` caller)
- Test: `tests/test_sprite_framing.py` (extend the existing framing tests)

**Interfaces:**
- Produces: `sprite_cameras(z_min: float, z_max: float, chin_z: float) -> dict`. The emotion camera spans `chin_z`
  to `z_max` (the hair top), padded by 10% of that span on each side, and is square.
  `chin_z(cfg: dict, registry_dir: str) -> float` gives the head joint's z minus half the head height, from
  `solve_skeleton`.

- [ ] **Step 1: Failing tests:** `test_emotion_camera_contains_hair_top_and_chin` checks every faced character's
  camera bottom < `chin_z` and top > `z_max`. `test_emotion_camera_is_head_sized` checks
  `ortho_scale < 0.5 * (z_max - z_min)`.
- [ ] **Step 2:** Run them. Expected: FAIL on the hair top.
- [ ] **Step 3:** Implement. Leave the front, side and quarter cameras unchanged.
- [ ] **Step 4:** Run them and `tests/test_character_migration.py`. Expected: PASS.
- [ ] **Step 5:** Rebuild all nine and inspect every `emotion_*.png`: the whole head and hair are visible, with no
  clipping. Commit and add the CHANGELOG line.

### Task 4: W1 scored checkpoint

- [ ] **Step 1:** Run `scripts/contact_sheet.py --all`.
- [ ] **Step 2:** One independent scorer scores the seven humanoids (four categories each) against `gp-visual-score`.
- [ ] **Step 3:** Record the W1 checkpoint table beside the 2026-10-21 baseline in `docs/qa/tier-c-lift-result.md`,
  with each character's top three remaining gaps. These lists seed W3. Commit.

## W2 — arms, hands and sleeves

### Task 5: Full-length hoodie sleeves with cuffs (rung 2, LOOP)

lynx and neil are the only users of the `hoodie` type.

**Files:** `registry/wardrobe/hoodie.json` (or the file their `hoodie` part resolves to), and the hoodie params in
`registry/characters/{lynx,neil}.json`.

- [ ] **Step 1:** Extend the sleeve to the wrist joint and add a cuff band at the wrist in the hoodie colour,
  slightly darker. The skin forearm must stay inside the sleeve; `tests/test_draw_invariants.py` already polices the
  upper arm, so extend that test to the forearm for sleeve-to-wrist garments.
- [ ] **Step 2:** Run the tuning loop on lynx and neil.

### Task 6: Forearms and hands at believable size (rung 1–2, LOOP)

- [ ] **Step 1:** For each humanoid, measure the hand length against the head height in `characters/<name>/` front
  and turnaround images. A believable adult hand is about 0.7–0.8 head heights. Compare with the render.
- [ ] **Step 2:** Fix with the `hands` block and the forearm `anatomy.girths` per character (rung 1). Use
  `registry/bodyparts/hand.json` only if the shape itself fails at turnaround scale; that makes it rung 2, judged on
  all seven humanoids.
- [ ] **Step 3:** Run the tuning loop on every character changed.

### Task 7: Remove elbow seams where the reference has none (auditor, syndicate)

**Files:** the wardrobe file that draws the elbow seam (find it with `grep -n elbow registry/wardrobe/*.json`), and
`registry/characters/{auditor,syndicate}.json`.

- [ ] **Step 1:** Gate the seam part with `"enabled_by": "style.elbow_seam"`. Set `style.elbow_seam: 1` on every
  character whose reference shows the seam, and leave it absent for auditor and syndicate. Add the key to the
  schema.
- [ ] **Step 2:** Test `test_elbow_seam_gated` in `tests/test_draw_invariants.py`: there is no seam path for
  auditor or syndicate, and there is one for each character that sets the key.
- [ ] **Step 3:** Run the tuning loop on every character using that garment.

### Task 8: W2 scored checkpoint

Run the same steps as Task 4, for all nine characters. Commit.

## W3 — per-character identity

### Task 9–17 template: one character per task, worst first (LOOP)

Order: **syndicate, lynx, neil, enforcer, sasha, auditor, trevor, cryptolocker, steve**. Before each task, re-sort
the remaining characters by their latest checkpoint score.

For each character:
- [ ] **Step 1:** Take the character's top gaps from the latest checkpoint. Known going in:
  - syndicate: head and jaw, a wider chin, a brow that sweeps further out (needs a reasoned change to the eye-width
    cap, recorded in the result doc).
  - trevor: a broad, square jaw; his crown is too tall and narrow; his temple strands hang like dreads.
  - lynx: her fringe covers too much of the eye; the crown has no upward flick; the nape locks are short; her neck
    top shows in front.
  - enforcer: the helmet's head ratio.
- [ ] **Step 2:** Fix each gap at the lowest rung, one blind pair per change, per the loop.
- [ ] **Step 3:** The independent scorer re-scores the character. The task is done when all four categories meet
  the bar, or after three loop rounds without a gain. In that case, record the blocker and its rung, and move on.

*(Task numbers 9–17 are the nine characters, in order. W4 tasks are numbered from 18.)*

## W4 — emotion range

### Task 18: Per-emotion pose (rung 3)

**Files:**
- Modify: `registry/schemas/character.schema.json`. `emotions.<E>` accepts an optional `pose` object holding
  `targets`, with the same schema as top-level `pose.targets`.
- Modify: `pipeline/draw/face.py` (`resolve_emotion` ignores the `pose` key when validating feature names),
  `pipeline/draw/engine.py`, `pipeline/character/infrastructure/assemble_characters.py`
- Test: `tests/test_draw_emotion_pose.py`

**Interfaces:**
- Produces: `emotion_cfg(cfg: dict, emotion: str) -> dict` in `pipeline/draw/engine.py`. It returns a copy of
  `cfg` whose `pose.targets` is the base targets updated joint-by-joint with `emotions[emotion].pose.targets`, or
  `cfg` unchanged when the emotion has no pose. Assembly builds each emotion frame from
  `build_paths(emotion_cfg(cfg, e), first_look, "front")` plus the matching face paths.

- [ ] **Step 1: Failing tests:**
  - `test_emotion_pose_moves_joint` (Defeated with a head `dv` of −0.1 lowers the head joint and the face anchors
    together)
  - `test_emotion_without_pose_is_identity` (`emotion_cfg(cfg, "Happy") is cfg` when no pose)
  - `test_unposed_goldens_unchanged` (every existing emotion golden still matches)
  - `test_emotion_frame_rebuilds_body` (bpy-mocked: the five non-neutral frames each apply their own body specs)
  - `test_posed_emotion_stays_in_emotion_camera` (Task 3's containment check holds with the pose applied)
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement `emotion_cfg` and the assembly loop change.
- [ ] **Step 4:** Run them plus `tests/test_draw_invariants.py`. Expected: PASS.
- [ ] **Step 5:** Author `pose` for the five non-neutral emotions of each of the seven humanoids:
  - Angry: shoulders up, head forward.
  - Stressed: shoulders raised, hands toward the chest.
  - Happy: chest up.
  - Focused: head forward and down slightly.
  - Defeated: head and shoulders down.

  Keep the values small enough that the front IoU gate still holds on Neutral (it is untouched).
- [ ] **Step 6:** Run the tuning loop. The blind pair compares the emotion row before and after, and the scorer
  judges whether the emotions read distinctly.

### Task 19: Pose-only emotions for cryptolocker and enforcer, with visor glow (rung 3)

**Files:** `registry/schemas/character.schema.json` (allow `emotions` without `face` when every emotion holds only
`pose` and optional `glow`), `pipeline/draw/engine.py` (with `emotion` set and no `face`, return no face paths),
`pipeline/draw/materials.py` (`emotions.<E>.glow`, a number from 0 to 2, multiplies the glow material's
strength for that frame), `assemble_characters.py` (emotion frames for faceless characters), and
`registry/characters/{cryptolocker,enforcer}.json`.

- [ ] **Step 1: Failing tests:**
  - `test_faceless_emotions_accept_pose_only`
  - `test_faceless_emotion_with_face_transform_rejected` (`brow.L` under enforcer `Angry` raises)
  - `test_faceless_emotion_frames_built` (six frames)
  - `test_enforcer_glow_varies_by_emotion`
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement. Then author six poses per character, plus enforcer's glow values (Angry 1.6,
  Defeated 0.4, and so on).
- [ ] **Step 4:** Run the tests. Expected: PASS. Then run the tuning loop on both characters.

### Task 20: steve's screen face (rung 3)

**Files:**
- Create: `registry/features/screen/{neutral,angry,stressed,happy,focused,defeated}.json`. Each holds glyph parts
  (eyes and mouth) in the chassis screen's local frame: u and v in [−1, 1] across the screen panel.
- Modify: schema (bot `emotions.<E>` = `{"screen": <glyph name>, "pose"?: ...}`), `pipeline/draw/engine.py`
  (bot emotion path), `assemble_characters.py`, `registry/characters/steve.json`
- Test: `tests/test_draw_screen_face.py`

**Interfaces:**
- Produces: `build_screen_paths(skeleton: Skeleton, screen_part: dict, glyph_doc: dict, view: str) -> list[Path]`
  in `pipeline/draw/face.py`. Glyphs map into the screen panel's projected rectangle and draw in the `glow` role.

- [ ] **Step 1: Failing tests:**
  - `test_each_glyph_inside_screen_panel` (all six, front view)
  - `test_glyphs_differ_per_emotion` (each pair differs)
  - `test_unknown_glyph_lists_known`
  - `test_steve_neutral_turnaround_golden_unchanged`
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement, then author the glyphs. Simple, readable shapes: arcs for happy, slanted bars for
  angry, wavy for stressed, narrowed for focused, drooped for defeated.
- [ ] **Step 4:** Run the tests. Expected: PASS. Then run the tuning loop on steve.

## W5 — final checkpoint and merge

### Task 21: Final scoring, docs, GUI check, merge

- [ ] **Step 1:** Rebuild all nine from clean (`pipeline/build_all.py` from PowerShell). There must be 0
  tracebacks; every render is present.
- [ ] **Step 1b (spec goal 3, no dead parameters):** Resolve every remaining entry in
  `registry/measurement/dead_keys.json`. Wire a key where the spec wants it; otherwise delete the unused value from
  the character or anatomy file. Leave an entry only with a recorded reason the user has signed off.
- [ ] **Step 2:** Run the full suite in the background, logged. Every test must pass.
- [ ] **Step 3:** The independent scorer scores all nine. Record the final table in
  `docs/qa/tier-c-lift-result.md`. Any character below the bar is listed with its blocker; that is a human call,
  not a silent pass.
- [ ] **Step 4:** Open sasha's and steve's `.blend` files in the Blender GUI (MCP). Step through the turnaround and
  emotion frames to confirm.
- [ ] **Step 5:** Update CLAUDE.md Phase Status with a Tier C entry, the CHANGELOG and memory.
- [ ] **Step 6:** Run an Opus whole-branch review, then `superpowers:finishing-a-development-branch` to merge
  `tier-c-quality` into `master`.

---

## Outside this plan

The measurement tasks M10, M11 and M13 continue under `docs/superpowers/plans/2026-10-21-reference-measurement.md`.
M11 is waiting on the user to tick `user_reviewed` on four annotations. The fitter is not used for Tier C until
identifiability is re-run for the new face units.
