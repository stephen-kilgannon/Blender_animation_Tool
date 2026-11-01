# Reference Measurement System — Design

Date: 2026-10-21
Branch: `tier-c-quality` (cut from `master` at `80d132b`)
Followed by: [2026-10-21-tier-c-quality-lift-design.md](2026-10-21-tier-c-quality-lift-design.md), which runs on top
of this system.

## Intent

Today the gap between "what the reference looks like" and "which registry number to change" is crossed by eye, and
it loses. Whole-body silhouette IoU went above 0.85 for every character while the faces stayed babyish, because a
whole-body mask cannot see a face. `face.proportions.jaw_width` and three siblings have been declared in every
character file and read by no code, and nothing noticed.

This system makes the comparison between a character's reference images and its render **measured and exact**, and
maps every measured error to the registry keys that move it. It is built to be correct rather than cheap: every
component has an acceptance test that proves it measures what it claims.

**It is a grounding tool, one input alongside visual review.** The people developing the characters, the user and
Claude working together, look at the renders and the references as they do now; the measurements sit next to that
judgement and keep it honest. Neither replaces the other. When the numbers and the eye disagree, that disagreement
is the thing to investigate: either the metric is measuring the wrong thing, or the eye is missing something. The
system reports; people decide.

## Principles

1. **Nothing is guessed.** Every fact about a reference (which view it is, where each landmark sits, which pixels
   belong to which part) is declared or placed deliberately and checked against the image. No inferred views, no
   detector output stored as data, no confidence-weighted guesses.
2. **One input, not the judge.** Measurements are reported next to the visual review, never in place of it.
3. **The engine side is exact, never estimated.** Render-side landmarks and regions come from the engine's own
   geometry and part provenance, not from re-segmenting a PNG.
4. **Every number is in a shared, documented frame.** Units are fractions of head height in an aligned,
   per-view frame, so a number means the same thing for every character.
5. **Every component proves itself** with an acceptance test before the next component builds on it.
6. **Metrics advise; they never write the registry.** The fitter proposes a diff; a person or the build workflow
   applies it through the normal gates.
7. **The measurement code never changes what is drawn.** Instrumentation is additive; every existing golden and
   every render stays identical.

## Scope: any character, any reference image

The system is general. It works for any character the registry can build, today's nine and every future one, and for
any reference image in JPEG or PNG at any size, aspect ratio or background. Nothing in it names a character, a file
name or an image size. Adding a character to measurement is: put its images in its folder, declare them in its
manifest, annotate them.

- **Reference manifest** (`characters/<name>/references.json`, schema-checked): lists each image and what it shows.
  That is `view` (front, side, back, quarter, or a free angle in degrees), `kind` (turnaround, closeup, expression
  sheet, pose), the look it depicts, and for multi-panel sheets the panel boxes and what each panel shows (for
  example, which emotion). Every field is **declared** by whoever adds the image, after looking at it.
  `scripts/measure_init.py <name>` only lists the `.jpeg/.jpg/.png` files in the folder into a skeleton manifest with
  every descriptive field empty; the schema rejects the manifest until each is filled in. The manifest is the only
  place file names appear.
- A character with one front image is measurable; every extra image adds constraints. Nothing requires
  front/side/back to exist.
- Images that are not of the character (for example `poster.png` at the folder root, or a stray directory such as
  `characters/hacker/` with no registry file) are simply not in any manifest.
- Starting set: the current nine characters' images (28 views and panels), as the first users of the system, not as
  its definition.

## Components

### M1 — Measurement vocabulary

Vocabulary files under `registry/measurement/vocabulary/`, with a JSON Schema, define every landmark and region name.
They are the shared language between reference annotations, engine output, metrics and reports.

- **Layered by archetype**, like anatomy: a `base` vocabulary, extended by `humanoid`, `bot`, and the faceless
  variants. A new archetype (a quadruped, a vehicle) is a new vocabulary file that extends `base`, not code.
- **Versioned.** Each file carries a version; annotations and results record the vocabulary version they were made
  against. Adding a landmark never invalidates existing annotations: it is simply unannotated until someone places
  it, and metrics that need it report it as missing. Renaming or removing one requires a migration entry in the vocabulary, applied by a script, and a test
  proves every stored annotation migrates.

- **Face landmarks** (front; side subset marked per landmark): crown, hairline, brow inner/peak/outer L/R, upper lid
  apex L/R, eye inner/outer corner L/R, iris centre L/R, nose bridge (root), nose tip, alar wing L/R, subnasale, mouth
  corner L/R, upper lip centre, lower lip centre, chin (menton), jaw angle L/R, cheekbone L/R, ear top/bottom L/R,
  neck edge at jaw L/R, neck edge at collar L/R.
- **Body landmarks:** ground line, crown, shoulder L/R, elbow L/R, wrist L/R, hip L/R, knee L/R, ankle L/R, heel and
  toe L/R, collar centre, garment hems, sleeve cuffs L/R, waistband.
- **Bot and faceless landmarks** (steve, enforcer, cryptolocker): head box corners, screen/visor/mask outline points,
  antenna tips, wheel centre and radius points; declared per archetype.
- **Regions:** skin, hair, and one region per registry part or wardrobe piece (`jacket`, `trousers`, `shirt`, `shoe`,
  `glasses`, `mask`, `visor`, `screen`, …). Each region names the registry part file(s) that draw it, so a region
  error points at a file.
- Every landmark declares which views it is visible in and, for the engine side, how it is derived (a joint, a face
  anchor, or a named point on a named part).

### M2 — Reference annotation

Stored at `characters/<name>/annotations/<image-stem>[.<panel>].json`, plus a matching `.regions.png` label image.
Each file records: the source image's SHA-256, the image size, the vocabulary version, every landmark as pixel
coordinates, and a log of who placed each point and who checked it, and when.

**Placed deliberately, checked against the image.** An annotation is made by someone looking at the image: Claude
during development (as in this session), or the user. Every point is placed on purpose and then verified by viewing
the image with the points drawn on it. Nothing is written by a detector and left unchecked.

- **Annotation tool:** a local page that shows the image, the vocabulary's landmark list for that view and the
  region labels. It lets the annotator place and drag points and paint regions, and renders the overlay used for the
  check. Claude uses the same overlay to verify its own placements, and the same page lets the user review or
  correct any annotation.
- **Placement aids, not sources:** tools may help place a point precisely (snapping to the nearest outline or edge,
  filling a region up to the ink line, mirroring an L point to its R twin as a starting position). An aid only moves
  the cursor; the annotator accepts each point, and the overlay check still applies.
- **Two records per point:** `placed_by` and `checked_by`. A point counts once it is checked. Each annotation also
  records whether the user has reviewed it; metric validation (M11) uses user-reviewed annotations.
- **Integrity:** a test fails if an annotation's SHA-256 no longer matches its image (the reference changed and the
  annotation is stale), or if a landmark the vocabulary marks visible in that view is missing.

### M3 — Engine provenance and landmarks

- `Path` gains a provenance field naming the registry source that drew it (file and part `id`, or feature and
  anchor). Drawing is unchanged: every golden in `tests/golden/draw/` and every render stays identical (the golden
  format may gain the field; the geometry may not change).
- New pure function `build_landmarks(cfg, look, view) -> dict[str, (u, v)]` returning every M1 landmark the
  character has, from skeleton joints, face anchors (after emotion transforms, for emotion frames) and named part
  points.
- No bpy. Lives under `pipeline/draw/` next to `build_paths`.

### M4 — Exact render frame

A pure-Python rasteriser draws `build_paths` output into a label image (one label per region, from provenance) with
the **same framing as the Blender orthographic sprite cameras**, including the emotion camera. Framing (ortho scale,
camera location, resolution) is read from the same function or render profile the build uses, never duplicated as
constants, so a change to the cameras or the render size cannot drift the two apart.

- **Acceptance:** for every character in the registry and every view, the rasterised silhouette against the Blender render's
  silhouette has IoU ≥ 0.99, and `build_landmarks` points projected through the same framing land within 1 px of
  the matching stroke in the Blender render (spot-checked on a fixed list of landmarks).
- This is what makes the measurement loop fast (no Blender) and exact (same geometry, same frame).

### M5 — Alignment frame

Reference and render are put in one frame per view before anything is compared.

- For orthographic references (turnarounds, the default), the transform is **scale and translation only** (no
  rotation, no shear), fitted by least squares on stable landmarks (ground line, crown, shoulders, hips). The
  manifest may declare a reference as perspective or posed; those get a fuller transform and are excluded from
  gates that assume orthographic geometry.
- Close-ups and panels align on the landmarks they contain (head-only images align on head landmarks).
- Unit: head height (crown to chin), measured on each image's own landmarks.
- **Acceptance:** alignment residuals are reported per image; a residual above 2% of figure height on the stable set
  flags the reference as internally inconsistent instead of silently absorbing it.

### M6 — Multi-view reconstruction

Any two or more orthographic references of the same look, at known angles from the manifest, give 3D landmark
targets by least squares over all views that see each landmark. Front and side is the common case (front supplies
x and z, side supplies y and z); a quarter or back reference adds constraints rather than needing special code.

- The residual of each landmark across views is the **reference consistency score**. It is reported, and
  inconsistent landmarks are down-weighted (AI-generated turnarounds are not always mutually consistent).
- Any view with no reference becomes a **prediction**: the reconstructed targets projected into that view's camera
  are compared to its render.
- Landmarks seen in one view only take their missing coordinate from the archetype defaults, marked as prior, never
  as truth.

### M7 — Metrics

All in head-height units in the M5 frame, per character, per view, per emotion frame:

- **Landmark error:** per landmark, with direction (dx, dy), grouped as face, head, body, garment.
- **Face construction ratios:** head height:width, jaw width / cheekbone width, eye line, nose length, mouth
  width, chin height. Each maps to a named `face.*` or head key.
- **Region agreement:** per region IoU, boundary distance (mean and 95th-percentile, symmetric), extent and
  centroid deltas, and the row-by-row width profile difference.
- **Palette per role:** the existing `role_colour_distances`, now on checked, annotated regions instead of
  nearest-colour matching.
- **Expression fit:** for any character with an expression sheet or expression close-ups in its manifest, landmark
  error per emotion frame against the matching panel. The panel-to-emotion mapping lives in the manifest.

### M8 — Sensitivity map

For every numeric registry key a character reaches (its own file, its archetype, and every shared part file it
uses), perturb the key by a small step, rebuild through M3/M4 and record the change in every M7 metric. This gives
a Jacobian: **for every measured error, the keys that move it, and by how much.**

- **Dead-parameter test:** a key whose perturbation moves no metric in any view, for any character that sets it,
  fails a test unless it is allow-listed with a written reason. This catches the `jaw_width` class of bug
  permanently.
- **Shared-key flag:** keys in shared files are reported with every character they move, so a fix is never judged
  on one character.
- Cached against a hash of the registry; recomputed when it changes.

### M9 — Fitter

Bounded least squares (`scipy.optimize.least_squares` driven by the M8 Jacobian, with a derivative-free fallback)
over an explicit allow-list of keys.

- **Objective:** weighted landmark error + region boundary distance + per-region IoU, over all views and emotion
  frames jointly, plus a regulariser toward current values and archetype priors.
- **Constraints:** the existing gates (front IoU ≥ 0.85, side ≥ 0.84, Tier A invariants) must still hold at the
  proposed point; a proposal that breaks one is rejected.
- **Output:** a proposed JSON diff with before/after overlays and metric deltas. It never writes the registry.
- **Identifiability acceptance:** for each allow-listed key, perturbing a character's current value by ±10% and
  fitting from the perturbed state must recover the original within 2% of the key's range. The perturbation is at
  least 2.5 times that tolerance (10% of a small value can already lie inside it), clipped to the bounds; a direction
  the bounds leave inside the tolerance is untestable and left out, and the others must all recover (ruled
  2026-11-01). Keys that fail are not
  fittable and are reported, not silently fitted.

### M10 — Reports

`scripts/measure_report.py <name>` writes one image and one JSON per character:

- Reference, render and a difference overlay per view (reference-only and render-only regions coloured, landmark
  error arrows drawn).
- A table of the largest errors, each with the registry keys M8 says move it.
- Reference consistency (M6) and alignment residuals (M5).

This is the shared picture for a person and an agent: both point at the same arrow and the same key.

### M11 — Metric validation

No metric is reported as meaningful, or used in a gate, until it passes both checks:

- **Repeatability:** two independent annotation passes on the same image (Claude and the user, or two separate
  Claude passes) agree to a median landmark distance
  ≤ 1% of head height; a metric whose value moves more between the two passes than its proposed gate tolerance
  is too noisy to gate.
- **Agreement with people:** a set of at least 30 before/after render pairs (synthetic registry perturbations and
  real historical renders, including `renders/_phase6_baseline/`) is judged blind by independent scorers; a metric
  is gate-eligible only if its preference matches the majority vote on ≥ 80% of the pairs where the vote is not tied.

### M12 — Built to evolve

The tool will grow: new metrics, new placement aids, new archetypes, new kinds of reference. Each of those is an
addition, never an edit to the core.

- **Pipeline of stages** with fixed contracts: declare → annotate → align → reconstruct → measure → map sensitivity →
  fit → report. Each stage reads and writes documented, schema-checked files, so a stage can be replaced or rerun
  alone.
- **Pluggable metrics and placement aids.** Each is a registered module declaring its name, version, inputs (which
  landmarks, regions, views) and output units. Adding one is a new module plus a
  registry entry; the stages discover it. Removing one cannot break the others.
- **Reproducible results.** Every result file records the tool version, vocabulary version, plugin versions, the
  registry hash and the reference hashes. Two runs on the same inputs give identical numbers (fixed seeds), and a
  test asserts it.
- **Cache keyed on those hashes**, so measuring the ninth character, or the ninetieth, costs only that character's
  work.
- **No character, file name, view list or image size in code.** A test greps `pipeline/qa/measure/` for character
  names and fails if it finds one, like the existing debt ratchet.

### M13 — Regression guard

Measurements inform decisions; the one thing they enforce is that ground already won is not silently lost.

- **Ratchet:** a validated metric may not get worse than its recorded value by more than its tolerance (from M11
  repeatability). Recorded values live in one versioned file, updated only in a commit that includes the M10 report
  and the visual review that justify the change. A deliberate trade (a metric worsens because the render looks
  better) is allowed when that commit records the reason.
- **Targets are reported, not enforced.** The M11 data shows where scorers stop preferring the reference-closer
  render; that value is shown in reports as a target, and the pass/fail call on quality stays with the visual review.

## Non-goals

- Tuning any character. That is the quality lift, which consumes this system.
- Training a model, or using a detector as a source of annotation data.
- Replacing visual review. The Tier C scores still come from looking at the renders.
- Running Blender inside the measurement loop. Blender is used only in the M4 acceptance test.
- Changing the drawing path, the registry schema for drawing, or any render.

## Anti-goals (failure even if it works)

- A metric gated before it passes M11.
- Any guessed fact stored as data: an inferred view, an unchecked point, a detector's output.
- An annotation kept after its image changed.
- Anything in the measurement code that names a character, a file name or an image size.
- A number treated as the verdict on quality when the visual review disagrees with it.
- Any change to drawn geometry or to the render of any character.
- The fitter writing the registry, or fitting one view at the expense of the others.
- Measurement code imported by the drawing path, or bpy imported under `pipeline/qa/`.
- Numbers in pixels or in per-character units that cannot be compared across characters.

## Constraints

- Code lives in `pipeline/qa/measure/` (pure Python) and `scripts/`; only the M4 acceptance test touches Blender.
- Runtime dependencies stay within the bundled wheels (numpy, scipy, scikit-learn, Pillow). The annotation
  tool's dependencies are dev-only, in the venv, never in `blender_manifest.toml`.
- JSON Schema for the vocabulary and the annotation files, enforced in tests like every other registry file.
- Full suite green after every task; all goldens and renders identical throughout.
- Branches, not worktrees; CHANGELOG entry per significant commit.

## Decisions made by the spec author (check these)

- **No detectors as data sources.** Annotations are placed and checked by Claude or the user with an overlay
  check; tools may only aid placement. (Your direction: nothing guessed.)
- **References are described by a declared manifest**, so the tool never depends on file names like `front.jpeg`.
- **Measurements sit alongside visual review**, never replacing it; they enforce only a regression ratchet.
  (Your direction: a tool to ground us.)
- **Metric validation uses user-reviewed annotations**: a small set you look over, not every image.
- **Landmarks over full-image perceptual similarity** (CLIP, LPIPS) as the primary metric, because landmarks say
  *what* is wrong and map to registry keys; perceptual scores do not.
- **3D reconstruction from whatever views exist** (M6), because the engine is 3D and the quarter view is otherwise
  unjudgeable.
- **Validation thresholds** (0.99 rasteriser IoU, 1 px landmark projection, 1% annotation repeatability, ±10%/2%
  identifiability, 80% human agreement on ≥ 30 pairs) are my proposals; they are deliberately strict.
- The system is a separate spec and goes first; the quality lift's W0 (skills) is updated to use its reports.

## Left to the builder

- The rasteriser's polygon and stroke-width approximation, provided it meets M4's acceptance.
- The annotation tool's form (local HTML page or a small desktop window), provided it writes the M2 format and
  renders the overlay check.
- Which placement aids to build first (edge snapping, region fill, L/R mirroring).
- Exact landmark weights in the fitter objective, provided M11 validation holds.
- Task breakdown and ordering, provided each component's acceptance test lands before the next component uses it.
