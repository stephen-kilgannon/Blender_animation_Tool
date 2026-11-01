# Reference Measurement System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure every character's render against its own reference images in exact, head-height units, and map
each measured error to the registry keys that move it, without changing a single drawn stroke.

**Architecture:** A staged pure-Python tool under `pipeline/qa/measure/`: declare (manifest) → annotate → align →
reconstruct → measure → map sensitivity → fit → report. The engine side is exact: `Path` gains a `source`
provenance field, `build_landmarks` derives landmarks from engine geometry, and a rasteriser reproduces the Blender
sprite cameras from one shared framing function. Vocabulary, manifests, annotations and stage results are JSON files
with schemas; metrics and placement aids are plugins discovered from registry lists.

**Tech Stack:** Python 3.11, numpy, scipy, Pillow, jsonschema (venv), pytest; stdlib `http.server` plus one static
HTML page for the annotation tool; Blender 5.1 only for the M4 acceptance renders.

**Spec:** [docs/superpowers/specs/2026-10-21-reference-measurement-design.md](../specs/2026-10-21-reference-measurement-design.md)
(handover: [2026-10-21-reference-measurement-handover.md](../specs/2026-10-21-reference-measurement-handover.md)).

## Global Constraints

- Branch `tier-c-quality`, main checkout. No worktrees, no `isolation: "worktree"` subagents.
- Always `.venv\Scripts\python.exe -m pytest ...`; never system Python.
- **Full suite green after every task. Every golden in `tests/golden/draw/` stays byte-identical and every render
  stays pixel-identical to `renders/_measure_baseline/` (Task 1).** The golden serialisation does not gain `source`.
- Measurement code lives in `pipeline/qa/measure/` and `scripts/`. No `bpy` import anywhere under `pipeline/qa/`;
  nothing under `pipeline/draw/` imports `pipeline.qa`.
- No character name, reference file name, view list or image size in `pipeline/qa/measure/` or `scripts/measure*.py`
  (Task 7 adds the test). Views, sizes and names come from the manifest, the vocabulary, the registry or the shared
  framing module.
- Runtime dependencies: numpy, scipy, scikit-learn, Pillow (bundled wheels) plus jsonschema (already used by
  `pipeline/draw/schema.py`). The annotation tool uses only the stdlib and one static HTML/JS page; nothing new in
  `blender_manifest.toml` or `wheels/`.
- Units: every reported number is in head heights in the M5 aligned frame. Pixel values appear only in annotation
  files and in the M4 acceptance test.
- Nothing guessed is stored: manifest fields are declared after looking at the image; every landmark has
  `placed_by` and `checked_by`; no detector output is written to an annotation.
- Metrics advise; nothing in this plan writes `registry/characters/`, `registry/bodyparts/`, `registry/wardrobe/`,
  `registry/features/` or `registry/anatomy/`.
- Code style: no comments unless the WHY is non-obvious, no docstrings, YAGNI.
- After every commit: `**<short-hash>** - <one sentence>` in `CHANGELOG.md` under
  `## 2026-10-21 (reference measurement)` (new dated header when the day changes).
- Blender commands use the CLAUDE.md `$pre` prefix form. Judge a Blender run by tracebacks and artifacts, never by
  its exit code.

## Review Focus

1. **Side references that face the other way** (trevor, neil, lynx, steve face right today): the manifest's declared
   `facing` must mirror the image before alignment; a reviewer should expect an unmirrored side to fail alignment
   loudly, not produce mirrored landmark errors. Test in Task 12.
2. **A reference replaced on disk after annotation** (same name, new pixels): the annotation must be rejected as
   stale everywhere it is read, not only in the integrity test. Test in Task 9 (`load_annotation` raises).
3. **A vocabulary landmark added after annotations exist**: old annotations stay valid, the landmark reports as
   missing, and no metric silently treats it as zero. Tests in Task 2 and Task 14.
4. **Images that are not square or not 1024 px, and PNGs with alpha or a white background** (syndicate, enforcer,
   cryptolocker): annotation, overlay and region masks must use the image's own size and mode. Tests in Task 9 and
   Task 10 with a 700×1300 RGBA fixture.
5. **A perturbation that makes the registry invalid** (a negative width, an integer key stepped below its minimum):
   the sensitivity map must record the key as `invalid_step` and try the other direction, never crash the run or
   count the key as dead. Test in Task 15.

---

## File Structure

**Created**

| Path | Responsibility |
|---|---|
| `registry/measurement/vocabulary/{base,humanoid,humanoid_faceless,bot}.json` | M1 landmark and region vocabulary, layered by `extends` |
| `registry/measurement/metrics.json`, `aids.json` | Plugin lists (module path, name) |
| `registry/measurement/fit_keys.json` | M9 allow-list with bounds |
| `registry/measurement/dead_keys.json` | M8 dead-parameter allow-list with reasons |
| `registry/measurement/metric_validation.json` | M11 results: per-metric tolerance and gate eligibility |
| `registry/measurement/ratchet.json` | M13 recorded values |
| `registry/schemas/{vocabulary,reference_manifest,annotation,measure_result}.schema.json` | Schemas |
| `pipeline/character/domain/sprite_framing.py` | One source for sprite/emotion camera framing and render size |
| `pipeline/gp/domain/stroke_envelope.py` | `_envelope` moved out of the bpy module, unchanged |
| `pipeline/draw/landmarks.py` | M3 `build_landmarks` |
| `pipeline/qa/measure/__init__.py` | `TOOL_VERSION` |
| `pipeline/qa/measure/schema.py` | Load/validate the four measurement schemas |
| `pipeline/qa/measure/vocabulary.py` | Resolve layers, migrations, region selectors |
| `pipeline/qa/measure/reach.py` | Files a character reaches, registry hash, key paths |
| `pipeline/qa/measure/plugins.py` | Metric and aid discovery, `MetricSpec`, `MeasureContext` |
| `pipeline/qa/measure/stages.py` | Result headers, result read/write, cache keys |
| `pipeline/qa/measure/manifest.py` | M2 manifest load/validate, panel crops |
| `pipeline/qa/measure/annotation.py` | M2 annotation load/save/integrity/migration |
| `pipeline/qa/measure/overlay.py` | Overlay rendering for the check |
| `pipeline/qa/measure/aids/{edge_snap,region_fill,mirror}.py` | Placement aids |
| `pipeline/qa/measure/raster.py` | M4 rasteriser and render-side landmark pixels |
| `pipeline/qa/measure/align.py` | M5 |
| `pipeline/qa/measure/reconstruct.py` | M6 |
| `pipeline/qa/measure/metrics/{landmark_error,face_ratios,region_agreement,palette_roles,expression_fit}.py` | M7 plugins |
| `pipeline/qa/measure/measure.py` | Runs align → reconstruct → metrics for one character |
| `pipeline/qa/measure/sensitivity.py` | M8 |
| `pipeline/qa/measure/fit.py` | M9 |
| `pipeline/qa/measure/report.py` | M10 |
| `pipeline/qa/measure/validation.py` | M11 |
| `pipeline/qa/measure/ratchet.py` | M13 |
| `scripts/compare_renders.py` | Pixel comparison of two render trees |
| `scripts/measure_init.py`, `measure_overlay.py`, `measure_annotate.py`, `measure_run.py`, `measure_sensitivity.py`, `measure_fit.py`, `measure_report.py`, `measure_pairs.py`, `measure_validate.py`, `measure_ratchet.py` | CLIs |
| `tools/annotate/index.html` | Annotation page |
| `characters/<name>/references.json`, `characters/<name>/annotations/*.json`, `*.regions.png` | Data |
| `tests/test_measure_*.py` | One file per module |

**Modified:** `pipeline/draw/types.py` (Path `source`), `pipeline/draw/primitives/__init__.py` and
`pipeline/draw/engine.py` and `pipeline/draw/face.py` (stamp `source`),
`pipeline/character/infrastructure/assemble_characters.py` and `pipeline/render/infrastructure/render_batch.py`
(use `sprite_framing`), `pipeline/gp/infrastructure/gp_utils.py` (import `_envelope`), `tests/draw_helpers.py`
(`DRAW_REGISTRY` override), `CLAUDE.md`, `CHANGELOG.md`.

Stage results are written to `renders/measure/<name>/` (already gitignored). Committed measurement state is only
what lives under `registry/measurement/` and `characters/<name>/`.

---

## Shared definitions (used by many tasks)

- **Source string** (`Path.source`): `<registry-relative file>#<part id or parts[i]>[.<side>]`, e.g.
  `bodyparts/head/angular.json#skull`, `wardrobe/blazer.json#parts[3].L`, `features/eye.json#sclera.R`.
  `parts[i]` is the index in the file's `parts` list, used when the part has no `id`.
- **Key path:** `<registry-relative file>:<JSON Pointer>`, e.g. `characters/sasha.json:/anatomy/widths/neck_hw`.
  Allow-lists write `{character}` for the character's own file.
- **L/R:** the engine's convention, written into every vocabulary file's `convention` field: `.R` is +x, which is
  screen-right in the front render. Annotators follow it whatever the character's anatomy.
- **Render frame:** world `(u, v)` from `pipeline.draw.projection.project` (u along `screen_right(view)`, v = z).
- **Unit:** one head height = the distance between the vocabulary's `unit` landmark pair (`crown`/`chin` for
  humanoids, `head_box.top`/`head_box.bottom` for bots), measured on the render's landmarks in the aligned frame. The
  reference's own head height is reported as the metric `head_height_ratio`, so head size errors are measured rather
  than normalised away.

---

### Task 1: Render baseline and comparison script

**Files:**
- Create: `scripts/compare_renders.py`, `tests/test_compare_renders.py`

**Interfaces:**
- Produces: `compare_trees(baseline_dir: str, current_dir: str) -> dict[str, int]` mapping each relative PNG path
  to its count of differing pixels (missing file on either side → `-1`); CLI exits 1 when any value is non-zero.

- [ ] **Step 1: Write the failing tests**

```python
def test_identical_trees_report_zero(tmp_path): ...          # two copies of one 8x8 PNG -> {"a/x.png": 0}
def test_one_changed_pixel_is_counted(tmp_path): ...         # -> {"a/x.png": 1}
def test_a_missing_file_is_minus_one(tmp_path): ...          # file only in baseline -> -1
def test_cli_exits_nonzero_on_any_difference(tmp_path): ...  # subprocess, returncode == 1
```

- [ ] **Step 2: Run and see them fail** — `.venv\Scripts\python.exe -m pytest tests/test_compare_renders.py -v`,
  expect ImportError.
- [ ] **Step 3: Implement** with Pillow + numpy (`np.any(a != b, axis=-1).sum()`), skipping `_*` baseline folders
  when walking `current_dir`.
- [ ] **Step 4: Run the tests** — PASS.
- [ ] **Step 5: Capture the baseline.** Fresh build of all nine with the CLAUDE.md commands (assemble then
  `render_batch.py -- --all`), confirm 0 tracebacks, copy `renders/<name>/` for all nine to
  `renders/_measure_baseline/<name>/`. Expect 114 PNGs.
- [ ] **Step 6: Commit** `scripts/compare_renders.py` and its test; CHANGELOG entry.

---

### Task 2: M1 vocabulary

**Files:**
- Create: `registry/schemas/vocabulary.schema.json`, `registry/measurement/vocabulary/{base,humanoid,humanoid_faceless,bot}.json`,
  `pipeline/qa/measure/__init__.py`, `pipeline/qa/measure/schema.py`, `pipeline/qa/measure/vocabulary.py`,
  `tests/test_measure_vocabulary.py`

**Interfaces:**
- Produces:
  - `pipeline.qa.measure.TOOL_VERSION = "1.0.0"`
  - `schema.validate(name: str, doc: dict, label: str, registry_dir="registry") -> None`, names
    `("vocabulary", "reference_manifest", "annotation", "measure_result")`; same error format as
    `pipeline/draw/schema.py:validate`.
  - `vocabulary.vocabulary_for(cfg: dict, registry_dir="registry") -> Vocabulary`
  - `vocabulary.load_vocabulary(name: str, registry_dir="registry") -> Vocabulary` (resolves `extends` chain)
  - `@dataclass(frozen=True) Vocabulary`: `name`, `version: str`, `convention: str`, `unit: tuple[str, str]`,
    `landmarks: dict[str, dict]` (ordered), `regions: dict[str, dict]` (ordered; label index = position + 1),
    `alignment_sets: dict[str, list[str]]`, `migrations: list[dict]`; methods
    `visible(view: str) -> list[str]`, `region_for(source: str, role: str) -> str | None`,
    `label_of(region: str) -> int`.
  - `vocabulary.migrate_points(points: dict, from_version: str, vocab: Vocabulary) -> dict`

**File format** (schema enforces it):

```json
{"name": "humanoid", "extends": "base", "version": "1.0.0",
 "convention": ".R is +x: screen-right in the front render",
 "unit": ["crown", "chin"],
 "alignment_sets": {"figure": ["ground", "crown", "shoulder.L", "shoulder.R", "hip.L", "hip.R"],
                    "head": ["crown", "chin", "eye.outer.L", "eye.outer.R"]},
 "landmarks": {
   "eye.inner.L": {"group": "face", "views": ["front", "quarter"], "twin": "eye.inner.R",
                   "derive": {"part": "features/eye.json#sclera.L", "pick": "max_u"}},
   "crown": {"group": "head", "views": ["front", "side", "quarter", "back"], "extreme": "top",
             "derive": {"joint": "crown"}},
   "nose.tip": {"group": "face", "views": ["front", "side", "quarter"],
                "derive_by_view": {"front": {"anchor": "nose"},
                                   "side": {"part": "features/nose.json#*", "pick": "min_u"}}}
 },
 "regions": {"skin": {"sources": ["bodyparts/*", "features/*"], "roles": ["skin", "skin.shadow", "skin.hi"]},
             "jacket": {"sources": ["wardrobe/blazer.json", "wardrobe/hoodie.json"]}},
 "migrations": [{"version": "1.1.0", "rename": {"old.name": "new.name"}, "remove": []}]}
```

- `derive` kinds: `{"joint": name}`, `{"anchor": name}` (face anchor after the emotion transform),
  `{"part": source-glob, "pick": "min_u|max_u|min_v|max_v|centroid", "band": [lo, hi]?}` where `band` restricts to
  points whose v lies in that fraction of the matched points' own v range. `extreme` (optional) marks a landmark
  that is a whole-figure extreme, used by the M4 spot check.
- `views` names come from `front|side|quarter|back`; free-angle images use the nearest named view (Task 8).
- Content: every landmark and region the spec's M1 lists. `base`: `ground`, `crown`; `humanoid`: face and body
  lists; `humanoid_faceless` extends `humanoid`, removes face landmarks other than `crown`/`chin`/`ear.*` and adds
  `mask.*`/`visor.*` outline points; `bot`: head box corners, screen outline, antenna tips, wheel centre and radius
  points, `unit` = head box top/bottom. Derivation part names are read from the actual registry files (e.g.
  `features/eye.json` part `sclera`); a part with no id is matched as `parts[i]`.
- `vocabulary_for`: `archetype` from cfg; humanoid without `face` → `humanoid_faceless`.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_vocabulary_file_passes_its_schema(): ...
def test_extends_chain_merges_base_then_child_and_child_wins(): ...
def test_vocabulary_for_picks_faceless_for_a_humanoid_without_face(): ...   # cfg {"archetype":"humanoid"}
def test_every_derive_names_a_joint_anchor_or_existing_registry_file(): ... # joints from solve_skeleton, anchors from face_anchors
def test_every_landmark_with_a_twin_is_its_twins_twin(): ...
def test_every_alignment_set_and_unit_names_declared_landmarks(): ...
def test_adding_a_landmark_needs_no_migration(): ...      # v1.0 points dict migrates unchanged into a vocab with one extra landmark
def test_a_rename_migration_moves_the_point(): ...        # {"a": [1,2]} at 1.0.0 -> {"b": [1,2]} at 1.1.0
def test_a_removal_without_a_migration_entry_is_rejected(): ...  # load with a landmark missing vs. parent version -> ValueError
def test_every_source_of_every_character_maps_to_one_region(): ... # runs after Task 3; xfail(strict=True) until then
```

- [ ] **Step 2: Run** `.venv\Scripts\python.exe -m pytest tests/test_measure_vocabulary.py -v` — FAIL.
- [ ] **Step 3: Implement** the schema, the four files, `schema.py`, `vocabulary.py`.
  `region_for` returns the first region (vocabulary order) whose `sources` globs (`fnmatch`) match the source's file
  and whose `roles` (if given) contain the role.
- [ ] **Step 4: Run** the file, then the full suite — PASS (one strict xfail).
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 3: M3 provenance on `Path`

**Files:**
- Modify: `pipeline/draw/types.py`, `pipeline/draw/engine.py`, `pipeline/draw/face.py`
- Test: `tests/test_draw_provenance.py`

**Interfaces:**
- Produces: `Path.source: str = ""` (last field). `build_paths` output: every path has a non-empty source in the
  Shared definitions format.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("character,look,view", CASES)          # CASES as in test_draw_golden.py
def test_every_path_names_its_source(character, look, view):
    assert all(SOURCE_RE.fullmatch(p.source) for p in build_paths(...))
def test_emotion_paths_name_their_feature_file(): ...           # every sasha Angry path source starts "features/"
def test_a_mirrored_wardrobe_part_carries_its_side(): ...       # some blazer source ends ".L" and its twin ".R"
def test_styled_head_names_the_style_file(): ...                # a character with head.style -> "bodyparts/head/<style>.json#"
def test_occlusion_preserves_source(): ...                       # sources of occlude(paths) ⊆ sources of paths
```

`SOURCE_RE = r"(bodyparts|wardrobe|features)/[\w/]+\.json#[\w\[\]\-]+(\.(L|R))?"`.

- [ ] **Step 2: Run** — FAIL (no attribute `source`).
- [ ] **Step 3: Implement.** Stamp with `dataclasses.replace` where the file is known: in `build_paths` for
  bodyparts (file from `bodypart_path`/style) and wardrobe (track each part's file and index alongside
  `look["parts"]`, e.g. a parallel `sources` list in `resolve_look`'s return), in `build_face_paths` for features.
  Part label: `id` if present, else `parts[i]`; side suffix from the part's `side`. `scripts/regen_golden.py:serialise`
  is **not** changed.
- [ ] **Step 4: Run** this file, `tests/test_draw_golden.py`, and the full suite — all PASS, golden files untouched
  (`git status tests/golden` clean). Remove the strict xfail from Task 2's region test and make it pass by
  completing `regions` in the vocabulary.
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 4: M3 `build_landmarks`

**Files:**
- Create: `pipeline/draw/landmarks.py`, `tests/test_draw_landmarks.py`

**Interfaces:**
- Consumes: `Vocabulary` (Task 2) passed in as a plain dict of landmark entries (so `pipeline/draw` does not import
  `pipeline.qa`); `Path.source` (Task 3).
- Produces: `build_landmarks(cfg: dict, look: str, view: str, landmarks: dict, registry_dir="registry",
  emotion: str | None = None) -> dict[str, tuple[float, float]]` — world `(u, v)`; a landmark not visible in `view`
  or whose derivation matches nothing is absent (never defaulted). With `emotion`, face landmarks come from the
  emotion build and anchors after `apply_emotion`; body landmarks from the look build.

- [ ] **Step 1: Write the failing tests**

```python
def test_joint_landmark_is_the_projected_joint(): ...      # sasha front crown == project(skeleton["crown"].pos)[:2]
def test_anchor_landmark_moves_with_the_emotion(): ...     # brow anchor v differs Neutral vs Angry by the registry dv * scale
def test_part_pick_max_u_is_the_matched_points_maximum(): ...
def test_band_restricts_to_the_part_v_fraction(): ...
def test_landmark_not_visible_in_the_view_is_absent(): ... # e.g. eye.inner.R absent in side
def test_unmatched_part_glob_is_absent_not_zero(): ...
@pytest.mark.parametrize("character", ALL)                  # glob of registry/characters
def test_every_visible_vocabulary_landmark_is_produced_for_every_view(character): ...
def test_build_paths_output_is_unchanged_by_calling_build_landmarks(): ...
def test_pipeline_draw_never_imports_pipeline_qa(): ...    # AST walk of pipeline/draw/**/*.py
```

- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement** with `solve_skeleton`, `face_anchors`, `apply_emotion`, `feature_scale` and
  `build_paths`; picks over `project(point, view)[:2]` for paths whose `source` matches the glob.
- [ ] **Step 4: Run** this file and the full suite — PASS. If a vocabulary landmark is not produced for a character
  that has the part, fix the vocabulary derivation, not the test.
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 5: M4 shared framing

**Files:**
- Create: `pipeline/character/domain/sprite_framing.py`, `pipeline/gp/domain/stroke_envelope.py`,
  `tests/test_sprite_framing.py`
- Modify: `pipeline/character/infrastructure/assemble_characters.py:109-147`,
  `pipeline/render/infrastructure/render_batch.py:16-17`, `pipeline/gp/infrastructure/gp_utils.py:73-79`

**Interfaces:**
- Produces:
  - `RENDER_RESOLUTION = (1024, 1024)` (render_batch reads it; assemble keeps its own 512 save-time size, which
    render_batch overrides)
  - `@dataclass(frozen=True) CameraFraming`: `name: str` (`front|side|quarter|emotion`), `view: str`,
    `location: tuple`, `rotation: tuple`, `ortho_scale: float`, `center_v: float`
  - `sprite_cameras(z_min: float, z_max: float) -> dict[str, CameraFraming]` — exactly today's numbers
    (`_FRAME_FILL = 0.97`, distance 6.0, emotion centre `z_max - h*0.12`, emotion scale `h*0.22/0.97`)
  - `frame_bounds(stroke_specs: list) -> tuple[float, float]` — z extent of the strokes Blender's `bound_box` covers
  - `to_pixel(u: float, v: float, cam: CameraFraming, resolution=RENDER_RESOLUTION) -> tuple[float, float]`
  - `stroke_envelope.envelope(i, n, cyclic, taper) -> float` (moved verbatim; gp_utils imports it)

- [ ] **Step 1: Write the failing tests**

```python
def test_cameras_reproduce_todays_numbers(): ...     # sprite_cameras(0.0, 5.0)["front"].ortho_scale == 5.0/0.97, location (0,-6,2.5)
def test_emotion_camera_frames_the_head(): ...        # center_v == 5.0 - 5.0*0.12, ortho == 5.0*0.22/0.97
def test_to_pixel_maps_camera_centre_to_image_centre(): ...   # (0, center_v) -> (512, 512)
def test_to_pixel_v_up_is_row_up(): ...
def test_assemble_and_render_import_the_shared_module(): ...   # AST: no literal 1024 in render_batch, no 0.97 in assemble
```

- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Probe Blender.** In a live MCP session (or headless `--python-expr`), open each built
  `characters/<name>/<name>.blend`, and record `gp_obj.bound_box` z extent and `scene.frame_current` at assemble
  time. Compare with `frame_bounds` computed from the same frame's specs (frame 1: first look front body + Neutral
  face) with and without stroke radius. Pick the variant that matches all nine to 1e-6 and pin it in a test:
  `test_frame_bounds_matches_blender_bound_box` using the nine recorded extents as a fixture
  `tests/fixtures/bound_box_z.json` (written by this step, with the Blender version recorded in it). If no variant
  matches, stop and report: framing cannot be shared exactly.
- [ ] **Step 4: Implement** the module and switch `_add_sprite_cameras` to `sprite_cameras(*frame_bounds(specs))`
  (specs passed in from `_draw_engine_looks`), `render_batch` to `RENDER_RESOLUTION`, gp_utils to `envelope`.
- [ ] **Step 5: Run** the full suite — PASS. Rebuild all nine, render all, then
  `.venv\Scripts\python.exe scripts/compare_renders.py renders/_measure_baseline renders` — expect 114 files, all 0.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 6: M4 rasteriser and acceptance

**Files:**
- Create: `pipeline/qa/measure/raster.py`, `tests/test_measure_raster.py`, `tests/test_measure_raster_blender.py`
- Modify: `tests/draw_helpers.py` (`REG = os.environ.get("DRAW_REGISTRY", str(ROOT / "registry"))`, used by Task 16)

**Interfaces:**
- Consumes: `sprite_cameras`, `frame_bounds`, `to_pixel`, `envelope` (Task 5); `Vocabulary.region_for`/`label_of`
  (Task 2); `build_landmarks` (Task 4).
- Produces:
  - `render_frame(cfg, look, view, registry_dir="registry", emotion=None) -> CameraFraming` (the camera Blender
    would use: `emotion` given → the emotion camera; bounds from `frame_bounds` over exactly the strokes Task 5
    pinned as the ones `bound_box` covers)
  - `rasterise(cfg, look, view, vocab, registry_dir="registry", emotion=None) -> np.ndarray` (uint8 labels, shape
    `RENDER_RESOLUTION[::-1]`, 0 = background, painted in `sort_key` order after `occlude`, so later paths cover
    earlier ones)
  - `landmark_pixels(cfg, look, view, vocab, registry_dir="registry", emotion=None) -> dict[str, tuple[float, float]]`
  - `stroke_radius_px(path, cfg, cam) -> float`

Emotion frames rasterise the first look's front body plus the emotion face, as `assemble_characters` keys them.

- [ ] **Step 1: Write the failing unit tests**

```python
def test_a_closed_square_path_fills_its_pixels(): ...
def test_a_later_path_covers_an_earlier_one(): ...       # label of overlap == later path's region
def test_line_roles_draw_only_their_stroke(): ...        # an open "line" path labels a band of width 2*radius_px, no fill
def test_labels_follow_the_vocabulary_regions(): ...     # sasha front: label set ⊆ vocab labels; skin and jacket present
def test_emotion_frame_uses_the_emotion_camera(): ...
def test_rasterise_is_deterministic(): ...
```

- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement.** Polygon fills and round-capped strokes of radius `line_width/1000 * envelope` world
  units through `to_pixel`, at 4× supersampling, downsampled by majority label. Fill rule, outline strokes on fill
  materials (adapter `OUTLINE_ROLE`) and overlay strokes follow `pipeline/draw/adapter.py`; match the GP fill rule
  observed in Step 5, not an assumed one.
- [ ] **Step 4: Run** the unit tests — PASS.
- [ ] **Step 5: Write the Blender acceptance test** (`test_measure_raster_blender.py`, skipped with a reason when
  `renders/<name>/` is missing):

```python
@pytest.mark.parametrize("character,look,view", ALL_LOOK_VIEWS + ALL_EMOTIONS)
def test_raster_silhouette_matches_blender(character, look, view):
    assert iou(rasterise(...) > 0, load_render_mask(blender_png)) >= 0.99
@pytest.mark.parametrize("character,look,view", ALL_LOOK_VIEWS)
def test_extreme_landmarks_land_within_1px(...):     # vocab landmarks with "extreme": crown row == mask top row + radius_px, ±1
@pytest.mark.parametrize("character", WITH_EMOTIONS)
def test_iris_centres_land_within_1px(character):    # centroid of exact iris-palette pixels per eye in emotion_neutral.png
```

  The blender PNG is `silhouette_<look>_<view>.png` for views and `emotion_<e>.png` for emotions.
- [ ] **Step 6: Run** it against the Task 5 renders. Iterate on the rasteriser (never on thresholds) until every
  case passes; record the minimum IoU in the commit message.
- [ ] **Step 7: Commit**; CHANGELOG with the minimum IoU.

---

### Task 7: M12 core — stages, reach, plugins, the no-names ratchet

**Files:**
- Create: `registry/schemas/measure_result.schema.json`, `registry/measurement/metrics.json` (empty list),
  `registry/measurement/aids.json` (empty list), `pipeline/qa/measure/{reach,plugins,stages}.py`,
  `tests/test_measure_core.py`, `tests/test_measure_no_names.py`

**Interfaces:**
- Produces:
  - `reach.reached_files(cfg: dict, name: str, registry_dir="registry") -> list[str]` — registry-relative, sorted:
    the character file, its anatomy file, every bodypart (styled) and feature its archetype lists, every wardrobe
    piece in any look, every vocabulary layer.
  - `reach.registry_hash(cfg, name, registry_dir="registry") -> str` — sha256 over `path\0bytes` of those files.
  - `reach.numeric_keys(doc: dict) -> list[str]` — JSON Pointers to every int/float leaf (bools excluded).
  - `reach.get_key(registry_dir, key_path) -> float`, `reach.set_key(registry_dir, key_path, value) -> None`.
  - `plugins.MetricSpec(name, version, needs: frozenset[str], units: str)` where `needs` ⊆
    `{"landmarks","regions","palette","expressions"}`; `plugins.MeasureContext` (dataclass: `name`, `cfg`,
    `vocab`, `manifest`, `annotations`, `aligned`, `reconstruction`, `render_landmarks`, `render_labels`,
    `ref_labels`, `palette`); `plugins.load_metrics(registry_dir) -> list[module]` (each module has `SPEC:
    MetricSpec` and `compute(ctx) -> list[dict]`); `plugins.load_aids(registry_dir) -> dict[str, module]` (each has
    `NAME`, `VERSION`, `apply(image: PIL.Image, point: tuple, params: dict) -> dict`).
  - `stages.STAGES = ("declare","annotate","align","reconstruct","measure","sensitivity","fit","report")`;
    `stages.header(stage, cfg, name, registry_dir, reference_hashes: dict, plugins: dict) -> dict` (tool,
    vocabulary, plugin versions, registry hash, reference hashes); `stages.write_result(stage, name, doc, out_root=
    "renders/measure") -> str` (validates against `measure_result` `$defs/<stage>` first);
    `stages.read_result(stage, name, out_root) -> dict | None` returns `None` when its header's hashes no longer
    match the inputs (cache miss).

- [ ] **Step 1: Write the failing tests**

```python
def test_reached_files_include_styled_bodyparts_and_every_look_piece(): ...
def test_registry_hash_changes_when_a_reached_file_changes(tmp_path): ...    # copy registry, edit wardrobe -> new hash
def test_registry_hash_ignores_an_unreached_file(tmp_path): ...
def test_numeric_keys_excludes_bools_and_includes_array_items(): ...          # {"a":[1.0,2],"b":true} -> ["/a/0","/a/1"]
def test_set_key_round_trips(tmp_path): ...
def test_a_listed_metric_is_discovered_and_removing_one_breaks_nothing(tmp_path): ...
def test_write_result_rejects_a_doc_missing_its_header(tmp_path): ...
def test_read_result_is_a_miss_after_the_registry_changes(tmp_path): ...
# test_measure_no_names.py
def test_measure_code_names_no_character(): ...   # names = stems of registry/characters/*.json; scan pipeline/qa/measure/**, scripts/measure*.py
def test_measure_code_names_no_reference_file(): ...  # string literals ending .jpeg/.jpg/.png
def test_measure_code_has_no_image_size_or_view_list(): ...  # int literals 512/1024; tuple/list literals of view names
def test_nothing_under_pipeline_qa_imports_bpy(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** this and the full suite — PASS.
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 8: M2 reference manifest

**Files:**
- Create: `registry/schemas/reference_manifest.schema.json`, `pipeline/qa/measure/manifest.py`,
  `scripts/measure_init.py`, `tests/test_measure_manifest.py`, `characters/<name>/references.json` ×9

**Interfaces:**
- Produces:
  - Manifest: `{"character": str, "images": [{"file": str, "view": "front|side|back|quarter" | {"angle": deg},
    "kind": "turnaround|closeup|expression_sheet|pose", "look": str, "projection": "orthographic|perspective|posed",
    "facing": "left|right" (side and angled views only: the screen direction the character's nose points),
    "align": "figure|head", "panels": [{"id": str, "box": [x0,y0,x1,y1], "view": ..., "emotion": str?,
    "align": ...}]?}]}`. Every descriptive field is required and non-empty; `look` must be in the character's
    `looks`; `emotion` in `EMOTIONS`.
  - `load_manifest(name: str, characters_dir="characters", registry_dir="registry") -> dict` (validates; raises on a
    listed file that does not exist).
  - `measurement_units(manifest) -> list[Unit]`, `Unit(image: str, panel: str | None, view, kind, look, emotion,
    projection, facing, align, box)` — one per image or panel.
  - `nearest_view(view) -> str` for `{"angle": deg}`.
  - `scripts/measure_init.py <name>`: writes the skeleton (only `file`, everything else `""`) and refuses to
    overwrite an existing manifest.
- Render facing: the engine's side render faces screen-left (−u; confirm from `renders/sasha/turnaround_office_side.png`
  in Step 4 and record it as a constant derived in the test, not assumed).

- [ ] **Step 1: Write the failing tests**

```python
def test_init_lists_only_image_files_with_empty_fields(tmp_path): ...  # .jpeg/.jpg/.png yes, .md/.mp4/.blend no
def test_init_refuses_to_overwrite(tmp_path): ...
def test_a_skeleton_manifest_fails_the_schema(tmp_path): ...
def test_a_look_not_in_the_registry_is_rejected(): ...
def test_panels_expand_to_one_unit_each(): ...
@pytest.mark.parametrize("name", CHARACTERS_WITH_MANIFESTS)
def test_every_committed_manifest_validates(name): ...
def test_no_manifest_lists_a_file_outside_its_folder(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement** the schema, loader, CLI.
- [ ] **Step 4: Declare the nine manifests.** For each character, run `measure_init.py`, then **view every image**
  and fill each field from what it shows (view, kind, look from `character_spec.md` and the outfit drawn, facing,
  projection). `neil/side.jpg` duplicates `side.jpeg`: list one and note the duplicate in the commit message.
  `sasha/expressions.jpeg`: view it, measure the 3×3 panel boxes in pixels, and name each panel's emotion; a panel
  that shows no registry emotion is left out. `sasha/silhouette.jpeg` gets `kind: "turnaround"` only if it is a
  drawing of the character, otherwise omitted. `characters/poster.png` and `characters/hacker/` get no manifest.
- [ ] **Step 5: Run** the full suite — PASS.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 9: M2 annotation format, integrity, overlay

**Files:**
- Create: `registry/schemas/annotation.schema.json`, `pipeline/qa/measure/annotation.py`,
  `pipeline/qa/measure/overlay.py`, `scripts/measure_overlay.py`, `tests/test_measure_annotation.py`,
  `tests/fixtures/measure/tall_rgba.png` (700×1300 RGBA)

**Interfaces:**
- Produces:
  - File `characters/<name>/annotations/<image-stem>[.<panel>].json`:
    `{"image": str, "panel": str|null, "sha256": str, "size": [w, h], "vocabulary": {"name", "version"},
    "points": {"<landmark>": {"xy": [x, y], "placed_by": str, "placed_at": iso, "checked_by": str|null,
    "checked_at": iso|null}}, "not_visible": [str], "regions": {"file": str, "labels": {"<int>": "<region>"}} | null,
    "user_reviewed": {"by": str, "at": iso} | null}`. Pixel coordinates are in the full image, not the panel.
    `not_visible` lists landmarks the vocabulary marks visible but the image hides (an arm across a hip), declared
    by the annotator.
  - `load_annotation(path, characters_dir="characters", registry_dir="registry") -> dict` — validates, raises
    `StaleAnnotation` on sha mismatch, migrates points to the current vocabulary version.
  - `checked_points(ann) -> dict[str, tuple[float, float]]` — only points with `checked_by`.
  - `missing_landmarks(ann, unit, vocab) -> list[str]` — visible in the unit's view, not checked, not `not_visible`.
  - `load_region_labels(ann, ...) -> np.ndarray` (label image in vocabulary label indices, same size as the image).
  - `save_annotation(path, ann) -> None` (sorted keys, `\n` newlines).
  - `overlay.render_overlay(image_path, ann, vocab, box=None) -> PIL.Image` — points with labels, L in one colour
    and R in another, unchecked points hollow, regions at 40% alpha.
  - `scripts/measure_overlay.py <name> <annotation-stem> [--out PATH]` writes the overlay PNG (default
    `renders/measure/<name>/overlay_<stem>.png`).

- [ ] **Step 1: Write the failing tests**

```python
def test_load_rejects_an_annotation_whose_image_changed(tmp_path): ...     # StaleAnnotation
def test_unchecked_points_do_not_count(): ...
def test_missing_lists_visible_unchecked_not_declared_hidden(): ...
def test_old_vocabulary_version_migrates_on_load(): ...
def test_overlay_uses_the_images_own_size_and_mode(): ...                   # tall RGBA fixture -> overlay 700x1300
def test_region_labels_must_match_image_size(tmp_path): ...                 # wrong size -> ValueError
@pytest.mark.parametrize("path", ALL_COMMITTED_ANNOTATIONS)                 # empty until Task 11; collects zero cases
def test_committed_annotation_is_current_and_complete(path): ...            # not stale, missing_landmarks == []
@pytest.mark.parametrize("path", ALL_COMMITTED_ANNOTATIONS)
def test_committed_annotation_migrates_to_the_current_vocabulary(path): ... # every migration entry applies cleanly
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** this and the full suite — PASS.
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 10: M2 annotation tool and placement aids

**Files:**
- Create: `scripts/measure_annotate.py`, `tools/annotate/index.html`,
  `pipeline/qa/measure/aids/{__init__,edge_snap,region_fill,mirror}.py`, `tests/test_measure_aids.py`,
  `tests/test_measure_annotate_server.py`
- Modify: `registry/measurement/aids.json` (lists the three)

**Interfaces:**
- Consumes: `load_manifest`, `measurement_units`, `load_annotation`, `save_annotation`, `render_overlay`,
  `load_aids`.
- Produces:
  - `scripts/measure_annotate.py <name> [--port 8765] [--who claude|user]`: stdlib `ThreadingHTTPServer` bound to
    `127.0.0.1`. Routes: `GET /` page; `GET /api/units`; `GET /api/image/<unit>`; `GET /api/annotation/<unit>`;
    `GET /api/vocabulary`; `POST /api/annotation/<unit>` (validates, writes `placed_by`/`checked_by` as `--who`
    with timestamps, preserves other people's records); `POST /api/aid/<name>` (body `{unit, xy, params}` → aid
    result); `GET /api/overlay/<unit>` (PNG from `render_overlay`); `POST /api/regions/<unit>` (PNG body → saves
    `<stem>.regions.png` in label indices).
  - Aids: `edge_snap.apply` → `{"xy": nearest strong edge within params["radius"] px}` (Sobel magnitude, numpy);
    `region_fill.apply` → `{"mask_png": base64}` flood fill bounded by dark ink (luminance < params["ink"]);
    `mirror.apply` → `{"xy": reflection of the twin across params["axis_x"]}`. Aids only return suggestions; the
    page shows them and places nothing until the annotator accepts.
  - Page: shows the unit image (cropped to panel box when present), the landmark list for the unit's view with
    status (missing / placed / checked / not visible), click-to-place, drag, accept-suggestion, mark-checked,
    mark-not-visible, a region paint brush and fill, overlay toggle, user-review toggle.

- [ ] **Step 1: Write the failing tests**

```python
def test_edge_snap_moves_to_the_edge_within_radius(): ...   # synthetic step edge at x=40, click (35,20), radius 8 -> x==40
def test_edge_snap_leaves_the_point_when_no_edge_is_near(): ...
def test_region_fill_stops_at_ink(): ...
def test_mirror_reflects_across_the_axis(): ...
def test_server_round_trips_an_annotation(tmp_path): ...    # start on port 0 in a thread, POST, GET equal
def test_server_records_who_placed_and_checked(tmp_path): ...
def test_server_refuses_a_point_not_in_the_vocabulary(tmp_path): ...   # 400
def test_server_binds_to_localhost_only(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5: Manual check.** Start the tool for sasha, place three points on `front.jpeg`, use each aid once,
  save, and open the overlay. Ask the user to try it and give feedback before Task 11 relies on it.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 11: Annotate the starting set

**Files:**
- Create: `characters/<name>/annotations/*.json`, `*.regions.png` for every unit of every manifest

**Interfaces:**
- Produces: complete, checked annotations; `test_committed_annotation_is_current_and_complete` collects every one
  and passes.

Per unit, in this order: sasha (all units, including expression panels) first, then the other eight.

- [ ] **Step 1: Place.** Using the tool's API (or the page), place every landmark visible in the unit's view with
  `placed_by: "claude"`. Declare `not_visible` only for landmarks actually hidden in the image. Paint regions.
- [ ] **Step 2: Check.** Write the overlay with `scripts/measure_overlay.py`, view it with the Read tool at full
  size and crops of the face, move any point that is off, and only then set `checked_by: "claude"`. Overlays are
  not committed.
- [ ] **Step 3: Run** `.venv\Scripts\python.exe -m pytest tests/test_measure_annotation.py -v` — PASS.
- [ ] **Step 4: Commit** after sasha, and again after each further character; CHANGELOG each time.
- [ ] **Step 5: User review.** Ask the user to review, in the tool, sasha front and side, one expression panel, and
  one front image from a corp character (white-background PNG). Their corrections are saved with their name;
  `user_reviewed` set. This subset is the M11 validation set.

---

### Task 12: M5 alignment

**Files:**
- Create: `pipeline/qa/measure/align.py`, `tests/test_measure_align.py`

**Interfaces:**
- Consumes: `checked_points`, `Unit`, `Vocabulary.alignment_sets`/`unit`, `landmark_pixels`/`build_landmarks`,
  `render_frame`.
- Produces:
  - `@dataclass Alignment`: `scale: float`, `translation: tuple[float, float]`, `mirrored: bool`,
    `residuals: dict[str, float]` (per stable landmark, head heights), `residual_frac: float` (max residual /
    figure height), `inconsistent: bool` (`residual_frac > 0.02`), `head_height: float` (render, world units),
    `head_height_ratio: float`.
  - `align_unit(unit, ann, render_points: dict, vocab) -> Alignment` — scale + translation only for
    `projection == "orthographic"` (closed-form least squares on the unit's alignment set, image y flipped,
    mirrored when `facing` differs from the render's facing); `perspective`/`posed` get a similarity with rotation
    and are flagged `orthographic=False` for gates.
  - `to_head_units(points_world: dict, alignment) -> dict` and `ref_to_head_units(points_px: dict, alignment) -> dict`
    — both in render-world coordinates divided by `head_height`, origin at the render's `ground` (`v`) and
    centreline (`u = 0`).
- Requires ≥ 2 stable landmarks; fewer raises naming the missing ones.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_scaled_shifted_copy_aligns_with_zero_residual(): ...
def test_alignment_never_rotates_an_orthographic_reference(): ...
def test_a_right_facing_side_is_mirrored_before_fitting(): ...       # Review Focus 1
def test_an_unmirrored_opposite_facing_side_is_flagged_inconsistent(): ...
def test_inconsistent_reference_is_flagged_above_two_percent(): ...
def test_head_units_put_crown_minus_chin_at_one(): ...
def test_head_only_unit_aligns_on_the_head_set(): ...
def test_too_few_stable_landmarks_raises_naming_them(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** this and the full suite — PASS.
- [ ] **Step 5: Real data check.** Align every annotated unit and list `residual_frac`; any flagged reference is
  reported in the commit message, not tuned away.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 13: M6 multi-view reconstruction

**Files:**
- Create: `pipeline/qa/measure/reconstruct.py`, `tests/test_measure_reconstruct.py`

**Interfaces:**
- Consumes: aligned reference points per unit (Task 12), view azimuths from `pipeline.draw.projection.VIEW_AZIMUTH`
  plus `back = pi` and declared angles.
- Produces:
  - `reconstruct(look_units: list[tuple[Unit, dict]], prior: dict[str, Vec3]) -> Reconstruction` where `prior` is
    the render's own 3D landmark positions (archetype defaults through the engine).
  - `@dataclass Reconstruction`: `targets: dict[str, tuple[float, float, float]]`,
    `consistency: dict[str, float]` (RMS residual across views, head heights), `prior_axes: dict[str, list[str]]`
    (axes taken from the prior), `weights: dict[str, float]` (`1 / (1 + (consistency/0.02)**2)`).
  - `predict(reconstruction, view: str) -> dict[str, tuple[float, float]]` — projected targets for a view with no
    reference.
- Only orthographic units contribute. Each unit gives two linear equations per landmark (u = x cosθ + y sinθ,
  v = z); solve per landmark with `numpy.linalg.lstsq` over the axes the views constrain; unconstrained axes take
  the prior and are listed in `prior_axes`.

- [ ] **Step 1: Write the failing tests**

```python
def test_front_and_side_recover_a_known_point(): ...
def test_a_back_view_adds_constraints_without_special_code(): ...
def test_inconsistent_views_raise_the_landmark_residual_and_lower_its_weight(): ...
def test_one_view_landmark_takes_depth_from_the_prior_and_says_so(): ...
def test_prediction_projects_into_an_unreferenced_view(): ...           # quarter
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5: Commit**; CHANGELOG.

---

### Task 14: M7 metrics and the measure stage

**Files:**
- Create: `pipeline/qa/measure/metrics/{__init__,landmark_error,face_ratios,region_agreement,palette_roles,expression_fit}.py`,
  `pipeline/qa/measure/measure.py`, `scripts/measure_run.py`, `tests/test_measure_metrics.py`
- Modify: `registry/measurement/metrics.json` (lists the five, version `1.0.0` each)

**Interfaces:**
- Consumes: `MeasureContext`, `load_metrics`, `align_unit`, `reconstruct`, `rasterise`, `landmark_pixels`,
  `load_region_labels`, `pipeline.qa.reference_metrics.role_colour_distances` logic (reused through a new pure
  helper that takes masks instead of nearest-colour matching).
- Produces:
  - Each metric `compute(ctx) -> list[dict]` of rows `{"metric", "version", "unit": <unit id>, "view", "emotion",
    "key": <landmark|region|ratio|role>, "group", "value", "dx"?, "dy"?, "units": "head"|"iou"|"deltaE"}`.
  - `landmark_error`: per checked landmark, `value = hypot(dx, dy)`, grouped face/head/body/garment; landmarks
    missing on either side produce a row with `value: null, "missing": "reference"|"render"` (Review Focus 3).
    Includes `head_height_ratio`. Predicted views (Task 13) produce rows with `"predicted": true`.
  - `face_ratios`: head height:width, jaw width / cheekbone width, eye line, nose length, mouth width, chin height,
    each with `"maps_to"` the registry key it names (declared in the module as a table of vocabulary landmark pairs →
    key path; no character names).
  - `region_agreement`: per region IoU, symmetric boundary distance mean and p95 (scipy `distance_transform_edt`),
    extent and centroid deltas, row-by-row width profile difference (mean abs, head units).
  - `palette_roles`: per role, distance between the render's palette colour and the mean reference colour inside
    that role's annotated region.
  - `expression_fit`: for units with `emotion`, `landmark_error` rows against `build_landmarks(..., emotion=e)`.
  - `measure.run(name, characters_dir="characters", registry_dir="registry", out_root="renders/measure") -> dict`
    — builds the context, runs every listed metric whose `needs` the character satisfies, writes the `measure`
    result with header; returns it. Fixed seeds; output sorted.
  - `scripts/measure_run.py <name>|--all`.

- [ ] **Step 1: Write the failing tests**

```python
def test_landmark_error_is_zero_when_reference_equals_render(): ...     # synthetic annotation = projected render points
def test_landmark_error_direction_signs(): ...                          # ref shifted +0.1 head right -> dx == +0.1
def test_a_landmark_missing_on_one_side_is_reported_not_zero(): ...
def test_face_ratios_name_their_registry_key(): ...                      # every maps_to resolves with reach.get_key
def test_region_iou_and_boundary_distance_on_known_masks(): ...
def test_palette_uses_annotated_regions(): ...
def test_expression_fit_compares_to_the_matching_emotion(): ...
def test_a_metric_whose_needs_are_unmet_is_skipped_not_failed(): ...    # faceless character, face_ratios
def test_two_runs_give_identical_results(tmp_path): ...                 # M12 reproducibility
def test_result_header_records_versions_and_hashes(tmp_path): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** this and the full suite — PASS.
- [ ] **Step 5:** `.venv\Scripts\python.exe scripts/measure_run.py --all`; confirm nine results, no tracebacks.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 15: M8 sensitivity map and the dead-parameter test

**Files:**
- Create: `pipeline/qa/measure/sensitivity.py`, `scripts/measure_sensitivity.py`,
  `registry/measurement/dead_keys.json`, `tests/test_measure_sensitivity.py`, `tests/test_dead_parameters.py`

**Interfaces:**
- Consumes: `reached_files`, `numeric_keys`, `set_key`, `registry_hash`, `measure.run`.
- Produces:
  - `step_for(value: float | int) -> float` — ints `+1`; floats `max(abs(v) * 0.05, 0.01)`.
  - `build_signature(cfg, name, registry_dir) -> str` — sha256 of `serialise(build_paths(...))` for every look ×
    view and every emotion, plus `build_palette` and the `line_width_for` of every weight class. A key that leaves
    this unchanged cannot move any metric.
  - `perturb(name, key_path, registry_dir, work_dir) -> dict` — copies the registry into `work_dir` once, applies
    `+step` (falls back to `-step` when the build raises or schema validation fails), restores after;
    returns `{"key", "step", "status": "ok"|"invalid_step"|"dead", "signature_changed": bool, "deltas": {row_id:
    delta}}`.
  - `sensitivity_map(name, registry_dir="registry", workers=os.cpu_count()) -> dict` — every numeric key in every
    reached file; parallel with `concurrent.futures.ProcessPoolExecutor`; written as the `sensitivity` result,
    cached on registry hash + annotation hashes.
  - `keys_moving(sensitivity, row_id, top=5) -> list[tuple[key_path, delta_per_step]]`
  - `shared_key_report(registry_dir) -> dict[key_path, list[character]]` for keys outside `characters/`.
  - `dead_keys.json`: `[{"key": "characters/{character}.json:/face/proportions/jaw_width", "reason": str}]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_step_for_ints_and_floats(): ...
def test_a_key_that_changes_geometry_changes_the_signature(): ...       # anatomy/widths/neck_hw
def test_an_invalid_step_tries_the_other_direction(tmp_path): ...       # Review Focus 5
def test_a_key_invalid_both_ways_is_recorded_not_raised(tmp_path): ...
def test_shared_keys_list_every_character_they_reach(): ...
def test_the_map_is_reused_while_the_registry_is_unchanged(tmp_path): ...
# test_dead_parameters.py — character and archetype keys of every character (signature only, fast)
@pytest.mark.parametrize("character", ALL)
def test_no_unlisted_dead_key(character): ...
def test_every_allow_listed_dead_key_is_still_dead(): ...               # a stale allow-list entry fails too
def test_every_allow_list_entry_has_a_reason(): ...
```

- [ ] **Step 2: Run** — FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `tests/test_dead_parameters.py` with an **empty** allow-list. Expected: FAIL, naming at least
  `/face/proportions/jaw_width`, `chin_width`, `cheekbone_width`, `forehead_width` for every humanoid with a face.
  Record the full list in the commit message: this run is the proof the test works.
- [ ] **Step 5: Allow-list** each reported key with a written reason. The four face proportions get "read by no
  code (`pipeline/draw/face.py` lists them only in `_REQUIRED_PROPORTIONS`); wiring or deleting them is quality-lift
  work". Any other key found dead is reported to the user before it is allow-listed. Run — PASS.
- [ ] **Step 6:** `scripts/measure_sensitivity.py --all`; report metric-insensitive keys (geometry changes but no
  metric row moves) in the commit message.
- [ ] **Step 7: Commit**; CHANGELOG.

---

### Task 16: M9 fitter

**Files:**
- Create: `pipeline/qa/measure/fit.py`, `scripts/measure_fit.py`, `registry/measurement/fit_keys.json`,
  `tests/test_measure_fit.py`

**Interfaces:**
- Consumes: `sensitivity_map`, `measure.run`, `rasterise`, `set_key`, `reference_metrics.load_reference_mask`,
  `DRAW_REGISTRY` override (Task 6).
- Produces:
  - `fit_keys.json`: `[{"key": "characters/{character}.json:/anatomy/widths/neck_hw", "min": 0.1, "max": 0.4}]`
    — starts with the `anatomy.widths`, `anatomy.girths`, `face.proportions` (live ones), `face.eyes`, `face.brows`
    keys that M8 shows move a landmark or region metric; bounds from the schema where it has them, otherwise
    ±50% of the largest value across the nine.
  - `objective(x, ctx) -> np.ndarray` — concatenated residuals over **all** views and emotion frames: landmark
    `dx, dy` × weight (`reconstruction.weights`), region p95 boundary distance, `1 - IoU` per region, and
    `lambda * (x - x0) / range` with `lambda = 0.1`.
  - `propose(name, registry_dir="registry", keys=None) -> Proposal` — `scipy.optimize.least_squares(method="trf",
    bounds=...)` with `jac` from M8 finite differences; on non-convergence, `scipy.optimize.minimize(method=
    "Powell", bounds=...)`.
  - `@dataclass Proposal`: `diff: dict[key_path, (before, after)]`, `metric_deltas: dict`, `gates: dict[str,
    bool]`, `accepted: bool`, `overlays: list[str]`.
  - `check_gates(name, proposal_registry_dir) -> dict[str, bool]` — raster front IoU ≥ 0.85 and side ≥ 0.84 against
    the reference masks, and `pytest tests/test_draw_invariants.py` in a subprocess with
    `DRAW_REGISTRY=proposal_registry_dir`. Any False → `accepted = False`.
  - `identifiability(name, key) -> dict` — perturb current value ±10% (at least 2.5 tolerances, clipped to the
    bounds; see the spec), set synthetic targets to the unperturbed
    render's own landmarks and regions, fit that key alone, `recovered = abs(fit - original) <= 0.02 * range`.
  - `scripts/measure_fit.py <name> [--keys k1,k2]` writes `renders/measure/<name>/proposal.json` and overlays;
    never writes `registry/`.

- [ ] **Step 1: Write the failing tests**

```python
def test_fit_recovers_a_perturbed_key_from_synthetic_targets(): ...    # sasha neck_hw, +10% -> back within 2% of range
def test_fit_uses_every_view_and_emotion(): ...                        # residual vector length == sum over all units
def test_a_proposal_that_breaks_a_gate_is_rejected(): ...              # bound neck_hw far out -> gates["front_iou"] False
def test_fit_never_writes_the_registry(tmp_path): ...                   # registry hash unchanged after propose
def test_non_identifiable_keys_are_reported(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5:** run `identifiability` for every allow-listed key on every character; remove keys that fail from
  `fit_keys.json` and list them in the commit message as not fittable.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 17: M10 reports

**Files:**
- Create: `pipeline/qa/measure/report.py`, `scripts/measure_report.py`, `tests/test_measure_report.py`

**Interfaces:**
- Consumes: `measure` result, `sensitivity` result (`keys_moving`), alignment and reconstruction, `rasterise`, the
  turnaround renders when present (else the raster).
- Produces: `write_report(name, ...) -> tuple[str, str]` → `renders/measure/<name>/report.png` and `report.json`.
  The PNG: per unit, reference | render | difference (reference-only region pixels in one colour, render-only in
  another, landmark error arrows from render to reference), then a table of the 15 largest errors with the top
  three keys each, then alignment residuals and per-landmark consistency. Metrics not yet gate-eligible (M11) are
  labelled "unvalidated". The JSON carries the same rows plus the result header.

- [ ] **Step 1: Write the failing tests**

```python
def test_report_lists_the_largest_errors_with_their_keys(): ...
def test_report_marks_unvalidated_metrics(): ...
def test_report_png_has_one_row_per_unit(): ...
def test_report_json_validates_against_its_schema(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5:** generate sasha's report and view it next to the turnarounds; check the top arrows point at errors
  visible by eye, and say in the commit where the numbers and the eye disagree.
- [ ] **Step 6: Commit**; CHANGELOG.

---

### Task 18: M11 metric validation

**Files:**
- Create: `pipeline/qa/measure/validation.py`, `scripts/measure_pairs.py`, `scripts/measure_validate.py`,
  `registry/measurement/metric_validation.json`, `tests/test_measure_validation.py`

**Interfaces:**
- Produces:
  - `repeatability(ann_a, ann_b, vocab) -> dict` — median landmark distance in head heights, and per-metric value
    spread between the two passes.
  - `make_pairs(n: int, seed: int, out_dir) -> list[dict]` — ≥ 30 pairs mixing synthetic perturbations (keys from
    `fit_keys.json`, ±10–30%, rasterised and coloured with the palette) and historical renders
    (`renders/_phase6_baseline/` vs current); each pair stored as A/B images with a hidden key file; side order
    randomised with the seed.
  - `agreement(votes: dict[pair_id, list["A"|"B"|"tie"]], metric_prefs: dict) -> dict[metric, float]` over pairs
    whose majority is not tied.
  - `metric_validation.json`: per metric `{"version", "tolerance", "repeatable": bool, "agreement": float,
    "pairs": int, "gate_eligible": bool}`; `gate_eligible = repeatable and agreement >= 0.80 and pairs >= 30`.

- [ ] **Step 1: Write the failing tests**

```python
def test_identical_passes_have_zero_spread(): ...
def test_a_metric_noisier_than_its_tolerance_is_not_repeatable(): ...
def test_agreement_ignores_tied_votes(): ...
def test_pairs_are_blind(): ...                           # pair files carry no metric values or labels
def test_eligibility_needs_thirty_pairs_and_eighty_percent(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS.
- [ ] **Step 5: Repeatability data.** A fresh subagent (no access to the first annotations) annotates the
  user-reviewed subset from Task 11 into a separate folder `renders/measure/_second_pass/`; compute repeatability
  against the user-reviewed annotations. Expected: median ≤ 0.01 head heights; if not, report which landmarks
  disagree.
- [ ] **Step 6: Agreement data.** Generate ≥ 30 pairs; collect blind votes from at least three scorers: the user
  plus fresh subagents shown only the reference image and the two candidates. Run `measure_validate.py` and write
  `metric_validation.json`.
- [ ] **Step 7: Commit** the validation file and code; CHANGELOG with which metrics became gate-eligible.
- [ ] **Step 8: Re-run identifiability.** Task 16's allow-list holds only for the objective it was proven on. Once
  this task settles which metrics stay in the objective (and their weights), re-run
  `scripts/measure_fit.py --identifiability --entries renders/measure/fit_candidates.json --workers 3` and prune
  `fit_keys.json` again before any Tier C tuning uses the fitter. Repeat whenever the objective changes.

---

### Task 19: M13 ratchet and documentation

**Files:**
- Create: `pipeline/qa/measure/ratchet.py`, `scripts/measure_ratchet.py`, `registry/measurement/ratchet.json`,
  `tests/test_measure_ratchet.py`
- Modify: `CLAUDE.md` (Key files, a "Measurement" section with the CLIs, Phase Status line), `CHANGELOG.md`

**Interfaces:**
- Produces:
  - `ratchet.json`: `{"version": 1, "entries": [{"character", "unit", "metric", "key", "value", "tolerance",
    "recorded_in": <commit>, "reason": str|null}]}`; only gate-eligible metrics may appear.
  - `check(results: dict, ratchet: dict) -> list[str]` — violations where the metric is worse than `value` by more
    than `tolerance`.
  - `scripts/measure_ratchet.py record <name> --reason TEXT` — updates entries from the current result; refuses
    without `renders/measure/<name>/report.png` newer than the result, and prints the files the commit must
    include.
  - Targets from M11 are shown in reports, never in `check`.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_worse_value_beyond_tolerance_fails(): ...
def test_a_worse_value_within_tolerance_passes(): ...
def test_an_ineligible_metric_cannot_be_recorded(): ...
def test_recording_requires_a_reason_for_a_worsening(): ...
def test_committed_ratchet_holds(): ...                   # runs measure.run per entry character
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Record** the current values for every eligible
  metric (reason "initial record"). **Step 5: Run** the full suite — PASS; renders still 0 differing pixels against
  `renders/_measure_baseline/`.
- [ ] **Step 6: Update `CLAUDE.md`** and **commit**; CHANGELOG.
