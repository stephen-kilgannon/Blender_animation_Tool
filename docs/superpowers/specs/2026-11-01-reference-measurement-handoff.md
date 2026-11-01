# Handoff — Reference Measurement System, Task 16 closing and Task 17 built

Date: 2026-11-01
Branch: `tier-c-quality` (HEAD after this doc's commit; work this session `0988a96..2acc8a4`)
Plan: [../plans/2026-10-21-reference-measurement.md](../plans/2026-10-21-reference-measurement.md)
Spec: [2026-10-21-reference-measurement-design.md](2026-10-21-reference-measurement-design.md)
Previous handoffs (still binding — plan deviations 1–14 carry forward unchanged):
[2026-10-28-reference-measurement-handoff.md](2026-10-28-reference-measurement-handoff.md),
[2026-10-28-reference-measurement-handoff-task13.md](2026-10-28-reference-measurement-handoff-task13.md)
SDD ledger (gitignored, on disk): `.superpowers/sdd/2026-10-21-reference-measurement/progress.md`. Its Task 16 rulings
are the authority for the fitter. Do not `git clean -fdx`.

## Resume

1. **Check the identifiability run.** It was started 2026-11-01 ~12:40 in the background:
   `scripts/measure_fit.py --identifiability --entries renders/measure/fit_candidates.json --workers 3
   --out-root renders/measure/identifiability_2dir`, log `renders/measure/identifiability_2dir.log`. At ~36 s per
   job it needs ~2.5 h for 249 jobs. If the session that started it ended, the run may have died with it: look for
   `renders/measure/identifiability_2dir/identifiability.json`. If it is absent, re-run the command (3 workers;
   6 ran out of memory on this 15 GB host).
2. **Decide the trivial-start ruling (below) with the user** before pruning `fit_keys.json`.
3. **Close Task 16:** the owed gates, then prune `fit_keys.json`, commit, CHANGELOG.
4. **Finish Task 17 Step 5:** run sasha's sensitivity map (`scripts/measure_sensitivity.py sasha`, heavy; not while
   identifiability runs), regenerate the report, check the "moved by" keys make sense, then give M10 its review.
5. Then Task 18 (M11) and Task 19 (M13).

**Review sizing (user preference):** keep every gate, size each review to its diff. Opus for first-pass reviews of real
code or visual work and for the final branch review; Sonnet for scoped re-reviews.

## State

- **Task 16 (M9 fitter):**
  - `b12c5a0` fitter; review → Changes requested (stall = DEFECT: the regulariser anchored at the perturbed start).
  - `0988a96` fix round 1, the ledger's rulings: identifiability on data alone (lambda 0), per-group sigma 0.02,
    Powell on stall, ±10% both directions, trivial = unproven, 5% minimum gain, `at_bound`, bounded cache, posed
    names checked at manifest load, `fit_keys.schema.json`, `--entries`. The fitter and manifest tests pass (44).
  - **Owed gates:** a scoped Sonnet re-review of `3ca5866..0988a96`, and a full-suite run on HEAD (the last full suite
    was stopped for memory; the earlier one had 1 failure, the DRAW_REGISTRY debt ratchet, which fit.py was
    exempted from — confirm).
  - `fit_keys.json` still holds the 3 keys from the old one-direction run and has not been re-proven.
- **Task 17 (M10 reports)** — `5341804`, built inline this session (not via SDD):
  - `pipeline/qa/measure/report.py`, `scripts/measure_report.py`, `tests/test_measure_report.py` (7 tests);
    `report` stage schema in `measure_result.schema.json`; `stages.validate_result`;
    `measure.compute_with_context`; `region_agreement.resample` accepts an RGB image.
  - Per unit: reference | render (the Blender turnaround or emotion PNG when present at 1024², else the coloured
    raster) | difference, with arrows from render to reference. Units with no render (back, quarter expression
    panels) get the reference panel only.
  - The table ranks the 15 largest rows on the fitter's scale (`fit.components` and `fit.in_objective`, posed rows
    dropped), each with `keys_moving` top 3. A metric counts as validated only if
    `registry/measurement/metric_validation.json` (written by M11; absent today) lists it `gate_eligible` at the
    row's plugin version.
  - Report tests and their neighbours pass (46). No full suite yet; no review yet.
- **Plan change:** Task 18 gained Step 8 — re-run identifiability once M11 settles the objective, and whenever it
  changes, before any Tier C tuning uses the fitter.

## Ruled 2026-11-01: trivial starts (user approved; implemented after this handoff was first written)

Implemented test-first: `fit._starts(original, lower, upper, tolerance)` uses
`max(10% of |value|, MIN_OFFSET = 2.5 tolerances)` clipped to the bounds. A direction left inside the tolerance is
`untestable` and skipped; `fit._verdict` needs every testable direction to recover and at least one testable
direction. Results carry `untestable` in place of `trivial`. The spec, plan and `fit_keys` schema text are updated.

**Re-run needed** for every (character, key) whose 10% of |value| is below 2.5 × 2% of its range: its starts
changed, so the run in progress (started before the change) used the old ones. All other results stand. Build a
filtered `--entries` file of those pairs and run it with 3 workers after the main run ends.

The original analysis, kept for the record:

The ruling "a trivial pass is unproven and the key is removed" rules out every small-valued key with a wide range,
whatever the fitter can actually do. On ankle girths, ±10% of 0.10 is 0.01, inside the 2%-of-range tolerance of 0.0115,
so both starts are already "recovered" before the fit runs. In the first 20 jobs, 10 of the 15 failures are this case
(every ankle job). The real failures are armpit width on cryptolocker (the −10% start ran to 1.04), enforcer (both
starts settle at 0.709 against 0.763: a flat region), lynx and syndicate (one direction each).

Recommended ruling: perturb by `max(10% of |value|, 2.5 × tolerance)`, clipped to the bounds, so every key is tested
from outside its tolerance. This departs from the spec's literal "±10%", so it needs the user's yes, and the spec line
should change with it. Then re-run only the trivial keys with `--entries` on a filtered candidate file. Cost if wrong:
small keys are tested from larger offsets than the spec states.

## Findings from the first report (sasha, by eye)

- **Agrees with the eye:** the render's helmet hair (green cap in the difference panel), the reference's wider
  shoulders (magenta), elbow and waist shifts.
- **Disagrees:** front `skin boundary.p95` (2.04 head) tops the table. It is driven by the reference's bare ankles
  landing on the render's shoes, while the bigger visible fault, the hair shape, ranks lower: p95 over a
  multi-part region (face, hands, ankles) is dominated by its worst part.
- **Disagrees:** brow, eye and mouth IoU are exactly 0 on the full-figure front. These are features a few pixels across
  at that scale, so each saturates at score 50 and they take a large share of the fitter's objective. Both are M11
  questions (repeatability and agreement). If M11 drops or reweights them, Task 18 Step 8 re-runs identifiability.
- The region labels are consistent between reference and raster (checked by a confusion table), so the orange is real
  disagreement, not a labelling bug.

## Open from earlier sessions

- The user asked about efficiency (2026-10-31). Proposed then, still unanswered: memoise `measure.run` in the
  fitter, run the full suite once per task, cap long runs or run them in the background, Sonnet for Tasks 17 and 19.
- `user_reviewed` is still null on every annotation; the M11 validation set needs the user's ticks (sasha front, sasha
  side, one sasha expression panel, one corp front).
- Deferred minors, all in the ledger for the final whole-branch review. New this session: the report's face area on
  full-figure units is too small to read the arrows (an enlarged head inset would fix it; not in the spec).
