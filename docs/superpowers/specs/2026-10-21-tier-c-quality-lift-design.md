# Tier C Quality Lift — Design

Date: 2026-10-21
Branch: `tier-c-quality` (cut from `master` at `80d132b`)
Depends on: [2026-10-21-reference-measurement-design.md](2026-10-21-reference-measurement-design.md). Its reports,
metrics and fitter sit alongside the visual review for every change below: the eye judges quality, the
measurements ground it and show which registry keys to move.

## Intent

The primitive draw engine (Phases 0–6) made every character a composition of registry parts. It passes every
objective gate, but the characters still do not look like their reference images. The faces read as babies: round
balloon heads, two-dot noses, small features in a band across a big forehead. The reference faces are adult, with
jaws, chins, nose bridges and individual character.

This phase brings all nine characters to the Tier C bar **through** the engine, without eroding what Phases 0–6
built. The second deliverable matters as much as the first: a set of skills that make the safe way to tune a
character the easy way, so later quality work cannot quietly turn the engine back into per-character code.

## Target (the visual truth)

**Style (user decision, 2026-11-01):** clean 2D-show cartoon versions of the references: flat colour and outlines that
clearly read as each character. The painterly qualities of the reference art (soft skin shading, hair strands,
texture) are not a target. A change is judged on whether the character is recognisable from its reference, not on
whether it looks painted.

**Each character's own images in `characters/<name>/` are the target, and the only one.** That is `front`, `side` and
`back` (`.jpeg` or `.png`), plus `expressions.jpeg` where present (sasha). Face, hair, proportions, wardrobe, colour
and expression are all judged against them. `characters/poster.png` is not a target.

Available references: sasha, trevor, neil, lynx, steve have front/side/back; auditor, syndicate, enforcer,
cryptolocker have front only (side and quarter are judged for consistency with the front). `characters/hacker/` is
not a character and is ignored.

### What the reference faces show (read from the images, 2026-10-21)

Shared by every humanoid reference, and missing from every render:

- **Head taller than wide** (about 1.3–1.4 : 1 excluding hair), with **jaw corners and a visible chin**; the render
  heads are near-circular blobs.
- **Nose with a bridge and a shaded side plane**, tip and nostril wings drawn as one shape; the renders draw two
  dots and a short stroke.
- **Eyes with an upper lid line, a crease and a visible iris**, set at about mid-head; the renders' eyes are small
  and sit in a narrow band.
- **Lips with shape** (upper lip line, lower lip shading), not a single stroke.
- **A neck that narrows under the jaw** and disappears into the collar; the renders use a wide block.
- **Ears at the eye-to-nose band**, visible where the hair allows.

Per character:

| Character | Face in the reference |
|---|---|
| sasha | Narrow oval face, pointed chin; almond eyes with lashes; straight slim nose; full lips; blunt bob with a side-swept fringe. `expressions.jpeg` has nine expressions: the emotion target. |
| trevor | Long rugged face, square stubbled jaw, nasolabial lines; heavy low brows over hooded eyes; strong straight nose; one-sided smirk; shaggy hair covering the ears. |
| neil | Young oval face; thick square black-rimmed glasses; wide worried eyes with raised inner brows; small downturned mouth; ears out; messy hair. |
| lynx | Angular face, pointed chin; sharp almond eyes with heavy lids and level brows; slight closed smile; undercut with a long fringe swept over one eye; one ear showing. |
| auditor | Long narrow older face, receding hairline; thin wire glasses; tired eyes, nasolabial and forehead lines; thin flat mouth. |
| syndicate | Square jaw, high cheekbones, cleft chin; arched brows; smug one-sided smirk; swept pompadour; heavier ink than the crew. |
| enforcer | Full helmet, tall rounded crown, dark visor with red HUD lines, side ear guard with headset mic; no face. |
| cryptolocker | Hood up; white Guy Fawkes mask with moustache, pointed beard and cheek lines; no face. |
| steve | Beige CRT monitor head, cyan screen with pixel eyes and pink cheeks, two antennas, side vents. |

## Baseline (2026-10-21, single scorer, contact sheets)

| Character | Sil | Turn | Emo | Tech |
|---|---|---|---|---|
| syndicate | 5.5 | 5.0 | 5.0 | 6.0 |
| lynx | 5.5 | 5.0 | 5.5 | 6.5 |
| neil | 6.0 | 5.0 | 6.0 | 6.5 |
| enforcer | 6.0 | 5.0 | n/a | 6.5 |
| sasha | 6.0 | 5.5 | 6.0 | 6.5 |
| auditor | 6.5 | 6.0 | 6.0 | 6.5 |
| trevor | 6.5 | 6.0 | 6.0 | 6.5 |
| cryptolocker | 6.5 | 6.0 | n/a | 7.0 |
| steve | 7.0 | 6.5 | 1.0 | 7.0 |

Tier A/B: 94/94 pass. Build: 0 tracebacks, 114 renders.

## Goals

1. Every character meets the bar: silhouette, turnaround, emotion avg ≥ 7.0; technical avg ≥ 8.0, scored by the
   protocol below.
2. Faces match each character's reference images: head shape, jaw, eyes, nose, mouth and hair as tabled above.
3. Every registry parameter the schema accepts changes the drawing. No dead parameters.
4. Every character has six emotions that read distinctly, including the faceless ones and steve.
5. Skills that encode the engine's rules, so tuning work is registry-first and gate-checked by default.

## Non-goals

- Scene assembly, animation clips, camera rigs, Kitsu, video export.
- Cutout rigging (one GP layer per animatable part).
- New characters or looks.
- The Phase 6 carried-forward debt (colour validators, mesh-era operators, ratchet reachability), except where a skill
  rewrite must stop pointing at it.

## Anti-goals (failure even if scores pass)

- **Per-character Python.** Any `if name == "sasha"` or character-keyed constant in `pipeline/draw/`.
- **Drawing constants outside the registry.** A face proportion or shape hard-coded in Python.
- **Breaking the derived views.** Front IoU < 0.85 or side IoU < 0.84 for any character, or a quarter view that
  stops interpolating.
- **Blind golden regeneration.** Regenerating `tests/golden/draw/` to make a test pass without a render review of
  the changed character.
- **Shared-part edits that silently move other characters.** A change to `registry/bodyparts/`,
  `registry/features/` or `registry/anatomy/` that is judged on one character only.
- **Scores the author gave themselves.** A category is passed only by the independent scorer.

## Constraints

- Change ladder, cheapest first. Each rung requires the one above it to be shown insufficient:
  1. `registry/characters/<name>.json` values
  2. a new or edited part in `registry/features/`, `registry/bodyparts/` (including `head/`, `hair/`) or
     `registry/wardrobe/`, with every character using it re-rendered
  3. a schema field plus the engine code that reads it (generic, registry-driven, tested)
  4. a new shape primitive in `pipeline/draw/primitives/` (the only sanctioned Python growth)
- Every change ends with: the full test suite, Tier A/B, front/side IoU gates for all nine, and a rebuild plus
  render of every character the change touches (all nine for shared parts).
- Golden changes are committed together with the render review that justifies them, in the same commit.
- Only `adapter.py` touches bpy. `pipeline/draw/` stays pure Python.
- Branches, not worktrees. CHANGELOG entry per significant commit.

## Scoring protocol

- **Independent scorer:** a fresh subagent with no access to the commit history. It gets, per character, that
  character's reference images and the 12 renders, and scores against `gp-visual-score`.
- **Blind pairwise check** when a shared part changes: before/after shown unlabelled, and the scorer picks the one
  closer to the target. A change is kept only if it wins the majority across the affected characters.
- **Absolute bar:** the thresholds above, judged only by the independent scorer.
- Each workstream ends with a scored checkpoint recorded in `docs/qa/tier-c-lift-result.md`.

## Workstreams (in order)

### W0 — Skills first

Rewrite or retire the stale project skills before any tuning. Today `gp-character-build` calls deleted scripts
(`gen_humanoid_template.py`, `costume_pieces.py`), and `gp-visual-score` routes silhouette failures to
`head_count` and a `build` switch, and turnaround failures to an `accessories` array, none of which is how the
engine shapes a character now. The skills are used to judge the work, so they are fixed first.

- **New `draw-engine-guardrails`**: the change ladder, the anti-goals as a checklist, the gate commands, the golden
  regeneration rule, and how to find which characters use a shared part. Invoked by every other character skill
  before an edit.
- **New `face-construction`**: how faces are built from `registry/features/` and head styles, what each
  `face.*` parameter does, how to read a character's reference images for a face (head ratio, jaw, lids, nose
  bridge, lips, asymmetry), and the per-feature tuning order.
- **Rewrite `gp-character-build`** around the real commands (CLAUDE.md fast rebuild), the contact-sheet scoring
  step and the guardrails.
- **Rewrite `gp-visual-score`** with each character's own images as the only target, the independent-scorer and blind-pairwise rules,
  and corrected routing (no `head_count`, no `accessories`, no `costume_pieces`).
- **Update or retire** `gp-character-design`, `character-registry`, `gp-stroke-geometry`, `gp-line-quality` and
  `gp-material-setup` so none names a deleted file or a parameter that does nothing. The project copies under
  `.claude/skills/` are the source of truth; the user-level copies are synced from them.
- **Contact-sheet script** (`scripts/contact_sheet.py`): reference, turnaround, silhouette and emotion rows per
  character, so scoring is one image per character.

### W1 — Faces

The user's first priority. Shared across seven humanoids, so judged on all seven.

- **Wire or delete the dead face parameters.** `jaw_width`, `chin_width`, `cheekbone_width` and `forehead_width`
  must shape the skull outline (the head style supplies the base shape; the proportions deform it), or be removed
  from the schema and every character file. Wiring them is the expected outcome.
- **Adult head construction:** head taller than wide, chin and jaw corners, cheekbone plane, features spread over
  the face height rather than bunched in a band. Each character's head matches its row in the table above.
- **Features as the references draw them:** eyes with an upper lid line, crease and visible iris; a nose with a
  bridge, shaded side plane and one tip-and-wing shape (no two-dot nostrils, no stray stroke); lips with an upper
  line and lower shading, and support for one-sided corners (trevor, syndicate, lynx).
- **Face detail where the reference has it:** stubble (trevor), nasolabial and forehead lines (trevor, auditor),
  cleft chin (syndicate).
- **Neck:** a tapered neck that meets the jaw, replacing the wide block.
- **Emotion framing:** the close-up camera shows the whole head, hair included.

### W2 — Arms, hands and sleeves

- Full-length sleeves where the reference has them (lynx, neil hoodies), cuffs at the wrist.
- Forearms and hands at believable size; hands read as hands at turnaround scale.
- Elbow seam lines removed where the reference has none (auditor, syndicate).

### W3 — Per-character identity

In baseline order, worst first: syndicate (head and jaw, hair), lynx, neil, enforcer (helmet head ratio), sasha,
auditor, trevor, cryptolocker, steve. Registry-first per the ladder.

### W4 — Emotion range

- **Per-emotion pose** for humanoids (head tilt, shoulder drop or raise, arm position), as registry transform sets
  alongside the existing face transforms.
- **Faceless characters** (cryptolocker, enforcer): the six emotions are carried by pose alone, plus visor glow for
  enforcer.
- **steve:** the screen face changes per emotion (eyes and mouth glyphs on the screen), plus pose.

### W5 — Final checkpoint

All nine scored by the independent scorer; result written to `docs/qa/tier-c-lift-result.md`; CLAUDE.md phase status
and CHANGELOG updated; both `.blend` files opened in the Blender GUI.

## Decisions made by the spec author (check these)

- Characters with only a front reference (auditor, syndicate, enforcer, cryptolocker) are judged on side and
  quarter for consistency with the front, since there is nothing else to compare against.
- sasha's `expressions.jpeg` is the emotion target for her; for the others, emotions are judged for readability and
  for staying in character with their reference face.
- Skills come before tuning (W0), because the current skills route work to deleted files and to `head_count`.
- Dead face parameters are wired, not deleted.
- Faceless emotions are pose-driven, and steve's screen face changes per emotion. Today both are blank.
- The bar is scored on each character's primary look (sasha `office`, everyone else `default`). Secondary looks
  (sasha `field`) must not regress but are not tuned.
- Scores count only from an independent scorer, because a self-scored "pass" is how Tier C has drifted before.

## Left to the builder

- How proportions deform the head outline (control-point warp, blend between head styles, or a new primitive),
  subject to the change ladder.
- Exact feature shapes, provided they are registry data.
- Whether per-emotion pose reuses `pose.targets` or adds an emotion-keyed pose block in the schema.
- Task breakdown and ordering inside each workstream.
