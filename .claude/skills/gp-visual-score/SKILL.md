---
name: gp-visual-score
description: Use when scoring Grease Pencil character renders after a render_batch.py run — the 0-10 checklist per category against the character's own reference images, the independent-scorer and blind-pairwise rules, pass thresholds, and routing failures to the right skill.
---

# GP Visual Score

## The target

Each character's own images in `characters/<name>/` are the target and the **only** one:
`front`, `side`, `back`, plus `expressions.jpeg` (sasha). Not `characters/poster.png`, not
`characters/hacker/`. Characters with a front only (auditor, syndicate, enforcer,
cryptolocker) are judged on side and quarter for consistency with the front.

Style: a clean 2D-show cartoon that **clearly reads as the character** — flat colour,
outlines, adult head, right features and hair. Ask "would someone recognise this character
from the reference?", not "does it look painted?"

## Who may score

- **Independent scorer** — a fresh subagent with no commit history or author notes. Give it,
  per character, the reference images and the contact sheet
  (`scripts/contact_sheet.py <name>` → `renders/contact/<name>.png`), or the 12 renders, plus
  this skill. Only its scores count toward the bar.
- **Author's own read** — allowed for steering an iteration, never recorded as a pass.

## Blind pair (required for a shared-part change)

For each affected character: render before and after, place them side by side in a random
order labelled `A` / `B`, give the scorer the reference too, and ask which is closer to the
reference and why. Keep the change only if it wins the majority across the affected
characters. Record the votes (they are M11 vote data) with the checkpoint.

## Evidence set (primary look: sasha `office`, others `default`)

3 silhouettes + 3 turnarounds (front / side / quarter) and 6 emotions (Neutral, Angry,
Stressed, Happy, Focused, Defeated). Faceless characters and steve render emotion frames
too; until W4 all six show the same unchanged figure (score them, do not skip them).

## Criteria (score each 0–10)

**Silhouette** — readable at thumbnail size; distinct from the other eight; matches the
reference's outer shape (head/hair mass, shoulders, garment hem, stance).

**Turnaround** — proportions against the reference (head ratio, head-to-body, shoulder and
hip widths); wardrobe and equipment present and placed; colour blocking matches; side and
quarter agree with the front.

**Emotion** — each of the six reads without a caption; the six are distinct; the face stays
the character's (sasha: against `expressions.jpeg`); framing shows the whole head.

**Face** (fold into turnaround and emotion) — adult head taller than wide with jaw and chin;
eyes with lid line and iris; nose with bridge, not dots; lips with shape; tapered neck; the
character's row of the spec's face table.

**Technical** — no black or missing fills; tapered open lines, untapered closed ones; no
polygon edges; no stray strokes, gaps, or parts poking through others; correct colours.

**Bar:** silhouette, turnaround, emotion avg ≥ 7.0; technical avg ≥ 8.0.

## Routing

Every fix below is an edit: invoke `draw-engine-guardrails` before making it.

| Category | Symptom | Route to |
|---|---|---|
| Technical | fills black / missing, wrong colour | `gp-material-setup` |
| Technical | polygon edges, coarse curves | `gp-stroke-geometry` (subdivisions, `anatomy.primitive_defaults`) |
| Technical | line weight or taper wrong | `gp-line-quality` (`style.weights`, `base_radius_frac`) |
| Technical | genuine engine bug | a failing test in `tests/test_draw_invariants.py` first |
| Silhouette / turnaround | head or face shape | `face-construction` |
| Silhouette / turnaround | body widths, height, posture | `gp-character-design` → `anatomy.girths`, `anatomy.widths` (live keys only), `anatomy.head_count`, `anatomy.segments`, `anatomy.offsets`, `pose.targets` |
| Silhouette / turnaround | garment shape, hem, equipment | the look's `registry/wardrobe/<piece>.json` or its `params` |
| Silhouette / turnaround | hair mass | `hair.parts` values, or `registry/bodyparts/hair/<style>.json` |
| Emotion | unclear or alike | `gp-character-design` emotions → `emotions.<Name>` transforms |
| Emotion | resting face wrong | `face-construction` |

Dead keys do nothing (`registry/measurement/dead_keys.json`): `anatomy.build`, `accessories`,
`fx`, the legacy `pose` scalars, `pose.targets.hand.*`, `skin.*`, and most `face.*` sizes beyond those listed in
`face-construction`. Never route a failure to one of them.

## Recording

Each workstream ends with a scored checkpoint in `docs/qa/tier-c-lift-result.md`: per
character the four category averages, the scorer, the date, the commit, and any blind-pair
votes.
