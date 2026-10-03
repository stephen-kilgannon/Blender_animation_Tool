# Next Session: Primitive Draw Engine — Phase 4

**Written 2026-10-03, at the close of Phase 3.** Supersedes the Phase 3 handoff.

## Where things stand

Phase 3 is complete on branch `phase-3-side-quarter`. The suite is **1315 passing, 6 skipped
(Phase 4 emotions), 2 xfailed** (the front's hair-dependent palette and shoulder/head
gates). Sasha's side view scores IoU **0.847** against `side.jpeg` (gate 0.84), her quarter
view passes its interpolation checks (there is no quarter reference), and the front holds at
**0.8555**. Derived views were decided **GO**: 5 of 57 parts (8.8%) carry a per-view
override. The 25 legacy per-view functions are deleted, so the eight legacy characters' side
and quarter frames are empty until Phase 5.

Records: the iteration log is `docs/qa/sasha-side-quarter-iteration.md`, the decision is
`docs/qa/derived-views-decision.md`, depth measurement is `docs/qa/depth-calibration.md`,
and the revised thresholds are in `docs/qa/tier-b-baseline.md`.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first, especially **"Phase 3 findings carried forward"** (eight items), then the Phase 4
plan. Where a plan and the spec disagree, the spec wins.

## Owed to Phase 4

- **Re-score Tier C for side and quarter** once hair and face land. The GO decision is
  conditional on it: if side or quarter stay below 7 / 7 / 8 while the front clears it,
  reopen `docs/qa/derived-views-decision.md`.
- **Lift the front's two hair xfails** and add side palette and side proportion gates; all
  four miss only because of the bob.
- **The near hand is hidden in profile** (body layer under garment layers). Hands are a
  Phase 4 subject; decide there how exposed limbs cross the layer boundary in side view.

## The engine changed under the Phase 4 plan

Check each task against the code:

- **Each view is drawn in the plane its sprite camera faces.** A `StrokeSpec` point is
  `(u·right.x, u·right.y, v)`, so screen-u is `p · screen_right(view)`, not `p[0]`, except
  in front.
- **Posture is `anatomy.offsets`** (joint → [dx, dy, dz], keyed like girths). A y offset
  moves only depth in front view. Panels carry their joints' y.
- **Z-order is `(layer, −(depth − order · LAYER_GAP))`.** `Path.order` is the piece's
  position in the look (bodyparts 0), and `LAYER_GAP` is 0.05 head units, one fabric
  thickness. Occlusion uses the same key.
- **A patch's `du` is a body-space offset** on its anchor's cross-section; patches
  foreshorten and drop when edge-on or facing away.
- **Panels in profile are one full-depth outline**, and every panel takes the mean depth of
  its points.
- **Hair and face are `never hidden`** by occlusion (`_NEVER_HIDDEN`), so Phase 4's paths
  survive the side pass.

## Things that will still bite you

The Phase 3 handoff's eight traps all still apply: exit code 0 lies, venv path from a
worktree, stale `renders/` for Tier B, the shared-`fill_id` and world-background Blender
traps, stale `bound_box`, PowerShell output buffering, the two BOM test files, and the fast
MCP loop. Two more:

- **A fresh worktree has no `library/`.** A single-character legacy build fails in
  `attach_hair` for want of the hair library; run `pipeline/build_all.py` once first.
- **Front IoU has 0.0055 of headroom** over its gate, less than its stroke-weight noise
  floor (0.0092). Line-weight changes can move it.

## Still waiting for a human call

- Phase 3's findings 2 (hand layer), 3 (blazer length / Phase 2 segment fractions) and 4
  (front hand is drawn open, should be edge-on).
- Carried from Phase 2: `characters/characters_registry.json`, per-look colour, accessories
  and FX ownership, and the Phase 0 items.
