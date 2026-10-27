# Annotator guide (Task 11)

You annotate reference images for the measurement system. Every point is a fact about the image, placed on purpose
and checked by looking. Nothing is guessed.

## Tools
- Server: `.venv\Scripts\python.exe scripts/measure_annotate.py <name> --who claude` (run in the background; it prints
  its port). Use its HTTP API (`GET /api/units`, `/api/vocabulary`, `/api/annotation/<unit>`, `POST
  /api/annotation/<unit>` with `Content-Type: application/json` and `Host: 127.0.0.1:<port>`, `POST /api/aid/<name>`,
  `POST /api/regions/<unit>` as `image/png`). Read scripts/measure_annotate.py for the exact JSON shapes.
  Writing the annotation JSON directly with pipeline/qa/measure/annotation.py `save_annotation` is also allowed, as
  long as placed_by/checked_by/timestamps are set exactly as the server would.
- Overlay: `.venv\Scripts\python.exe scripts/measure_overlay.py <name> <annotation-stem> --out <scratchpad path>`.
  Never write overlays or crops into the repo.
- Aids (`edge_snap`, `region_fill`, `mirror`) only suggest. You decide every point.

## Conventions
- Pixel coordinates are in the full image (panels too), x right, y down.
- **L/R is the engine's convention: `.R` is screen-right in a front image** (whatever the anatomy). In a side image,
  use the landmark's own definition in the vocabulary and the declared `facing`.
- Landmark meanings: registry/measurement/vocabulary/*.json (`group`, `views`, `derive`). Place each landmark at the
  feature its name and derivation describe, as seen in the image (e.g. `ground` = lowest point of the soles; `chin` =
  menton).
- `head.top` is always placed: the outer ink of the topmost point of the head's silhouette, hair and headwear
  included (in a silhouette image, the top of the solid shape). Where several pixels tie at the top, use the middle of
  the topmost ink run.
- `crown` is the top of the skull and is placed **only where the skull top's own outline is visible**. Where hair, a
  hood, a helmet or a mask hides it, list `crown` in `not_visible`; never place it by a proportion rule or an offset
  from `head.top` — that is a guess.
- **Joint centres** (`shoulder`, `elbow`, `wrist`, `hip`, `knee`, `ankle`, L/R) are placed only from a cue visible in
  this image: a crease, a bend, a seam, a cuff narrowing or a bony outline. Place each at the limb's mid-width at
  that cue. Never place one by a fixed offset ("20 px above the crotch", "10–15 px inside the shoulder silhouette")
  and never copy it from its twin by symmetry; measure each side on its own. No cue → `not_visible`. The cues used
  so far:
  - shoulder: where the armhole (sleeve-head) seam leaves the shoulder line (front/back), or the apex of the
    sleeve-head seam arc (side), at the arm's mid-width there. No drawn seam (silhouettes, textured leather) →
    not_visible.
  - elbow: the centre of a compact crease group converging on the elbow, or a clear outline bend (for a bent arm,
    midway between the outer apex and the inner crease vertex). Folds of a pushed-up, bunched sleeve are not an
    elbow cue.
  - wrist: the cuff edge where the hand emerges, at the middle of the cuff line across the limb (on the line, not
    inside the hand); on a bare arm, the outline bend or crease between forearm and hand.
  - hip: a single crease spanning the leg, such as the gluteal fold under the seat in a back view. Crotch whiskers
    that converge on the crotch mark the crotch, not the hip; a hand or bag over the hip hides it.
  - knee: a clear outline notch on the leg, or the centre of the crease group at the knee (front folds or the
    back-of-knee fold). A rip in the fabric is costume, not a cue.
  - ankle: a drawn ankle bone (malleolus) or a narrowing with a real minimum. Inside boots or shoes, or under a
    trouser hem, it is not_visible.
  Joints are not in any alignment set: the figure set is `head.top`, `chin`, `ground`, `neck.collar.L/R`.
- A unit with `align: "head"` needs only face/head-group landmarks. Otherwise every landmark visible in the view
  must be placed, or listed in `not_visible` **only if actually hidden in this image** (behind an arm, under hair,
  under a mask). Out of frame for a head panel is not "hidden".
- Regions: paint every region the vocabulary defines that appears in the image (skin, hair, jacket, shirt,
  trousers, shoe, glasses, mask, visor, screen, …), up to the ink line. Use `region_fill` seeded inside each area,
  then fix leaks by hand. Background stays 0.

## Lessons from sasha's review (avoid these)
- Edge landmarks go **on the outer ink line**, not inside the fill: `ground` = lowest row of the sole outline ink;
  `hem.*`, `cuff.*` = the hem/sleeve-end ink line, at its lowest point when the derivation is `min_v`.
- `hairline` = per its derivation (`min_v` across the middle band): the lowest fringe tip there, not a highlight
  strand.
- Mouth corners at the lip tip where the outlines converge; ears span the full visible ear shape.
- Regions: background gaps (between arm and torso, between legs) stay 0; shirt collar undersides are shirt; eye
  socket shading is skin; ear slivers are skin; no straight polygon-cut edges — follow ink lines.
- A body-extreme landmark cut off by the frame edge is `not_visible`.
- L/R names are semantic: in side or angled units `.R` is the near side (as in the engine's side render); never
  rename L/R because an image faces the other way.

## Placement and check loop (per unit)
1. View the image (Read) at full size, then crops of the face and of each limb end at 2–4×.
2. Place every required landmark (`placed_by: "claude"`, unchecked).
3. Write the overlay, view it at full size and the same crops. Move any point that is not on its feature.
4. Only when every point sits on its feature in the overlay: set `checked_by: "claude"` with a timestamp.
5. Run `.venv\Scripts\python.exe -m pytest tests/test_measure_annotation.py -q` — the committed-annotation tests must
   pass for your files (not stale, `missing_landmarks == []`).

## Commit
After each character: commit its `characters/<name>/annotations/` files with a CHANGELOG line under
`## 2026-10-22 (reference measurement)` (new dated header if the day changed). Message lists the units and any
landmark you declared not_visible, with why.
- An unlabelled ink or highlight hole fully enclosed by one region takes that region; background seen through an opening (spoke windows, finger gaps) stays 0.
