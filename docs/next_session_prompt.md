# Next Session: Primitive Draw Engine — Phase 5 Task 1

**Written 2026-10-04, at the close of Phase 4.6.** Supersedes the Phase 4.5 handoff.

## Where things stand

Phase 4.6 (sasha's shoulder line and shirt collar, then a blind three-scorer checkpoint) is **merged into master** by
fast-forward to `354684f`, including the final-review fix wave. The branch and its worktree are deleted. Nothing has
been pushed; `origin/master` is at `145a786`.

After the merge, the main checkout was rebuilt clean on master: `build_all.py` had 0 tracebacks and produced 12 PNGs
per character, 18 for sasha, so `renders/` is current. The suite against those renders is **1744 passed, 0 failed, 0
xfailed**.

Sasha's Tier B figures (office look):
- front IoU **0.8511** (gate 0.85, margin **0.0011**);
- side IoU **0.8760** (gate 0.84);
- front palette 35.96 and side palette 33.20 (gate 54.21, colour-paired metric).

These were re-measured on master's rebuilt renders and match the branch exactly.

GUI check over MCP (on the branch, before the merge): `characters/sasha/sasha.blend` had 11 layers in `LAYER_STACK` order, 16 materials,
face keys at frames 1–6, 10, 20, 31, 40 and 50, and body keys at 1, 10, 20, 31, 40 and 50. The build logs, blind
pairs, scorer answers, the final SDD ledger (`sdd-ledger-final.md`, with every controller ruling) and the GUI
screenshot were copied before the worktree was removed, and are in the main checkout's
`.superpowers/sdd/2026-10-04-phase-4-6-shoulders-trevor/`, which is git-ignored.

## What Phase 4.6 delivered

- `segments.shoulder_drop_frac` (0.03), tube `cap_a`, sleeve `head_cap`, and a panel collar point at the neck.
- Panel `collar_rise`, 0.25 on sasha's `blazer` and `shirt_v`. The shoulder slope now starts above the neck joint, so
  the shoulder line slopes and the neck is shorter in front, quarter and side. A negative rise raises ValueError, as does a rise on a non-shoulder panel or one that reaches the chin.
- The skin upper arm sits inside every sleeve, pinned by a new invariant test. This removed the outline past the
  front sleeves. Sleeve heads are flat, with a no-puff invariant.
- A fix for a field-vest regression: `field_vest` rise 0.03, `shirt_collar` rise 0. Office output was unchanged.
- Task 3: **no collar band change.** The band is buried under the raised panels, and the best attempt read as a
  neck brace.

The log is `docs/qa/sasha-shoulders-collar.md`.

## The checkpoint, stated plainly

**The checkpoint FAILS on its absolute criterion.** Three blind opus scorers preferred the Phase 4.6 render in all six
office pairs (18 of 18 votes), but the absolute scores did not move:

| Office | Silhouette | Turnaround | Phase 4.5 |
|---|---|---|---|
| Front | 5.83 | 5.67 | 6.0 / 5.5 |
| Side | 5.50 | 4.83 | 5.5 / 5.0 |
| Quarter | 4.83 | 4.50 | 5.0 / 5.0 |

The rule needed a mean front silhouette ≥ 7.0 or a mean front turnaround ≥ 6.25. Category means: silhouettes 5.39,
turnarounds 5.00, emotions 6.47, technical 6.60, all below the bar. The changes are real and sit inside the noise of
the absolute scores: the scorers name many independent caps, so fixing one does not move a category.

Per the plan, this does **not** block Phase 5 Tasks 1–3. It is evidence for the human call after trevor. The
derived-views GO condition is still not met (`docs/qa/derived-views-decision.md`, "Phase 4.6 re-score").

**The field look was not tuned.** It keeps the long neck and flat shoulders (`shirt_collar` has no `collar_rise`),
and the scorers noticed.

## Next: Phase 5 Task 1, in the amended order

The order comes from the Phase 5 plan's second errata note (2026-10-04, human calls after Phase 4.5):
1. **Task 1**, per-character gates and the measurement tooling, **with Step 4b**, the per-role colour check.
   `palette_distance` stays as the 54.21 gross-error ceiling. Before writing the gate, check that sasha's rendered
   front pixels sit within `tol` of each large role's palette hex. If they do not, stop and report. If sasha's worst
   role is over 60, stop and bring the numbers to the human.
2. **Task 2**, moving sasha-specific values out of the archetype file. It must classify Phase 4.6's shared-file values
   (below) as shared or sasha's own.
3. **Task 3**, trevor, **with Step 0**: emotion frames 2–6 key every layer, not only the face layers. The body at an
   emotion frame is the first look's front body, unchanged. Re-run the GUI check: body keys at 1–6, 10, 20, 31, 40 and
   50. Per-emotion `pose` blocks are not part of Task 3.
4. **Stop for a human call.** It covers the remaining shape items (waist and hem flare, the quarter arm gap, the
   profile chest/back curve and seat-to-leg step) and Tasks 4–10. The Phase 4.6 checkpoint is evidence for it: whether
   these items are worth doing, or whether this primitive set has a ceiling below 7 that needs a new outline primitive.

The "Depends on: Phases 0–4 complete" line is waived for Tasks 1–3 only. Head count: the reference wins over
`character_spec.md`. Sasha stays at the measured 5.65, and each migration measures its own with `measure_proportions`.

Phase 5 starts from master in a fresh worktree under `.worktrees/`, created from local `master` (see item 3 below),
with `build_all.py` run once in it before Tier B is trusted.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md) first, especially
**"Phase 4.6 findings carried forward"** and then "Phase 4.5 findings carried forward". Then read
[the Phase 5 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-5-nine-characters.md) and both errata
notes at its top, then Task 1.

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan and the spec disagree,
the spec wins.

## Shared-file values Task 2 must classify

These were set on sasha, the only draw-engine character, in shared files:
- `registry/anatomy/humanoid.json`: `segments.shoulder_drop_frac` 0.03; `primitive_defaults` tube `cap_a` "flat",
  panel `collar_rise` 0.0, sleeve `head_cap` "flat";
- `registry/bodyparts/arm.json`: upper arm `girth_a` 0.13 (was 0.22), `taper` 0.90 (was 0.92);
- `registry/wardrobe/blazer.json`: `collar_rise` 0.25, `shoulder_slope` 0.19 (was 0.30), sleeve `girth_a` 0.14
  (was 0.18);
- `registry/wardrobe/shirt_v.json`: `collar_rise` 0.25;
- `registry/wardrobe/field_vest.json`: `collar_rise` 0.03;
- `registry/wardrobe/shirt_collar.json`: sleeve `girth_a` 0.14 (was 0.18), no `collar_rise`.

The `shoulder_drop_frac` of 0.03 is opposite in sign to the measurement (-0.021). It resolves a conflict in
`shoulder_slope`, which sets both the front shoulder width and the profile's shoulder depth.

## What Phase 5 inherits

- **The caps all three scorers named:** the rectilinear body (box torso, no waist, tube arms with hard elbow and wrist
  seams, column trousers, feet that read as boots); the side jacket back's shade band reading as a separate slab; quarter
  arms merged into the torso and a ring artifact at the face edge; lapels as floating lozenges; the notch where the
  sleeve meets the yoke (the implementer, not the scorers, also found squared sleeve tips); collar spikes at the neck; a chin-shadow band over the neck in the emotion
  frames; brown hair ink; emotions face-only with no head or shoulder change.
- **The shirt collar's real causes** (Task 3): the raised panels' collar points meet at the centre top; the band's
  width comes from the `neck` joint girth, wider than the drawn neck tube; the band is the same colour as the shirt.
- **`palette` requires `iris` and `lip`.** `migrate_character.py`'s scaffold must emit them. The legacy
  `face.eyes.iris_color` and `face.mouth.lip_color` move into the palette, and the `face` block must drop them,
  otherwise the schema rejects it.
- **Vocabulary available to every migration:** `hem_at`; `shade`, `shade_side`, `shade_views` on `panel` and `tube`;
  `seam.span`; `clip_to`; tube `extend_a` and `cap_a`; sleeve `head_cap`; panel `collar_rise` (a non-shoulder panel or a rise to the chin raises ValueError); notch `length` and
  `inset`; `segments.shoulder_drop_frac`.
- **Per-view overrides are exactly 25.0% (20/80), at the ceiling.** Phase 4.6 added none. `TestPerViewOverrideBudget`
  counts only `views` filters (8/63); per-view `pts` have no automated guard.
- **Sasha-tuned limits:** the profile seat-to-leg step; front trouser width 0.03–0.08 head over the reference; no
  instep skin on the pump; syndicate wears `trousers_slim` and must re-check it.
- **`seam.offset` is a screen-x shift**, a trap on closed paths (e.g. the jaw `chin_shadow`).
- **The legacy characters have no face**, and their side and quarter frames are empty. Each migration rewrites `face`
  into the seven-block form and `hair` as a part list, and tunes emotions against the character's own art (only sasha
  has `expressions.jpeg`).
- **R14 couples `face.py` to `head.json`'s first part.** A character with a different skull keeps it as that file's
  first part.
- **Posture** (`anatomy.offsets`) is measured from each character's `side.jpeg`. The four corp characters have none.
- **The collar z special case keys on `from_joint == "shoulder"`.** A shoulder-origin panel under another joint name
  misses the slope.

## The Phase 5 plan predates Phases 4, 4.5 and 4.6

Check each task against the code:
- Face and hair blocks have a new shape. A step that edits `face` flat keys (`eye_style`, `mouth_style`) or the hair
  cap keys is stale: those keys are validation errors.
- `scale_from` lives in `pipeline/draw/scaling.py`, not `engine.py`.
- Until Task 3 Step 0 lands, emotion frames key only face layers.
- The override-budget assumptions predate the 20/80 count.
- Palette gates assume the old rank-paired metric; the numbers are on the colour-paired one now.

## Things that will still bite you

**1. Blender's exit code is meaningless.** Judge every headless run by grepping its log for `Traceback` and checking
the artifacts exist.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from .worktrees/<name>
```

**3. Put worktrees under `.worktrees/`.** It is gitignored; `.claude/worktrees/` is not. The native worktree tool
branches from `origin/master`, which lags local `master` (it is at `145a786`), so create a worktree from local
`master` with `git worktree add` and enter it by path.

**4. A fresh worktree has no `library/` or `renders/`.** A single-character legacy build fails in `attach_hair` for
want of the hair library, and the Tier B tests skip. Run `pipeline/build_all.py` once before trusting either. After a
merge, the main checkout's gitignored `renders/` stay stale and Tier B tests fail against them until a rebuild.

**5. The git stash stack is shared across worktrees.** Never use a bare `git stash` or `git stash pop`. Use a WIP
commit.

**6. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a `fill_id` are filled as one
even-odd shape; `add_curve_stroke` gives each stroke its own. `World.use_nodes = False` is ignored; use
`pipeline/shared/infrastructure/world.set_flat_background`.

**7. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

**8. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u`. Write build logs into the
plan's `.superpowers/sdd/` directory.

**9. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and `tests/test_costume_pieces.py`. Read
or rewrite them with `encoding="utf-8-sig"`.

**10. JSON Schema traps.** A catch-all `patternProperties` (`"^.*$"`) silently disables `additionalProperties: false`.
Use `propertyNames` with an enum instead. Mirrored R-side blobs must keep the winding of their L twins; GP v3 inverts
the fill of a clockwise stroke. New palette roles must also be added to the feature, wardrobe and bodypart schema
`mat` enums. No part schema validates tube, sleeve or band params; a cap typo is caught only at emit time.

**11. Goldens change only through `scripts/regen_golden.py`.** It rewrites the look goldens too. **It writes CRLF**, so
a regenerated golden can differ byte for byte with unchanged content: check content diffs (`git diff`), not file
hashes.

**12. Front IoU has a 0.0011 margin** (0.8511 against 0.85). Any change to the neckline, shoulders, sleeves or a
shared value Task 2 moves can drop sasha below the gate. Re-check it first.

**13. A passing palette gate is not on-model.** `palette_distance` is a gross-error ceiling that does not tell
same-style characters apart; that is what Task 1 Step 4b's per-role check is for.

**14. The live MCP session.** Blender was last on the Phase 4.6 worktree's `characters/sasha/sasha.blend`, opened for
the GUI check and not saved (the scene camera was set to `sasha_front_cam` in memory). That worktree is removed, so
the open file's path no longer exists. Before opening another file over MCP, check `bpy.data.is_dirty` and save a
copy first.

**15. Overlays occlude by depth in profile only.** In side view, a strictly nearer closed fill hides a `.shadow` or
`.hi` path it covers at ≥ `OVERLAP_MIN`. Front and quarter have no occlusion pass, so a shade band on a far limb
paints over the near limb; sasha's bands are `shade_views: ["side"]`.

**16. `collar_rise` above about 0.27 hides the neck in profile.** The side occlusion pass culls the neck column once
the raised panel covers 80% of its bounding box, and the head floats. No test pins this.

**17. `GP.Lip` shares its name with the legacy `registry/materials.json` entry.** A draw character and a legacy
character built in one session share the material. Delete the legacy entry when the last legacy character migrates.

## Still waiting for a human call

- After Phase 5 Task 3: the remaining shape items, a possible new outline primitive, per-emotion poses, and Tasks
  4–10.
- **Legacy faces and side/quarter frames are empty** until each character migrates. Any scene that uses a legacy
  character renders it faceless, and nothing at all in side or quarter shots.
- Carried from Phase 2:
  - `characters/characters_registry.json`: delete it, or repoint the five modules that still default to it;
  - per-look colour, which needs per-look materials;
  - accessories and FX, with no owning task.
- Carried from Phase 0: the two `__init__.py` files register different operator sets, the extension zip ships
  `tests/`, `docs/` and `registry/`, and `ISSUES.md` is stale.

## Verifying a build

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
.venv\Scripts\python.exe -u pipeline/build_all.py *> .superpowers/sdd/<plan>/build.log

# judge by these two, never by the exit code:
(Select-String -Path .superpowers/sdd/<plan>/build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
Get-ChildItem renders -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -Filter *.png | Measure-Object).Count)" }
```

Expect 12 PNGs per character and 18 for sasha. To force a clean rebuild, clear only generated output. **Never delete
anything else under `characters/`**, because it holds the tracked reference art.

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
```
