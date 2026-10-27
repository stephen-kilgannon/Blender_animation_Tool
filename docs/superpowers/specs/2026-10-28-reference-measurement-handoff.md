# Handoff — Reference Measurement System, after Task 11

Date: 2026-10-28
Branch: `tier-c-quality` (HEAD `d1ba5b5` at handoff, plus this doc's commit)
Plan: [../plans/2026-10-21-reference-measurement.md](../plans/2026-10-21-reference-measurement.md)
Spec: [2026-10-21-reference-measurement-design.md](2026-10-21-reference-measurement-design.md)
Annotation conventions: [../../qa/annotation-guide.md](../../qa/annotation-guide.md)
SDD ledger (gitignored, on disk): `.superpowers/sdd/2026-10-21-reference-measurement/progress.md` — every task's
commit range, every ruling, every deferred minor. Do not `git clean -fdx`.

## Resume

Invoke `superpowers:subagent-driven-development` on the plan. The ledger marks Tasks 1–11c complete. Start with
**Task 11d's review** (below), then Task 12. Carry the "Plan deviations" section into every dispatch: the plan text
for Tasks 12–19 predates these rulings.

## State

- **Done and reviewed:** Tasks 1–10, Task 11 for sasha (8 units), trevor, neil, lynx, steve (3 each).
- **Done, review pending:** Task 11d — auditor, syndicate, enforcer, cryptolocker front (commits `79947c8`..`d1ba5b5`).
  Review it visually as earlier batches were (overlays via `scripts/measure_overlay.py`, 4× crops, region tint), against
  `docs/qa/annotation-guide.md`. Implementer's concerns to judge: enforcer has only 12 points (helmet hides chin and neck;
  wrist/cuff depend on whether the band at y 520–545 is cuff or glove, ~23 px either way); auditor eyes read faintly through
  lenses; black shadow spots painted skin (syndicate neck, cryptolocker hood opening); auditor belt painted trousers,
  enforcer band under the plate carrier painted belt (check against what each registry look draws); enforcer visor is a
  hand-traced polygon, cryptolocker mask a fill plus convex hull. Report: `.superpowers/sdd/.../task-11d-report.md`.
- **Invariants held throughout:** every golden in `tests/golden/draw/` byte-identical; all 114 renders 0 differing pixels
  against `renders/_measure_baseline/` (`scripts/compare_renders.py`); full suite green (2810 passed, 17 skipped).
- **Rasteriser:** IoU ≥ 0.99 against Blender on all 66 frames (min 0.9911, steve front); framing shared via
  `pipeline/character/domain/sprite_framing.py` (`framing_specs`, float32-exact `frame_bounds`).

## Plan deviations (carry into Task 12+ dispatches)

1. **Alignment sets** contain no `crown` and no joints. Humanoid `figure` = `ground`, `head.top`, `chin`,
   `neck.collar.L`, `neck.collar.R`; side units effectively get `head.top`, `chin`, `ground`. A unit aligns on whatever
   of its set is checked (≥ 2); lynx front (no ground) and enforcer (only head.top, ground) are real cases.
2. **`crown` is not_visible in every annotated reference** (hair/headwear hides the skull top; steve's casing too).
   The reported unit stays the render's crown–chin (engine-exact). `head_height_ratio` = reference(head.top–chin) /
   render(head.top–chin).
3. **L/R is semantic.** In side and angled units `.R` is the near side, as in the engine's side render. Mirroring a
   unit for `facing` flips coordinates only; it never renames L/R. Task 12 must test this.
4. **Silhouette extremes compare ink edge to ink edge.** Annotators place `head.top` and `ground` on the outer ink;
   the engine's landmark is the stroke centre, so the render side adds `raster.stroke_radius_px` in the extreme's direction.
5. **Joints are sparse.** Joint centres were placed only at a visible cue, else not_visible: ankles only in sasha side,
   hips only in sasha/trevor back, no neil elbows; cue types differ per unit (~10 px knee spread). Task 14's landmark
   metrics must treat missing as missing (never zero) and expect few body rows.
6. **Region rules:** a reference part the engine draws no region for is 0 unless it lies over a drawn region; ink lines
   take the nearest region; enclosed ink/highlight holes take their region; background through openings stays 0.
7. **Pose differences:** trevor front is hands-on-hips — arm landmark errors there are pose, not shape; reports must say so.
8. **Interfaces that differ from the plan text:** `read_result(stage, name, out_root, expected_header)`;
   `write_result(..., registry_dir="registry")`; `render_overlay(..., labels=None)`;
   `load_region_labels(ann, annotation_path, registry_dir)`; vocabulary version is a chain string
   (`base@1.0.0/humanoid@1.0.0`); `reach.set_key` reformats files — only call it on temp registry copies (Tasks 15–16);
   `DRAW_REGISTRY` env override is in `tests/draw_helpers.py`.
9. **Task 18:** repeatability uses two independent Claude passes; blind scoring uses ≥ 3 fresh subagent scorers plus the
   user's votes when given (the user agreed to vote).

## Rulings made so far (full text with costs in the ledger)

- Vocabulary: `crown` carries no `extreme`; back-view derivations are annotation-only; faceless `ear.*` annotation-only;
  part-pick landmarks narrowed to their defining parts (occluded ⇒ absent); `hem.upper`/`cuff` = lowest visible end;
  extreme ties break by centroid; `head.top` added.
- Framing: one pure `framing_specs` used by assemble and the rasteriser; emotion masks keyed on flat #7C7C7C; iris check
  as a fitted sub-pixel shift tied to the iris landmark.
- No-names ratchet: bans quoted file names (not bare extensions) and literal collections of ≥ 2 view names.
- Manifests: panels carry their own view/facing/align; sasha's expression panels are r1c3 Stressed, r2c3 Angry,
  r3c1 Focused, r3c3 Defeated (ambiguous Neutral/Happy panels dropped); steve front kept orthographic despite slight yaw.
- Annotations: head-aligned units require only face/head groups; out-of-frame extremes are not_visible; crown and joints
  never placed by proportion, offset or symmetry; trevor's hip pouch is `belt`, straps `jacket`; only `--who user` sets
  `user_reviewed` and any Claude edit clears it.

## Waiting on the user (non-blocking)

- Try the annotation tool: `.venv\Scripts\python.exe scripts/measure_annotate.py <name> --who user`, open
  http://127.0.0.1:8765/.
- Review in the tool and tick "user reviewed": sasha front, sasha side, one sasha expression panel, one corp front.
  This set is the M11 validation set.
- Task 18: blind votes on ≥ 30 render pairs.

## Deferred minors for the final whole-branch review

Listed in the ledger (`minor (deferred)` lines), including: CHANGELOG has reference-measurement entries split across
dated headers and some misplaced (tidy in the final fix wave); the Blender acceptance test adds ~2.5 min to the default
suite (consider a marker); two pre-existing sklearn warnings.
