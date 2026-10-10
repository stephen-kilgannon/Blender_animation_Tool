# Primitive Draw Engine — Plan Overview & Tracker

> **For agentic workers:** This is the **index**, not an executable plan. Pick the
> phase plan for the phase you are executing and read it end to end. Use
> superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to run it task-by-task.

**Goal:** Replace the hardcoded `gen_humanoid_template.py` + `costume_pieces.py` drawing
model with a registry-driven primitive draw engine that reaches on-model flat-shade
fidelity against the reference art in `characters/<name>/`.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md)

**Architecture:** A new `pipeline/draw/` package — 3D skeleton solver → eight pure shape
primitives → engine that resolves registry looks → compositor that assigns layers, line
weights and material roles → the existing `GpAdapter` (the only module importing `bpy`).
Strangler migration behind a per-character `"engine"` flag that the last phase deletes.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3 (`bpy`), pytest 9.0.3 with a
`MagicMock` bpy fixture (`tests/conftest.py`), `jsonschema` as a venv-only dev dependency,
numpy + Pillow for reference metrics.

---

## Phase plans

**Project complete.** All six phases landed. Result:
[`docs/qa/phase-6-result.md`](../../qa/phase-6-result.md).

| Phase | Plan | Deliverable | Status |
|---|---|---|---|
| 0 | [phase-0-debt-purge](2026-09-20-primitive-draw-engine-phase-0-debt-purge.md) | Dead code gone, shims gone, debt ratchet tests in place | ✅ Done — 640 tests pass, 967 lines deleted across the branch (net −483) |
| 1 | [phase-1-skeleton-primitives-engine](2026-09-20-primitive-draw-engine-phase-1-skeleton-primitives-engine.md) | Pure-Python core: skeleton, 8 primitives, engine, golden path lists | ✅ Done — 1000 tests pass, 111/104/111 paths per view (front/side/quarter) |
| 2 | [phase-2-compositor-sasha-front](2026-09-20-primitive-draw-engine-phase-2-compositor-sasha-front.md) | Compositor, adapter fixes, palette roles, schema; **sasha front view to the bar** | ⚠️ Done with deferrals — 1222 tests pass, sasha front IoU 0.855; palette, shoulder/head and Tier C wait on Phase 4 hair and face (see findings) |
| 3 | [phase-3-side-quarter-views](2026-09-20-primitive-draw-engine-phase-3-side-quarter-views.md) | Sasha side + quarter; ~60 per-view functions deleted | ✅ Done — 1315 tests, front IoU 0.8555, side IoU 0.8471 (gate 0.84), gen_humanoid_template down to 796 lines, decision: GO (Tier C re-scored after Phase 4 hair and face; see findings) |
| 4 | [phase-4-face-rig-emotions](2026-09-20-primitive-draw-engine-phase-4-face-rig-emotions.md) | Nine-feature face rig, emotions as transform data, all six frames | ⚠️ Done with deferrals — 1619 tests, front IoU 0.8718, side 0.8479, both front hair xfails lifted; emotions 7.03 (at the bar), technical 7.5 (< 8.0), views unchanged; side palette strict xfail (see findings) |
| 4.5 | [phase-4-5-shape-pass](2026-10-04-primitive-draw-engine-phase-4-5-shape-pass.md) | Sasha body/garment shape pass and four face blockers before Phase 5 | ⚠️ Done, Tier C not lifted, merged into master 2026-10-04 — 1712 tests, 0 xfailed, front IoU 0.8610, side 0.8636, side palette xfail lifted (metric fix); independent Tier C 5.5 / 5.2 / 6.5 / 6.5, all FAIL; GO condition still not met, Phase 5 go/no-go is a human call (see findings) |
| 4.6 | [phase-4-6-shoulders-collar](2026-10-04-primitive-draw-engine-phase-4-6-shoulders-collar.md) | Sasha sloped shoulders, skin inside the sleeves, shirt collar, blind three-scorer checkpoint | ⚠️ Done, merged into master 2026-10-04, checkpoint FAILS on its absolute criterion — 1744 tests, front IoU 0.8511 (margin 0.0011), side 0.8760, palettes 35.96 / 33.20; pairwise 18/18 for the change, but mean front silhouette 5.83 / turnaround 5.67 against 7.0 / 6.25; no collar band change; does not block Phase 5 Tasks 1–3 (see findings) |
| 5 | [phase-5-nine-characters](2026-09-20-primitive-draw-engine-phase-5-nine-characters.md) | Remaining 8 characters migrated | ✅ Done, merged into master 2026-10-10 — all 9 migrated, 2649 tests pass (17 skipped), 66 golden files; every character passes Tier A and B; Tier C below the bar for all, non-blocking by ruling (see findings) |
| 6 | [phase-6-final-gate](2026-09-20-primitive-draw-engine-phase-6-final-gate.md) | Legacy path deleted, `"engine"` flag deleted | ✅ Done, on branch `phase-6-final-gate` (not merged) — 7,697 lines deleted, 2375 tests pass (17 skipped, structural), every render pixel-identical (114 of 114) |

Update the Status column as phases land. Phase 3 is deliberately early — view-aware
primitives are the riskiest assumption in the design, and it must fail with one character
migrated, not eight.

---

## Phase 6 findings carried forward

**Result (Task 9, 2026-10-10).** The legacy drawing path is gone and a from-scratch build reproduces all 114 baseline
renders pixel for pixel (hashed by pixel data, because Blender stamps a date into each PNG). Beyond the plan's list,
the deletions exposed and removed the hair/props/build-variant path, the stale `characters/characters_registry.json`,
`CreateCharacterOperator` and the bot camera override. Details and the rulings: `docs/qa/phase-6-result.md`.

**Open, carried into whatever comes next:**
- The colour validators (`validate_colors.py`, `validate_blend_colors.py`) and `iterate_quality`'s colour step read
  the top-level `colors` block the schema now forbids, so they validate nothing; Tier B supersedes them.
- The remaining Phase 1 operators (emotion shape keys on a MESH, sprite cameras, VFX link) are mesh-era.
- The debt ratchet counts a test import as reachability, so dead modules that keep their tests pass it.
- 17 structural skips remain (faceless and bot gates); the plan's "no skips" exit criterion was ruled not to apply.
- Tier C below the bar for every character (unchanged; Phase 6 changes no geometry).

## Phase 5 findings carried forward

**Result (Task 11, 2026-10-10).** All nine characters render through `pipeline/draw/`; the legacy path has no users.
syndicate was first paused (front IoU 0.665 against a soft three-quarter model-sheet crop), then migrated against the
user's new clean front art, which redesigned him as a man in a crimson overcoat. cryptolocker's head_count moved 7.4
→ 7.45 so all eight humanoids have distinct head counts; the six humanoids with faces have distinct face and emotion
blocks.

| Character | head_count | front IoU | side IoU | Notes |
|---|---|---|---|---|
| sasha | 6.0 | 0.8562 | 0.8768 | margin 0.0062 after the P2 mask |
| trevor | 7.4 | 0.8888 | 0.8716 | tousled hair, angular head, stubble |
| neil | 7.74 | 0.8826 | 0.8549 | |
| lynx | 6.92 | 0.9082 | 0.8750 | |
| auditor | 6.84 | 0.8890 | — | front reference only; depth band |
| steve | 5.0 | 0.8587 | 0.8596 | bot archetype |
| cryptolocker | 7.45 | 0.8715 | — | masked humanoid, new art (`3e29a8f`) |
| enforcer | 8.0 | 0.8677 | — | faceless armoured humanoid, new art |
| syndicate | 7.85 | 0.8656 | — | new art (crimson overcoat) |

**Plan departures, each ruled during the phase:**
- cryptolocker was a bot in the plan; the user's new art made him a hooded human in a Guy Fawkes mask.
- A humanoid now declares `face` and `emotions` together or not at all (`88c6454`); only the `FACELESS` humanoids
  (cryptolocker, enforcer) may omit them.
- Enforcer's visor needed no palette role: in the new art it is black and only the HUD is red (`hair` and `glow`).
- Reference art for cryptolocker and enforcer is the user's clean white-background `front.png` (`33b1eb9`); the
  model sheet is deleted, and the hand mattes built for the interim scene art were reverted.
- The bot path ran before cryptolocker; steve shares the humanoid layer stack, weight classes and roles.

**Open, carried into the next phase:**
- **Tier C is below the bar for every character** (roughly 5–6.5 per category); the landing rule made it
  non-blocking. The common caps are the rectilinear body (box torso, tube limbs), small hands and flat details.
- **No independent review** of the Task 7–10 commits (self-scored Tier C, one pass each).
- **Exit criteria not met:** Tier C; 17 skips remain (per-character side gates for characters without side art).
- Enforcer's head ratio is the tightest proportion (−10.9% of ±12%): the default skull is a fixed 1.0 × 0.84 blob
  that the helmet must cover, so a smaller head needs a smaller head style, not a smaller helmet.
- Role-vocabulary stretches, documented per character: steve's casing on `skin`, cryptolocker's mask on `shirt` and
  hood void on `hair`, enforcer's visor on `hair` and silver logo on `iris`.
- The per-view filter share is near its 25% cap; new pieces should prefer per-view point dicts to `views` filters.

## Phase 5 Tasks 1–3 findings carried forward

**What landed** (branch `phase-5-nine-characters`, commits `99663c2` to `db986b5` plus the final-review fix pass; not
merged):
- Task 1: `scripts/measure_character.py` (`measure_proportions` with Tier B's neck row, `measure_palette`),
  `scripts/migrate_character.py` (scaffold: head count and widths in sasha's units, ×6.0/5.65; legacy proportions
  kept when the reference is a model sheet with no isolable figure), per-character render gates, and the per-role
  colour gate `role_colour_distances` with `ROLE_COLOUR_MAX` 96.8 (midpoint of sasha 41.74 and auditor 151.90).
- Task 2: sasha-specific anatomy moved from `registry/anatomy/humanoid.json` into `sasha.json` (resolved anatomy
  identical but for the legacy-only `brow_weight`); the archetype carries neutral widths and girths; schema requires
  `head_count`, `head_h`, `widths`, `girths`. Phase 4.6's shared-file values were classified, none moved
  (`docs/qa/migration-plan.md`).
- Task 3a: emotion frames 2–6 key every layer; the body at an emotion frame is the first look's front body.
- Task 3b: `pose.targets` in `solve_skeleton`, wired through `engine.build_paths` and `assemble_characters`.
- Task 3c: **trevor migrated**, five wardrobe pieces, an optional `trousers` palette role, and right-facing side
  references mirrored (`SIDE_FACES_RIGHT`). Log: `docs/qa/migration-trevor.md`.
- Final-review fix pass: scaffold tests read legacy files frozen under `tests/fixtures/legacy/` (scaffold takes an
  optional `cfg`); every migrated character gets sasha's palette ceiling and proportion tolerance, front and side.

**Numbers.** trevor: front IoU 0.8950, side 0.8725, palettes 13.03 / 15.32, worst role colour 22.6 (skin); Tier C
silhouettes 5.67, turnarounds 5.17, emotions 6.17, technical 6.50, every category below its bar and non-blocking
under the Task 3 ruling. sasha unchanged: front 0.8511 (margin 0.0011), side 0.8760, palettes 35.96 / 33.20. Suite
1938 passed, 29 skipped.

**Carried forward.**
1. **The human call after Task 3** (`docs/next_session_prompt.md`): Tasks 4–10 go/no-go, the remaining shape items,
   and whether a new outline primitive is needed. Sasha and trevor both sit near 5–6.5 in every Tier C category.
2. **What caps trevor:** shared bob hair (`hair.json` scales uniformly), a shared skull with no consumer for
   `jaw_width` or `detail.stubble`, one pose for every view (`pose.targets` has no per-view form), the rectilinear
   body, and the shared hanging-hand blob.
3. **Side IoU is a regression floor, not an identity gate.** With right-facing references mirrored, trevor's and
   neil's side references score 0.8609 against each other (gate 0.84). The front gate discriminates for trevor
   (closest unrelated 0.6118), but neil's and lynx's front references score 0.8725 against each other.
   `docs/qa/tier-b-baseline.md`, "Revision — Phase 5 final review".
4. **Must land before Task 6: the render background is inside `load_mask`'s key band** (#7C7C7C, tol 28). It keys
   out auditor's #8A8A7A / #7A7A7A and steve's #8B8B7A, made trevor's tee darken from #6B6C66 to #5C6254, and
   `role_colour_distances` silently drops a masked role. Any fix moves every Tier B number.
   `docs/qa/migration-plan.md`, "Must land before Task 6".
5. **Three plan conflicts** (`docs/qa/migration-plan.md`): cryptolocker is a bot ordered before Task 10's bot path;
   enforcer has no face but the gate wants six emotions; Task 8's look-level `colors` is a schema error.
6. **Traps for the next migration:** `pose.targets` do not carry child joints (target `hand` with `wrist`);
   `anatomy.offsets` mirror x for `.L` joints but targets do not; `boots_combat` needs trevor's toe offset to hide the
   shared foot tube; `trousers` is optional and sasha's `trousers_slim` and `cargo_trousers` still use `suit` (lynx and
   syndicate reuse them); steve's `side.jpeg` faces right but is not in `SIDE_FACES_RIGHT` (Task 10).
7. **Deferred minors** (ledger): "not sasha" thresholds are slack; scaffold loads the humanoid archetype for bots;
   mixed LF/CRLF in edited test files; `test_each_emotion_frame_differs_from_neutral` is trivially true; the emotion
   face test repeats production setup; the unmoved-right-arm assertion filters by x > 0; targets apply in dict
   order; the schema does not check that a target anchor names a real joint; every draw `.blend` gains unused
   trousers materials and shifted line slot indices; left-facing profiles are a comment, not a test; widths and girths
   keys are not name-checked by the schema; no posed-character emotion-frame test.

Open from earlier phases and unchanged: Phase 4.6 findings 1, 3–7, 9, 10 (finding 8 was classified by Task 2).

---

## Phase 4.6 findings carried forward

**What landed.** Four tasks on sasha's shoulder line, in shared registry and primitive code:
- `segments.shoulder_drop_frac`, tube `cap_a`, sleeve `head_cap`, and a panel collar point at the neck for
  shoulder-origin panels (all defaulting to the old output, goldens unchanged at the time);
- panel `collar_rise` (head units, profile included; a negative value raises ValueError, as does a rise on a non-shoulder panel or one that reaches the chin), 0.25 on sasha's `blazer` and `shirt_v`, which
  starts the shoulder slope above the neck joint and shortens the neck in front, quarter and side;
- the skin upper arm narrowed to sit inside every sleeve, pinned by a new invariant test, which removed the outline
  past the front sleeves; flat sleeve heads with a no-puff invariant;
- a fix for a field-vest regression (`field_vest` rise 0.03, `shirt_collar` rise 0), office output unchanged;
- Task 3: **no collar band change**; the best attempt read as a neck brace.

Suite 1744 passed after the final-review fix wave (1742 at the checkpoint). Tier B (office): front IoU 0.8511 (gate 0.85), side 0.8760 (0.84), front palette 35.96, side 33.20
(54.21). The log is `docs/qa/sasha-shoulders-collar.md` (rows 0-11, Task 3, the checkpoint and the GUI check).

**The checkpoint FAILS on its absolute criterion.** Three blind opus scorers preferred the after image in all six
office pairs (18 of 18), but the mean front silhouette is 5.83 and the mean front turnaround 5.67, against the rule's
7.0 or 6.25 (Phase 4.5: 6.0 and 5.5). Category means: silhouettes 5.39, turnarounds 5.00, emotions 6.47, technical
6.60, all below the bar. The change is real and sits inside the absolute scores' noise: the scorers name many
independent caps, so fixing one does not move a category. Per the plan this does not block Phase 5 Tasks 1-3; it is
evidence for the human call after trevor. The derived-views GO condition is still not met
(`docs/qa/derived-views-decision.md`, "Phase 4.6 re-score").

**Resolved.** Phase 4.5 finding 2's flat shoulder shelf and the skin outline past the front sleeves (office look); the
long neck in office front, quarter and side.

**Carried forward.**
1. **Scorer-named caps (all three scorers):** the rectilinear body (box torso, no waist, tube arms with hard elbow and
   wrist seams, column trousers, feet that read as boots); the side jacket back's shade band reading as a separate
   slab; quarter arms merged into the torso and a ring artifact at the face edge; lapels as floating lozenges; a
   chin-shadow band over the neck outline in the emotion frames; brown hair ink against black elsewhere; emotions
   face-only with no head or shoulder change.
2. **Front IoU margin is 0.0011** (0.8511 against 0.85). Any neckline, shoulder or sleeve change must re-check it first.
3. **The shoulder drop is opposite in sign to the measurement.** Measured against the raised collar, the reference's
   shoulder tip implies `shoulder_drop_frac` -0.021; the shipped 0.03 resolves a conflict in `shoulder_slope`, which
   sets both the front shoulder width and the profile's shoulder depth. A profile-only shoulder depth (Python) would
   remove the conflict. No test pins the neck staying visible in profile at rise 0.25 (the occlusion pass hides it
   above about 0.27).
4. **Squared sleeve tips** (a short flat about 0.13 head at the sleeve head; the implementer's own finding, not
   scorer-named), and **the notch where the sleeve meets the yoke**, which all three scorers still named.
5. **Collar spikes** at the neck in front (one scorer also in quarter and field).
6. **The field look was not tuned.** `shirt_collar` has no `collar_rise`, so the field look keeps the long neck and
   flat shoulders, and the scorers noticed; the field side heel still floats.
7. **The shirt collar's real causes (Task 3):** the raised shirt and jacket panels' collar points meet at the centre
   top (`shirt_v` has `open_front` 0.0), so a band with `wrap` sag hides its centre and a flat one becomes a bar; the band's width comes
   from the `neck` joint girth (half 0.225), wider than the drawn neck tube (half 0.184); and the band is the same
   colour (`shirt`) as the shirt panel. None is reachable through `width`, `rise` or `wrap`.
8. **Shared-file values Phase 5 Task 2 must classify** as shared or sasha's own (sasha is the only draw character, so
   they were set on her):
   - `registry/anatomy/humanoid.json`: `segments.shoulder_drop_frac` 0.03; `primitive_defaults` tube `cap_a`
     "flat", panel `collar_rise` 0.0, sleeve `head_cap` "flat";
   - `registry/bodyparts/arm.json`: upper arm `girth_a` 0.22 to 0.13, `taper` 0.92 to 0.90;
   - `registry/wardrobe/blazer.json`: `collar_rise` 0.25, `shoulder_slope` 0.30 to 0.19, sleeve `girth_a` 0.18 to
     0.14;
   - `registry/wardrobe/shirt_v.json`: `collar_rise` 0.25;
   - `registry/wardrobe/field_vest.json`: `collar_rise` 0.03;
   - `registry/wardrobe/shirt_collar.json`: sleeve `girth_a` 0.18 to 0.14 (no `collar_rise`).
9. **Deferred minors** (ledger; the `panel.py` collar comment now names shoulder-origin panels): the collar z
   special-case keys on `from_joint == "shoulder"`, so a shoulder-origin panel under another joint name misses the
   slope; `anatomy.schema` `segments.required` would reject partial character overrides if characters were validated
   against it; no part schema validates tube, sleeve or band params (a cap typo is caught only at emit time);
   `test_zero_is_byte_identical_to_the_default` is tautological; style nits in `test_draw_invariants.py` (blank lines,
   in-function imports); the waist test indexes `points[-1]`; row 10 has no Tier B numbers (a visual-only rejection).
10. **`scripts/regen_golden.py` writes CRLF.** Check content diffs, not byte diffs, when judging whether a golden
    changed.

Open from earlier phases and unchanged: Phase 4.5 findings 1, 3-9 (per-emotion pose is now Phase 5 Task 3 Step 0 for
the body keys, with poses a post-trevor call; finding 5's per-role colour check is Phase 5 Task 1 Step 4b).

---

## Phase 4.5 findings carried forward

**What landed.** A shape pass on sasha and four face blockers, in 11 tasks:
- garment vocabulary: `hem_at`, `shade` / `shade_side` / `shade_views`, `seam.span`, `clip_to`, tube `extend_a`,
  notch `length` and `inset`;
- `iris` and `lip` palette roles (16 materials), `OVERLAP_MIN` 0.55 to 0.80, `garment_shadow` opacity 0.4 to 1.0;
- `palette_distance` pairs clusters by optimal colour assignment, replacing size rank (Phase 2 finding 6);
- sasha's neck, tapered legs, lapels and heeled shoes from the reference; the stray hair stroke and the lid, lip and
  ear beads removed.

Suite 1698 passed, 0 failed, 0 xfailed. Front IoU 0.8610 (gate 0.85), side 0.8634 (0.84), palettes 35.95 / 33.26
(gate 54.21). The ledger has rulings R1-R15; `docs/qa/sasha-shape-pass.md` has the log and the Tier C scores.

**The shape pass did NOT lift Tier C.** An independent opus scorer, blind to the log: silhouettes 5.5 (front 6.0, side
5.5, quarter 5.0; Phase 4 6.2), turnarounds 5.2 (5.5 / 5.0 / 5.0; 5.83), emotions 6.5 (about 6.9, pose support 4.5 on
every emotion), technical 6.5 (about 7.0). All four fail, none improved, scorer variance is about ±0.5. The derived
views GO condition is **still not met** (`docs/qa/derived-views-decision.md`, "Phase 4.5 re-score"), and **whether
Phase 5 proceeds is a human go/no-go call**. The objective gains above are separate and do not soften this.

**Resolved.** Phase 4 finding 2, blockers 1, 2, 3 and 5 (lid covers the iris, iris and lip roles, upper-lid-only seam,
visible `.shadow` and `.hi` seams); finding 3 (the side palette xfail, lifted by the metric fix, not by a render
change); finding 7 (the stray stroke; the flat neck is now a 0.35-head column but its top is still flat, see below);
Phase 3 finding 3 (the blazer hem is at 0.51 of the height).

**Carried forward.**
1. **Per-emotion pose** needs `pose.targets` (Phase 5 Task 3), then body keys at the emotion frames. That contradicts
   the current face-only rule and needs a design call. Pose support is 4.5 in every emotion.
2. **Scorer-named caps:** box torso and flat shoulder shelf; quarter arms fusing into the torso; head count about 5.7
   against the spec's 6.8 with a long neck; a translucent jaw band over the hair; the skin outline past the front
   sleeves; placket dashes over the arm in profile (fixed in the final-review wave, item 9); the quarter near-eye ring outside the face; lapels without a shirt
   collar; neutral reads drowsy and focused reads close to angry.
3. **Phase 5 body limits:** the profile seat-to-leg step (the seat must end at the crotch, pinned by a test); the
   neck's flat top under the chin; front trouser width 0.03-0.08 head over the reference because the skin thigh sets
   the floor; the pump has no instep skin; syndicate must re-check `trousers_slim`.
4. **Per-view override share is exactly 25.0% (20/80)**, at the ceiling. `TestPerViewOverrideBudget` counts only
   `views` filters (8/63); per-view `pts` have no automated guard.
5. **The palette metric is a gross-error ceiling only.** It does not discriminate same-style characters (front render
   nearer neil, side nearer trevor). A stronger metric, such as per-role colour checks, is a Phase 5 question for the
   human. Front palette history: 37.50 (Phase 4), 28.19, 36.68, 40.33, then 97.55 on the old rank-paired metric with
   identical colours, then 36.25 on the new one.
6. **`seam.offset` is a screen-x shift**, a trap on closed paths: the hair-mass seam stood outside the bob. Other
   closed-path seams with a non-zero offset (e.g. the jaw `chin_shadow`) may share it.
7. **New vocabulary:** `hem_at`; `shade`, `shade_side`, `shade_views`; `seam.span`; `clip_to`; `iris` and `lip` roles;
   tube `extend_a`; notch `length` and `inset`; `OVERLAP_MIN` 0.80; `garment_shadow` opacity 1.0; colour-paired
   `palette_distance`.
8. **Deferred minors** (ledger): the front palette sat on a k-means tipping point under the old metric; `_hem`
   hard-wires `skeleton["waist"]`; the tube band-width test checks only t=0; hair stray test covers front/office
   only; closed `path_of` span fraction may be off by 1/full; the `_envelope` fallback is a defensive guard for a
   zero-width outline; the face test does not assert the old roles are absent; the span byte-identity is pinned in
   joint mode only. (The `garment_shadow` opacity now has its one-line why.)
9. **Final-review fixes.**
   - **Overlays ignored depth in profile (I2).** `_paints_over` let a fill hide only a path with a higher
     `sort_key`, and `.shadow`/`.hi` overlays composite on the shadow layers above every base fill, so no sleeve or leg
     could hide one; at `garment_shadow` opacity 1.0 the placket seams (depth 0, 100% bbox-covered by the near sleeve
     at -0.655) and the far trouser outseam (+0.352, covered by the near leg at -0.353) drew at full strength. Fix: in
     side view a closed fill strictly nearer than an overlay also hides it at `OVERLAP_MIN`, whatever the layer; a shade
     band shares its fill's depth and survives. Office side now drops exactly those six paths.
   - **Heel spur (I1).** The heel blob's one point list (+0.08..0.18 of the ankle, unmirrored) stuck 0.07 out of each
     shoe's last in front and quarter. It now spans du 0.02..0.10: inside the last in front and quarter, behind the
     ankle and on the floor in side, where it reads as a stiletto under the arch rather than at the shoe's back edge.
     No per-view override added: the share stays 20/80 (25.0%).
   - **Phase 5 item (M5):** a draw character and a legacy character built in one session share the `GP.Lip`
     material, because legacy `registry/materials.json` also defines it. Delete the legacy entry when the last
     legacy character migrates.

Open from earlier phases and unchanged: Phase 4 findings 1 (Tier C, restated above), 4 (legacy faces), 5, 6, 8; Phase 3
findings 5 and 6; Phase 2 findings 3, 5, 7; Phase 0 findings 4-6.

---

## Phase 4 findings carried forward

**What landed.** Phase 4 delivered:
- nine face features from six registry files;
- emotions as transform sets over the face anchors;
- anchors on an ellipsoid head, fitted to the drawn skull;
- six emotion goldens;
- generated `emotions` blocks for all seven humanoids;
- hair as a part list;
- parametric, per-view hands;
- an `exposed` layer hint that puts the near hand over the blazer in profile.

`_EMOTION_SPECS` is deleted. Hair lifted both of the front's strict xfails (palette 29.41,
shoulder/head +2.1%), and front IoU rose from 0.8555 to 0.8718. The SDD ledger has every
ruling (R1–R25), and `docs/qa/sasha-emotions-iteration.md` has the scores. These items are
unresolved:

1. **Tier C is at the bar or below it.**
   - Emotions average 7.03 by the iteration log and about 6.9 by the independent review.
     Neutral (6.7), Happy (6.9) and Focused (6.8) are each below 7.
   - Technical is 7.5 (reviewer ~7.0) against 8.0.
   - The views re-score is unchanged from Phase 3: side 6, quarter 5.5, front turnaround
     6.0, silhouettes averaging 6.2. Body and garment shape is the cap, not the head: the
     box blazer, straight legs, no lapels, the block neck.
   - Because the front turnaround also misses, the Phase 3 GO condition is **not
     triggered** (see `docs/qa/derived-views-decision.md`, "Phase 4 re-score").
2. **Face blockers that need Python.** Each needs a design call:
   - the lid squashes the iris instead of covering it (`_shape_eye` applies `lid_cover` to
     the iris and pupil);
   - there is no lip or iris colour role, and `face.mouth.lip_color` and
     `face.eyes.iris_color` are unread;
   - there is no upper-lid-only seam, so dashes space evenly around the whole eye;
   - there is no per-emotion pose, so pose support is held at 5 in every score;
   - `.shadow` and `.hi` seams render as near-invisible fill slivers (under-eye, nose
     line, lip shadow).
3. **The side palette is a strict xfail** (92.16 vs 54.21). The reference's second cluster
   is suit shading, which the engine paints only as thin seams. It needs suit shading in
   profile, a garment feature. Phase 2 finding 6 (rank-paired k-means) makes it worse.
4. **Legacy characters lost their faces.**
   - Deleting the legacy emotion draw block (R24) empties their emotion frames *and* the
     front frame-1 face. Any front shot of a legacy character renders faceless until
     Phase 5.
   - Their six generated emotion blocks all equal the default, and
     `test_the_generated_blocks_are_not_all_identical` passes only because of sasha.
   - Their `face` and `hair` blocks are still in the legacy shape.
5. **New vocabulary for Phase 5.**
   - Face anchors sit on an ellipsoid head and are pulled in to the drawn skull outline
     (R14). This couples `face.py` to `head.json`'s first part.
   - The `exposed` layer hint lets skin join the garment stack by depth.
   - `depth_key` rounds float-noise depths so they tie.
   - `pipeline/draw/scaling.py` resolves `scale_from` (a string or a list of dotted
     paths); an unresolvable path raises.
   - `pipeline/draw/hands.py`, hair's `sub_layer` and its `lock` part are new.
6. **The per-view override share is 19/80 (23.8%)**, 1.2 points under the 25% decision
   criterion. `TestPerViewOverrideBudget` gates only the `views`-only bodyparts + wardrobe
   share (12.7%), so nothing enforces the either-definition share. The next character's
   organic parts will need the ceiling revisited.
7. **Technical faults outside the face:**
   - a stray thin vertical stroke at the hair's left outer edge;
   - the flat rectangular neck;
   - the quarter far eye, which reads as a pinched blob on the head's edge.
8. **Deferred minors**, all in the ledger:
   - `face_blob` / `face_seam` primitive defaults are dead data;
   - `gen_emotions.py --all` is dead;
   - `_block_text` in `engine.py` duplicates `scaling.block_number`'s traversal;
   - the schema does not require the hair and hands keys the engine needs.

Phase 3 findings 1 (re-scored, above), 2 (the near hand), 4 (the front hand), 7 (front
headroom is now 0.0218) and 8 (side gates added) are resolved. Findings 3 (the blazer is too
long), 5 (legacy side and quarter frames are empty) and 6 (posture vocabulary) are still
open. From Phase 2, these are still open:
- findings 3 (per-look colour) and 5 (square shoulders);
- 6 (palette rank pairing);
- 7 (`characters_registry.json`, still the default in five `pipeline/` modules);
- accessories and FX, with no owning task.

Phase 2 finding 9 (unflipped right hand and foot) was not re-verified after Task 10's
hands. From Phase 0, findings 4 (`ISSUES.md`), 5 (the two `__init__.py` files) and 6 (the
extension zip) are still open.

## Phase 3 findings carried forward

Phase 3 measured girth depths from `side.jpeg`, added the occlusion pass and per-view
overrides, took sasha's side view from IoU 0.05 to 0.847 with the front held at 0.8555,
brought the quarter view through its objective checks, decided **GO** on derived views (5 of
57 parts, 8.8%, carry a per-view override), deleted the 25 legacy per-view functions and
revised Tier B. Most of the side gain came from derivation defects found in real renders,
each fixed in its own commit: the picture plane each view is drawn in, panels in profile,
posture as depth, garment stacking, seam spacing, patch placement and panel depth.
`docs/qa/sasha-side-quarter-iteration.md` has the detail. These items are unresolved:

1. **Tier C misses 7 / 7 / 8 in side and quarter** (6 / 5.5 / 7.5 each), capped like the front
   by the missing hair and face. The GO decision is conditional: **re-score side and quarter
   after Phase 4**, and if they stay below the bar while the front clears it, reopen
   `docs/qa/derived-views-decision.md`.
2. **The near hand is hidden in profile.** Hands are `body_base` and every garment draws above
   `body_base`, so a hand hanging in front of a blazer cannot show. Exposed limbs need a way
   across the body/garment layer boundary in side view. A layer-stack design call.
3. **The blazer is too long in every view.** Both references hem at about 0.51 of the height;
   the panel ends at the crotch joint (0.60), and the reference's crotch is higher than the
   skeleton's (0.555 vs 0.602). Fixing it means re-tuning Phase 2's front-calibrated
   segment fractions, two of them pinned by tests.
4. **The front hand is the wrong hand.** The front reference shows the hand edge-on (palm to
   thigh); the engine draws an open palm, which is what the side view should show and does.
5. **Legacy side and quarter frames are now empty** for the eight legacy characters, apart
   from their front-only costume strokes seen edge-on. Any scene that puts a legacy
   character in a side or quarter shot renders nothing until Phase 5 migrates it.
6. **New registry vocabulary for Phase 5.** `anatomy.offsets` (joint → [dx, dy, dz]) holds
   posture and must be measured per character from its `side.jpeg`; the four corp
   characters have none. A patch's `du` is now a body-space offset on its anchor's
   cross-section, so a front-centred patch is edge-on and dropped in side view. Garments
   stack by look order as a depth bias of one fabric thickness (`LAYER_GAP` 0.05).
7. **The front IoU gate has 0.0055 of headroom**, less than its 0.0092 stroke-weight noise
   floor, so expect it to wobble on line-weight changes.
8. **Side palette and side proportions are not gated.** Both miss for the bob, as the front's
   do; add them with hair in Phase 4.

Phase 2's "panel emits only its R half in side view" is resolved (`55d21cd`). Phase 2 finding
5 (square shoulders) is still open.

## Phase 2 findings carried forward

Phase 2 shipped the palette, compositor, adapter, schemas, look-agnostic routing and Tier
A/B gates, and took sasha's front view from IoU 0.383 to 0.855. Six pipeline defects surfaced
only in real renders and were fixed in their own commits (world background, missing
outlines, stale camera bounds, shared `fill_id`, sleeve sizing, the reference watermark);
`docs/qa/sasha-front-iteration.md` has the detail. These items are unresolved:

1. **The phase's visual bar is only partly met.** Tier B IoU passes. Palette distance (87.6
   vs ≤ 54.21) and shoulder/head (15% vs ±12%) fail because the reference's second colour and
   head width are the bob, and the draw engine has no hair until Phase 4 Task 10; both stay
   as strict xfails naming that reason. Tier C sits at 5 / 5 / 6.5 against 7 / 7 / 8 on a
   faceless, hairless figure. **Needs a human call**: accept these deferrals, or pull a
   minimal hair and face pass forward before Phase 3.
2. **The draw path draws no face, hair, accessories or FX.** It clears the template's legacy
   GP data so the object has exactly the eleven layers and fourteen materials; the legacy
   helpers all write legacy layers. Phase 4 brings face and hair through the engine;
   accessories (the lapel pin, the tablet) and FX have no owning task yet.
3. **Looks carry no colours on the draw engine.** The palette is the one colour source and
   GP materials are per object, so a look cannot recolour a role. sasha's field trousers lost
   their lighter slate (`#3A4A5A`) and her shoes their darker navy (`#1E2535`). Per-look
   colour needs per-look materials — a design call.
4. **The legacy branch keeps bugs 1–3 for the eight legacy characters.** Its costume
   functions emit front-only geometry on the default `color` layer in a 5.0-head space; a
   true-head_count trial put trevor's badge on his forehead. Bugs 1–4 are closed for
   draw-engine characters (Tier A checks them); Phase 6 deletes the legacy branch.
5. **Shoulders are flat-capped tubes at neck height.** The sleeve's upper tube starts at the
   shoulder joint, which sits at `neck_z`, with a flat cap, so shoulders read square. That is
   a primitive shape limit for Phase 3's visual work, not a registry value.
6. **`palette_distance` pairs clusters by area rank**, so two images with the same colours in
   different proportions score badly (skin vs hair-grey alone costs ~197). Worth revisiting
   with the Phase 3 threshold review.
7. **`characters/characters_registry.json` is a stale duplicate registry.** It is gen-only,
   and `character_operators`, `validate_colors`, `validate_blend_colors` and
   `iterate_quality` still default to it. Phase 2 deleted the one test that validated it
   against the legacy validator. Needs a human call: delete it or repoint those tools.
8. **The schema gate does not run inside Blender.** `jsonschema` is venv-only, so the plan's
   build-time `validate_registry` call would be dead code there and was not added;
   `validate_character` skips the schema in Blender. Registry validity is enforced by the
   test suite.
9. **Right hand and right foot blobs are still unflipped** (Phase 1 finding 2). Hands now
   anchor at the wrist and scale 1.5×; the thumb side is unchanged.

## Phase 1 findings carried forward

Phase 1 met every exit criterion: 1000 tests pass with no skips or xfails, `pipeline/draw`
imports with no bpy, the goldens are proven to fail against a deliberate registry edit, and the
figure is six heads tall and stands on z=0 in every view. These items are unresolved and owned
by a later phase:

1. **`sasha.json`'s looks are not in the wardrobe vocabulary.** `looks.office.pieces` still
   names legacy costume pieces (`lapels`, `collar_points`, `shirt_buttons`, `cuffs`,
   `lapel_pin`) and semantic params (`lapel_width`, `button_count`, `cuff_visible`,
   `collar_spread`, `visible_buttons`, `leg_taper`, `centre_crease`, `heel_height`) that no
   primitive accepts. The legacy build still reads that block, so Phase 1 left it alone. Tests
   and `scripts/regen_golden.py` draw instead from `tests/draw_helpers.sasha_draw_cfg()`, which
   swaps in the four Phase 1 pieces. **No phase plan currently owns this migration**, and Phase 2
   needs it: Task 8's `_draw_engine_looks` draws every look in the real file, so both `office`
   (legacy params) and `field` (no wardrobe files yet) fail there as written. `test_the_literal_sasha_office_look_is_not_yet_in_the_wardrobe_vocabulary`
   pins this debt and will fail once the migration lands.
2. **Right-side hand and foot blobs are unflipped.** A part-level `"mirror": true` means
   "side-expand into L and R" to the engine, so `BlobParams.mirror` (flip about the anchor) cannot
   be set from registry JSON. `hand.R` reuses the left-authored points, which puts the thumb on
   the wrong side in front view. Side view is correct unflipped, so the fix needs a per-view rule
   or a distinct `flip` key: a design call for whichever phase tunes hands visually (spec §12).
   The goldens record the current output, so the fix will show as an intentional golden diff.
3. **The shoe shape is an unreviewed placeholder.** The plan's ankle-anchored shoe blobs reached
   only 0.105 below an ankle that the pixel-measured `shoe_frac` puts 0.565 above the floor, so
   the figure floated. Each shoe body is now a flat-capped tube from `ankle.{side}` to `toe.{side}`,
   which grounds the figure at any `head_count`. The heel detail blobs are still ankle-anchored,
   so they sit in the upper shoe. Phase 2's visual loop owns the shape.
4. **Garment geometry lies in the projection plane.** `panel` builds its points from a scalar
   half-extent along screen-right, so they carry no genuine y. The Phase 2/3 compositor needs real
   front-surface placement to interleave garments correctly in side and quarter views.
5. **The `chest` girth `[0.520, 0.218]` is a mid-torso section**, but the `chest` joint sits at
   pec height (`(neck_z + armpit_z) / 2`, matching legacy `compute_landmarks`). At that height
   ~0.61 would fit. Phase 3 recalibrates girths.
6. **`pipeline/__init__.py` now guards `import bpy`.** Task 1's bpy-free import test cannot pass
   otherwise, because importing `pipeline.draw` runs the parent package. Under pytest (mocked bpy)
   and inside Blender, behaviour is unchanged. The repo-root `__init__.py` remains the real
   entry point.
7. **Phase 1 plan errata, kept as written so the record stays truthful.** Task 1's Files list
   omits `pipeline/__init__.py`. Task 3's `test_mirror_x_negates_only_x` has its expected tuples
   transposed, and its expected count says 13 for 14 tests. Task 5's
   `test_vertical_order_from_crown_to_toe` order list was wrong, not its `chest_z` formula.
   Tasks 15–17's density, shoe and look data were corrected as items 1 and 3 describe.

---

## Phase 0 findings carried forward

Beyond the spec's own debt list, Phase 0 also fixed four defects that surfaced during the
purge and that the spec did not name: `build_all.py`'s dead `registry/characters.json`
argument (the registry became a directory, not a file); the `blender_manifest.toml` gazu
wheel entry naming a file absent from `wheels/`; `iterate_quality.py`'s reference to a
nonexistent `pipeline/validate_blend_colors.py`; and `build_all.py` never building five
library artifacts (`props_library.blend`, `hair_library.blend`, and the humanoid/bot/heavy_mech
templates) that `assemble_characters.py` requires by name — meaning the documented pipeline
could not run end-to-end on a clean checkout until this phase.

A tracker that omits known unfixed defects is not an accurate tracker. These four are
unresolved and deliberately **not** fixed in Phase 0 — carried forward for a later phase to
pick up:

1. **Blender's exit code carries no information about `--python` failures.** Blender exits 0
   even when a `--python` script raises an unhandled exception (confirmed by direct probe).
   So `pipeline/build_all.py`'s `if result.returncode != 0` check and
   `pipeline/iterate_quality.py`'s `pipeline_success = all(rc == 0 ...)` can never detect a
   Python-level failure — a wholly failed build reports success. Not fixed here: this is new
   error-handling behaviour, not debt removal.
2. **`pipeline/costume/infrastructure/gen_costume_library.py` is dead.** It imports a name
   `MATERIALS` that does not exist in `gen_humanoid_template.py` (which uses
   `_load_materials()` instead), so the module cannot even be imported, and nothing consumes
   its output. Left in place deliberately — it is built on `costume_pieces.py`, which the new
   draw engine replaces in a later phase, and should be retired together with that module.
3. **The debt ratchet's reachability guard is an import-graph check**, so it marks a module
   with a `__main__` block as reachable and will not catch a module that instead fails with
   `ImportError` — which is exactly how finding 2 survives it. Worth knowing before trusting
   the guard to mean "alive." Two more gaps in the same guard: the larger exemption is
   "imported by anything in `tests/`", which blesses 9 modules, versus 4 blessed by having a
   `__main__` block. The nine — `shared/infrastructure/context.py`,
   `shared/infrastructure/depsgraph.py`, `scene/infrastructure/kitsu.py`,
   `scene/application/shot_utils.py`, `costume/domain/base.py`, and the four
   `*/domain/types.py` modules — have tests but no importer anywhere under `pipeline/`. So the
   guard proves "not unreferenced by both production code and tests", i.e. 13 of 89 modules
   are blessed rather than proven. Separately, the `sys.path` guard bans one spelling, not the
   behaviour: it matches `sys.path.insert/append/extend(...)` call shapes, but
   `from sys import path; path.insert(...)`, `sys.path += [...]` and `sys.path[0:0] = [...]`
   all pass it. That is adequate as a lock on the exact debt the five deleted shims embodied,
   but it is not a general policy.
4. **`ISSUES.md` is stale as a whole** — a dated April 2026 snapshot that still carries at
   least one open issue ("Color Validation Failures", status "Needs investigation") whose
   repro commands name pre-DDD-refactor module paths. Deliberately not edited in Phase 0 —
   rewriting a dated record falsifies it — but it deserves its own triage pass.
5. **Divergent operator registration.** The repo-root `__init__.py` `_classes` tuple (the
   actual extension entry point, beside `blender_manifest.toml`) registers 10 classes and
   omits every character, render and shading operator, while `pipeline/__init__.py` registers
   all 16. `README.md`'s operator table and `CLAUDE.md:34` both describe the `pipeline/` one,
   so the docs advertise operators the shipping addon does not register, and
   `tests/test_registration.py` loads the root file as the addon but asserts against
   `pipeline._classes` — the other tuple. Pre-existing, not created by Phase 0, and NOT fixed
   here because choosing which operators ship is a functional decision, not debt removal.
   Needs a human call.
6. **The extension zip ships `tests/`, `docs/` and `registry/`.** `blender_manifest.toml` has
   no `[build]` section, so nothing is excluded. Note the irony: Phase 0 deleted
   `pipeline/test_headless_fill.py` because it "shipped inside the extension package", and a
   `paths_exclude_pattern` is what would actually close that class of problem. Not done here
   because it is new packaging behaviour.
7. **The `"palette"` registry field has no current reader but is NOT dead.** All nine
   `registry/characters/*.json` carry `"palette": "crew_cyan"`-style strings whose only
   readers (`get_palette_colors`, `ApplyFactionPaletteOperator`) were deleted in Phase 0, and
   `tests/test_character_pipeline_integration.py:31` still asserts the key is present. Record
   explicitly that this must NOT be deleted as dead data: the spec (§"Each character carries
   one `palette` block mapping role to hex") makes `palette` a Phase 2 input, and Phase 2
   rewrites the string form into a role→hex block under the same key. The field is awaiting
   its new consumer, not orphaned.

**Note on the exit criteria:** the phase's "A real Blender build of sasha completes with exit
code 0" criterion is defective (see finding 1 above — exit code 0 carries no information about
a `--python` failure) and was restated as "completes with zero tracebacks and produces the
expected artifacts". Under that wording it is met: a clean rebuild produced 0 tracebacks and
rendered all nine characters (auditor, cryptolocker, enforcer, lynx, neil, steve, syndicate,
trevor: 12 PNGs each; sasha: 18, reflecting its office and field look variants). Likewise the
criterion `grep -rn "sys.path.insert" pipeline/` → no output was replaced by running
`tests/test_debt_ratchet.py` (3 passed), because that literal text legitimately appears inside
`--python-expr` f-strings in `pipeline/build_all.py` and `pipeline/iterate_quality.py`, and the
ratchet's AST-based guard distinguishes a real call from a string where a grep cannot.

---

## Global Constraints

These apply to **every task in every phase**. Each phase plan repeats them; this is the
source of truth.

- **Blender:** `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`
- **Python:** always the project venv — `.venv\Scripts\python.exe -m pytest tests/ -v`.
  System Python lacks `fake-bpy-module` and will fail on import.
- **Imports:** inside Blender, `bl_ext.user_default.scifi_pipeline.pipeline.<module>`;
  outside Blender (tests, scripts), bare `pipeline.<module>`.
- **bpy boundary:** only `pipeline/draw/adapter.py` and the existing
  `pipeline/gp/infrastructure/` modules may `import bpy`. Everything under
  `pipeline/draw/` other than `adapter.py` must import cleanly with no bpy at all.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI — build
  only what the phase's tasks name.
- **Dependencies:** `jsonschema` goes in `requirements-dev.txt` only. `wheels/` is not touched
  by any phase — validation runs outside Blender. `blender_manifest.toml` was corrected once,
  in Phase 0 (a wheel entry it declared was absent from `wheels/`); that was a legitimate fix
  of an existing defect, not new manifest scope, so a later phase should not cite this
  constraint against a similarly legitimate correction.
- **Test baseline:** 669 tests pass at `4a08813`. No task may reduce that count unless the
  same commit deletes the code those tests covered.
- **No raw line widths:** no code under `pipeline/draw/primitives/` writes a numeric line
  width. Weight classes only.
- **Layer stack:** the eleven names in `LAYER_STACK`, same names and same order, for all
  nine characters and both archetypes.
- **Emotion frames:** six emotions at the same frame numbers for every character.
- **CHANGELOG:** after every significant commit, append
  `**<short-hash>** - <one sentence>` under a `## YYYY-MM-DD (<topic>)` header in
  `CHANGELOG.md`. Mandatory, per CLAUDE.md.
- **Debt:** no phase completes leaving a shim, a dead branch, a duplicated source of truth
  or a skipped test behind.

---

## Cross-phase interface contract

Every name below is defined in Phase 1 or 2 and consumed by later phases. A phase
implementer sees only their own plan, so these names are frozen here.

**`pipeline/draw/types.py`** (Phase 1, Task 1)

```python
Vec3(x: float, y: float, z: float)                      # frozen dataclass
Girth(w: float, d: float)                               # half-width, half-depth
Joint(name: str, pos: Vec3, girth: Girth, parent: str | None)
Skeleton(joints: dict[str, Joint], head_count: float, head_h: float)
    Skeleton.__getitem__(name: str) -> Joint            # raises KeyError with joint list
    Skeleton.height() -> float
Path(points: tuple[Vec3, ...], closed: bool, role: str,
     weight: str, layer_hint: str, depth: float, sub_layer: str = "")
```

`sub_layer` is added, defaulted, in Phase 4 Task 10 so hair can route to `back_hair` or
`front_hair`. The default keeps every `Path(...)` construction in the eight primitives valid.

**`pipeline/draw/constants.py`** (Phase 1, Task 1)

```python
LAYER_STACK: tuple[str, ...]        # 11 names, bottom to top
WEIGHT_CLASSES: tuple[str, ...]     # ("silhouette", "contour", "edge", "detail")
ROLES: frozenset[str]               # 14 material roles
LAYER_HINTS: tuple[str, ...]        # ("body", "garment", "face", "hair", "fx")
VIEWS: tuple[str, ...]              # ("front", "side", "quarter")
```

**`pipeline/draw/projection.py`** (Phase 1, Task 2)

```python
VIEW_AZIMUTH: dict[str, float]
project(v: Vec3, view: str) -> tuple[float, float, float]   # (u, v, depth)
```

**`pipeline/draw/curves.py`** (Phase 1, Task 3)

```python
catmull_rom(control_pts: list, subdivisions: int = 12) -> list
catmull_rom_closed(control_pts: list, subdivisions: int = 12) -> list
mirror_x(points: tuple[Vec3, ...]) -> tuple[Vec3, ...]
```

**`pipeline/draw/anatomy.py`** (Phase 1, Task 4)

```python
load_anatomy(archetype: str, registry_dir: str = "registry") -> dict
resolve_anatomy(archetype_defaults: dict, character_anatomy: dict) -> dict
```

**`pipeline/draw/skeleton.py`** (Phase 1, Task 5)

```python
solve_skeleton(anatomy: dict) -> Skeleton
JOINT_NAMES: tuple[str, ...]        # 25 names
```

**`pipeline/draw/primitives/__init__.py`** (Phase 1, Task 14)

```python
PRIMITIVES: dict[str, tuple[type, Callable]]   # name -> (ParamsClass, emit_fn)
build_params(params_cls: type, part: dict, defaults: dict) -> object
emit_part(skeleton: Skeleton, view: str, part: dict, defaults: dict) -> list[Path]
```

Each primitive module exposes `<Name>Params` (frozen dataclass) and
`emit(skeleton: Skeleton, view: str, params: <Name>Params) -> list[Path]`.

**`pipeline/draw/engine.py`** (Phase 1, Task 16)

```python
resolve_look(cfg: dict, look_name: str, registry_dir: str = "registry") -> dict
load_wardrobe(piece: str, registry_dir: str = "registry") -> dict
load_bodypart(part: str, registry_dir: str = "registry") -> dict
build_paths(cfg: dict, look_name: str, view: str,
            registry_dir: str = "registry",
            emotion: str | None = None) -> list[Path]
resolve_scaling(part: dict, block: dict, unit: float, index: int = 0) -> dict
```

`emotion` is added, keyword-optional, in Phase 4 Task 5: without it, body and garments;
with it, that emotion's face features and nothing else. `resolve_scaling` arrives in Phase 4
Task 10 and is the single implementation of the `scale_from` / `spread_from` / `sub_layer`
registry keys, used by both bodyparts and face features.

**`pipeline/draw/compositor.py`** (Phase 2, Tasks 2–4)

```python
build_palette(palette: dict, style: dict) -> dict[str, str]     # role -> hex, raises
resolve_role(palette: dict, role: str) -> str                   # raises on miss
material_name(role: str) -> str                                 # "skin.shadow" -> "GP.Skin.Shadow"
base_radius(style: dict, height: float) -> float
line_width_for(weight: str, style: dict, height: float) -> int
taper_for(weight: str, closed: bool) -> float
sort_key(path: Path) -> tuple
layer_for(layer_hint: str, weight: str, role: str,
          sub_layer: str | None = None) -> str
composite(paths: list[Path], view: str, style: dict,
          palette: dict, height: float) -> list[StrokeSpec]
TAPER_BY_WEIGHT: dict[str, float]
```

`layer_for`'s `sub_layer` argument is added, defaulted, in Phase 4 Task 10.

**`pipeline/draw/occlusion.py`** (Phase 3 Task 2)

```python
OVERLAP_MIN: float
is_hidden(path: Path, occluders: list[Path], view: str) -> bool
occlude(paths: list[Path], view: str) -> list[Path]
```

**`pipeline/draw/adapter.py`** (Phase 2, Task 5) — the only bpy module

```python
class DrawAdapter:
    def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None
    def material_index(self, gp_data, name: str) -> int   # raises KeyError on miss
```

**`pipeline/draw/face.py`** (Phase 4, Tasks 2–4)

```python
FACE_FEATURES: tuple[str, ...]      # 9 names
TRANSFORM_KEYS: tuple[str, ...]     # 12 emotion transform keys
EMOTIONS: tuple[str, ...]           # the six, in frame order
EMOTION_FRAMES: dict[str, int]      # Neutral 1 .. Defeated 6
feature_scale(skeleton: Skeleton, face: dict) -> float
face_anchors(skeleton: Skeleton, face: dict) -> dict[str, Vec3]
resolve_emotion(face: dict, emotions: dict, name: str) -> dict
apply_emotion(anchors: dict, emotion: dict, scale: float) -> dict
build_face_paths(skeleton: Skeleton, face: dict, emotion: dict, view: str,
                 registry_dir: str = "registry") -> list[Path]
```

`EMOTIONS` and `EMOTION_FRAMES` are defined here in Phase 4 and **relocated** to
`pipeline/draw/constants.py` in Phase 6 Task 2, where `face.py` re-exports them —
`render_batch.py` imports the same names from `gen_humanoid_template.py` until then, and
that module is deleted in Phase 6.

**`pipeline/qa/reference_metrics.py`** (Phase 2 Task 10; extended in Phases 3 and 5)

```python
BACKGROUND_HEX: str                       # "#737373", the flat grey
REFERENCE_FILES: dict[str, str]           # character -> front reference filename
SIDE_REFERENCE_FILES: dict[str, str]      # Phase 3 Task 4 — only 5 of 9 have one
HAS_SIDE_REFERENCE: frozenset[str]        # Phase 5 Task 1
HAS_EXPRESSION_REFERENCE: frozenset[str]  # Phase 5 Task 1 — sasha only
HAS_SILHOUETTE_REFERENCE: frozenset[str]  # Phase 5 Task 1 — sasha only
reference_path(character: str, characters_dir: str = "characters") -> str
side_reference_path(character: str, characters_dir: str = "characters") -> str
load_mask(path: str, background: str = BACKGROUND_HEX, tol: int = 28)
normalise_height(mask, size: int = 512)
silhouette_iou(render_png: str, reference_jpeg: str) -> float
proportion_ratios(render_png: str) -> dict[str, float]
palette_distance(render_png: str, reference_jpeg: str, k: int = 5) -> float
```

---

## Design clarifications against the spec

Five points where the spec is ambiguous or self-contradicting. These are resolved
decisions, carried into the phase plans.

1. **Engine returns `Path`, not `StrokeSpec`.** §5.3 says the engine returns
   `list[StrokeSpec]`, but §5.4 makes the compositor responsible for assigning layer,
   line weight and material. If the engine already emitted `StrokeSpec` (which carries
   `layer`, `material` and `line_width`) the compositor would have nothing to assign. So:
   primitives and engine emit `Path` (carrying *role* and *weight class*); the compositor
   converts `Path` → the existing `StrokeSpec`. The adapter contract is unchanged.

2. **`registry/materials.json` cannot be deleted in Phase 0.** §11 lists it under Phase 0,
   but it is live: `gen_humanoid_template.py:1247` calls `_load_materials()` to build every
   legacy character's material stack, and legacy characters exist until Phase 5 completes.
   Deleting it in Phase 0 breaks the build for all nine. **Moved to Phase 6**, alongside
   `gen_humanoid_template.py` itself.

3. **`PALETTE_COLORS` *can* be deleted in Phase 0, and takes an operator with it.** It has
   exactly three consumers: `get_palette_colors()` in `character_library.py` (which nothing
   calls) and `ApplyFactionPaletteOperator` in `character_operators.py`. That operator only
   touches `obj.type == "MESH"` objects with node-based materials — it cannot affect a
   Grease Pencil object at all, so it is mesh-era debt of exactly the same kind as
   `uv_tools.py`. Phase 0 deletes all three and drops the corresponding assertion in
   `tests/test_registration.py`.

4. **`compute_landmarks` lives in `pipeline/character/domain/body/geometry.py`**, not in
   `gen_humanoid_template.py` as §4.2 implies. `gen_humanoid_template.py` re-exports it.
   Phase 6's deletion list must account for `geometry.py` (203 lines) separately.

5. **Reference art is not uniform.** §9 Tier B says "for characters with reference art",
   but the filenames differ: `front.jpeg` exists for sasha, trevor, neil, lynx, steve and
   auditor; cryptolocker, enforcer and syndicate have `reference_mockup.jpeg` instead; only
   sasha has `silhouette.jpeg`. Phase 2 Task 9 encodes an explicit
   `REFERENCE_FILES` table rather than globbing, and Tier B skips a character with no entry.

6. **Derived views: GO.** Decided 2026-10-03 on measured evidence — see
   [`docs/qa/derived-views-decision.md`](../../qa/derived-views-decision.md). Five of 57
   parts (8.8%) carry a per-view override, and every side and quarter gain came from fixing
   derivation rather than authoring a view; Tier C is re-scored for side and quarter once
   Phase 4 brings hair and face.

---

## Spec coverage map

Every section of the spec, and the task that implements it. Checked after the plan set was
written; the `hair` row is the one gap the check found, and the task was added for it.

| Spec | Requirement | Task |
|---|---|---|
| §2 goal 1 | On-model flat-shade fidelity | P2 T11, P3 T4–5, P4 T7, P5 T3–10 |
| §2 goal 2 | Fully registry-driven | P1 T14–16, P4 T10; verified P6 T9 |
| §2 goal 3 | Mechanically identical | P2 T9, P5 T1; verified P6 T9 |
| §2 goal 4 | Debt removed as the work proceeds | P0 T7, and each phase's deletion gate |
| §4.1 bugs 1–6 | Six live bugs | P2 (table in that plan) |
| §4.2 | Body not registry-driven | P1 T15 |
| §4.2 | Two competing costume systems | P6 T6 |
| §4.2 | `compute_landmarks` is 2D | P1 T5; deleted P6 T7 |
| §4.2 | `head_count` not proportional | P1 T5 |
| §4.2 | No line-weight system | P2 T3 |
| §4.2 | Four colour sources | P0 T3, P2 T1, P5 T10, P6 T7 |
| §4.2 | Layer model conflict | P2 T4, T12 |
| §4.3 | Jaw, cheekbone, chin, forehead | P4 T1 (`face.proportions`) |
| §4.3 | Eye shape, spacing, tilt, lid, crease, lash | P4 T1–2 (`face.eyes`) |
| §4.3 | Brow thickness, shape, length, inner drop | P4 T1–2 (`face.brows`) |
| §4.3 | Nose shape, length, bridge, nostril | P4 T1–2 (`face.nose`) |
| §4.3 | Mouth width, fullness, corner, philtrum | P4 T1–2 (`face.mouth`) |
| §4.3 | Stubble, nasolabial, under-eye | P4 T1 (`face.detail`) |
| §4.3, §6.2 | **Hair parting, fringe, strands, underside** | **P4 T10** — the gap this map found |
| §4.3, §6.2 | Fingers, knuckles, thumb | P1 T15; parametrised P4 T10 |
| §4.3, §6.2 | Hands-on-hips pose | P5 T3 (`pose.targets`) |
| §4.3 | Body depth | P1 T4 (seeded), P3 T1 (measured) |
| §4.3 | Boot laces, cargo pockets, zip pulls | P1 T10 (`patch`) |
| §4.3 | Line colour, weight ratios, shadow shift | P2 T1, T3 (`style`) |
| §4.4 | Debt inventory | P0 T1–6; remainder P6 T4–8; verified P6 T9 |
| §5.1–5.5 | Architecture | P1 T1–16, P2 T2–6 |
| §6.1 | Registry layering | P1 T4, P5 T2 |
| §6.2 | Seven schema extensions | girths P1 T4; face, emotions P4 T1, T3; hair, hands P4 T10; pose P5 T3; style P2 T1 |
| §6.3 | Wardrobe piece example | P1 T16 |
| §6.4 | One validation vocabulary | P2 T7; last one P6 T8 |
| §7.1 | Line-weight hierarchy | P2 T3 |
| §7.2 | Material roles | P2 T1, T6 |
| §8.1 | Body parts | P1 T15 |
| §8.2 | Face feature rig | P4 T1–4 |
| §8.3 | Layer stack | P2 T4; docs reconciled P2 T12 |
| §9 Tier A | Structural invariants | P2 T9 |
| §9 Tier B | Reference metrics | P2 T10; thresholds revised P3 T8 |
| §9 Tier C | Perceptual scoring | P2 T11, P3 T4–5, P4 T7, P5 T3–10 |
| §9 | Debt ratchet | P0 T7 |
| §10 | Test strategy | primitives P1 T6–13; skeleton P1 T5; engine golden P1 T17; compositor P2 T2–4; adapter P2 T6; end-to-end P2 T11 |
| §11 | Phases 0–6 | one plan each |
| §12 | Quarter view is the hard one | P3 T6 (explicit go/no-go with three named fallbacks) |
| §12 | Hands and hair | P1 T15, P4 T10; reduced-detail fallback stated in both |
| §12 | Phase 5 is art iteration | P5 T1 (the gate that bounds it) |
| §12 | Two systems coexist | per-phase deletion gates; all closed by P6 |

## Findings added by the pre-flight audit

Verified against the working tree at `4a08813`. All six §4.1 bugs confirmed at the stated
locations. Three additional defects found that the spec does not list:

| # | Defect | Location | Handled in |
|---|---|---|---|
| 7 | `build_all.py` passes `registry/characters.json` — a path that no longer exists; the registry became the directory `registry/characters/`. The full-pipeline command is broken | `pipeline/build_all.py:14` | Phase 0, Task 5 |
| 8 | `blender_manifest.toml` declares `wheels/gazu-0.8.25-py3-none-any.whl`, which is not present in `wheels/`. Extension install would fail; `tests/test_manifest.py` does not check wheel existence | `blender_manifest.toml:12` | Phase 0, Task 6 |
| 9 | Emotion frame numbering disagrees between code and docs: `EMOTION_FRAME_MAP` uses frames 1–6, while `.claude/skills/gp-material-setup/SKILL.md:76` documents 61–66 | `gen_humanoid_template.py:76` vs the skill doc | Phase 4, Task 7 |

Defect 8 is the one exception to the "manifest and wheels are not touched" constraint: the
manifest names a file that does not exist, so it is corrected (not extended) in Phase 0.
No new dependency is added.
