# Handoff — Reference Measurement System, before Task 13

Date: 2026-10-28
Branch: `tier-c-quality` (HEAD `101cf35` plus this doc's commit)
Plan: [../plans/2026-10-21-reference-measurement.md](../plans/2026-10-21-reference-measurement.md)
Spec: [2026-10-21-reference-measurement-design.md](2026-10-21-reference-measurement-design.md)
Previous handoff (still binding — its "Plan deviations" 1–9 carry forward unchanged):
[2026-10-28-reference-measurement-handoff.md](2026-10-28-reference-measurement-handoff.md)
SDD ledger (gitignored, on disk): `.superpowers/sdd/2026-10-21-reference-measurement/progress.md`. Do not `git clean -fdx`.

## Resume

1. Invoke `superpowers:subagent-driven-development` on the plan. The ledger marks Tasks 1–11 complete.
2. **Task 12 is mid-loop.** Fix round 1 landed (`5d44bc8`, `101cf35`), and its scoped re-review was dispatched as this
   doc was written. If the ledger has no `Task 12: fix round 1/5` line, re-run the re-review:
   - Package: `.superpowers/sdd/2026-10-21-reference-measurement/review-12-r1.diff` (range `6d0546d..101cf35`, limited
     to `pipeline/` and `tests/`).
   - Findings: the head-unit denominator, and the head.top–chin ratio (see the Task 12 ledger lines).
   - Use `rereview-template.md` on Sonnet.
   - Clean ⇒ append `Task 12: complete (commits a5c801a..101cf35, review clean)`.
3. Then Task 13: `task-13-brief.md` is already extracted in the workspace. Carry deviations 1–9 from the previous
   handoff plus 10–14 below into the dispatch.

**Review sizing (user preference):** keep every gate, but size each review to its diff. Use Opus for first-pass reviews
of real code or visual work and for the final branch review. Use Sonnet for scoped re-reviews. Visual re-checks cover
only the changed areas. Fold extras that come up in the same round into that round's fix.

## State

- **Task 11 complete:** all 9 characters are annotated and reviewed.
  - 11d (auditor, syndicate, enforcer, cryptolocker) closed after one fix round:
    - cryptolocker hood opening relabelled from skin to hood;
    - enforcer elbows placed at the sleeve-only mid-width, (249.5, 410) / (518.25, 410.5);
    - enforcer wrist bands, elbow pads and carrier band relabelled.
- **Task 12 (M5) built:**
  - `pipeline/qa/measure/align.py`, `tests/test_measure_align.py` (19 tests). Full suite: 2829 passed, 17 skipped.
  - API: `Alignment`, `render_points(cfg, look, view, vocab, registry_dir)`, `align_unit(unit, ann, render_points, vocab)`,
    `to_head_units`, `ref_to_head_units`.
  - Real data: 12 of 18 alignable units flag above 2%. The commit message of `9f3c79d` and `task-12-report.md` hold the
    table. All four sasha expression panels flag (0.064–0.150 head; `eye.outer.R` is the worst landmark in each).
  - Not alignable: the sasha silhouette (only head.top is checked) and every back unit (there is no back render).
- **Invariants:** goldens are byte-identical and renders are untouched.

## Plan deviations, continued (carry into Task 13+ dispatches)

10. **The M5 flag is an alignment residual, not proof of an inconsistent reference.** It mixes real shape differences
    (head size, neck width) with reference inconsistency.
    - Reports must label it "alignment residual". A flag alone never excludes a reference from metrics.
    - The M6 cross-view residual is the true reference-consistency score.
11. **Ground is a line.** The fit uses its v only. A posed unit with only head.top + ground cannot be similarity-fit
    and raises.
12. **Head-aligned units** divide their max residual by the render's head height, not by figure height.
    `head_height_ratio` is head.top–chin for humanoids. Bots keep their head_box unit pair. Faceless characters get
    `None`.
13. **Quarter-view expression panels** align against `build_landmarks(quarter, emotion)`. That is pure geometry: Blender
    renders emotions front-only, so Task 14 must not expect raster or region data for those panels.
14. **Task 13 rulings, decided before dispatch:**
    - **The 3D `prior`** is the render's own front, side and quarter landmarks reconstructed by the same per-landmark
      least squares. The engine renders every view exactly, so no new skeleton plumbing is needed.
    - **Back references** (no render) are aligned against that prior projected at azimuth π: back is `u = -x`,
      `v = z`, using the projection convention of `pipeline/draw/projection.project`.
    - **L/R stays semantic through the back mirror.**
    - **Only orthographic units contribute**, per the brief.

## Notes for later tasks (from the ledger)

- **Enforcer front** aligns on head.top + ground only: no chin, no neck.collar.
- **Steve:** a possible ~1-stroke-radius bias on bot outline landmarks (`head_box.top`, `chassis.top.*`). Revisit in
  Task 14 if steve's rows show it.
- **Low-confidence points:** the auditor eye points behind the lenses (~1 px judgement). Flag them for M11 and user
  review.
- **Annotation `user_reviewed`** is still null everywhere. The M11 validation set needs the user's ticks:
  - sasha front, sasha side, one sasha expression panel;
  - one corp front.

## Deferred minors for the final whole-branch review

All are in the ledger as `minor (deferred)` lines. New this session:

- `align.py` recomputes the stroke radius instead of reusing the compositor specs.
- No guard that the orthographic scale is > 0.
- `render_points` can raise a bare `max()` error.
- An unclosed-`HTTPResponse` warning that appears intermittently, likely from `tests/test_measure_annotate_server.py`.
- A small hood/jacket notch at cryptolocker's collar V.
