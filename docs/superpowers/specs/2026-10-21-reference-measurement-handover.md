# Handover — Reference Measurement System

Date: 2026-10-21
Branch: `tier-c-quality` (cut from `master` at `80d132b`)

## Where we are

The primitive draw engine (Phases 0–6) is finished: all nine characters are compositions of registry parts. The next
stage is **look and feel**: making each character match its own reference images. Before tuning anything, we are
building a measurement system so that visual judgement is grounded in exact numbers that map onto registry keys.

Two specs, approved by the user on 2026-10-21:

1. [2026-10-21-reference-measurement-design.md](2026-10-21-reference-measurement-design.md): **goes first.**
2. [2026-10-21-tier-c-quality-lift-design.md](2026-10-21-tier-c-quality-lift-design.md): runs on top of (1).

## Next step

Invoke `superpowers:writing-plans` on the measurement spec. Order inside the plan: each component's acceptance test
lands before the next component uses it (M1 vocabulary → M3 engine provenance → M4 rasteriser, proven against
Blender at IoU ≥ 0.99 → M2 annotation tool → M5/M6 alignment and reconstruction → M7 metrics → M8 sensitivity map →
M9 fitter → M10 reports → M11 validation → M13 ratchet). M12 (pluggable, versioned, no character names in code)
applies throughout.

## What the user has made clear (follow these)

- **The target is each character's own images in `characters/<name>/`.** Look at them; don't ask the user to
  describe what the references already show. `characters/poster.png` and `characters/hacker/` are not targets.
- **Nothing guessed.** No inferred views, no detector output stored as data, no confidence-weighted points.
  Manifests are declared; landmarks are placed deliberately and checked with an overlay. Tools may only aid placement.
- **Measurement is a grounding tool alongside visual review**, used by the user and Claude while developing. It does
  not replace the eye and does not judge quality; it enforces only a regression ratchet.
- **General and evolving:** any character, any JPEG or PNG, any size; no character names, file names or image sizes
  in the measurement code; versioned vocabulary and pluggable metrics.
- **True and correct over cheap.** Effort now is meant to save long battles later.

## Facts established this session

- **Build and render are clean** on the branch: all nine assembled, 114 renders, 0 tracebacks; Tier A/B 94/94 pass.
- **Baseline Tier C** (one scorer, contact sheets): every character below the bar, roughly 5–6.5 per category; steve's
  six emotion frames are identical; cryptolocker and enforcer emotion frames are blank by design (faceless). Table in
  the quality-lift spec.
- **Dead registry parameters:** `face.proportions.jaw_width`, `chin_width`, `cheekbone_width` and `forehead_width`
  are set in every character file and read by no code (`pipeline/draw/face.py` lists them only in its key list). The
  skull outline comes from `registry/bodyparts/head.json` or `head/<style>.json`. M8's dead-parameter test should
  catch this and anything like it.
- **Faces are the main gap:** round heads, a nose drawn as two dots plus a stroke (`registry/features/nose.json`),
  block necks, features bunched in a band. Per-character face notes are in the quality-lift spec's table.
- **Stale project skills:** `.claude/skills/gp-character-build` calls deleted scripts (`gen_humanoid_template.py`,
  `costume_pieces.py`); `gp-visual-score` routes failures to `head_count`, `build` and `accessories`. Use the
  CLAUDE.md build commands, not the skill's. Rewriting them is W0 of the quality lift.
- **Engine facts the measurement work relies on:** `build_paths(cfg, look, view)` in `pipeline/draw/engine.py` is
  pure Python; `Path` (`pipeline/draw/types.py`) has no provenance field yet; the sprite and emotion cameras are
  orthographic (`compute_ortho_scale` and `_add_sprite_cameras` in
  `pipeline/character/infrastructure/assemble_characters.py`); renders are 1024×1024 (`render_batch.py`).
- **Reference inventory:** sasha, trevor, neil, lynx, steve have front/side/back JPEGs; sasha also has
  `expressions.jpeg` (3×3 grid); auditor has `front.jpeg`; syndicate, enforcer and cryptolocker have `front.png`
  (white background). `neil/side.jpg` duplicates `neil/side.jpeg`.
- The contact-sheet script used for the baseline was a throwaway in the session scratchpad and is not in the repo;
  the quality-lift spec's W0 includes a proper `scripts/contact_sheet.py`.
