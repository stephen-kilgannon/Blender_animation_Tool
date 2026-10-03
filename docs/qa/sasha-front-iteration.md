# Sasha Front View — Phase 2 Iteration Log

Measured against `characters/sasha/front.jpeg` with `pipeline/qa/reference_metrics.py`
(IoU on `turnaround_office_front.png`; thresholds in `docs/qa/tier-b-baseline.md`). Tier C
scores are 0–10 per the CLAUDE.md checklist, front view only (side and quarter are Phase 3,
emotions Phase 4). A dash means that iteration was judged on Tier B alone.

## Pipeline fixes found by the first renders

These were Python defects, not registry values, and each went in its own tested commit
before tuning started:

| Defect | Symptom | Fix |
|---|---|---|
| World background ignored | Every render on Blender's default `#3F3F3F`; the navy suit keyed out | `set_flat_background` paints the world's Background node |
| No outlines | Every path is a fill role with `show_stroke=False`, so no line or weight class rendered | Base fills outline themselves in `line` / `line.warm` |
| Stale camera bounds | Figure clipped at head and feet (ortho 5.27 for a 6.03 figure) | Depsgraph refresh before reading `bound_box` |
| Shared `fill_id` | Overlapping fills cancelled: blazer, shirt, one thigh, one shin bare | Each stroke gets its own `fill_id` (diagnosed live via MCP) |
| Sleeve sizing | Sleeve took the torso's shoulder half-width: 1.33-wide triangles | `sleeve` gains `girth_a` |
| Reference watermark | Detached corner mark widened the reference mask and shifted every comparison | Tier B masks drop components under 1% of the figure |

## Iterations

| # | Change | IoU | Silhouette | Turnaround | Technical | Note |
|---|---|---|---|---|---|---|
| 0 | baseline, draw engine as built (d91d81e) | 0.383 | 2 | 2 | 2 | clipped, no lines, fills missing |
| 1 | pipeline fixes; shirt/trousers drawn before blazer; leg girth 1.35→1.0; trouser seat panel; blazer `open_front` 0.34→0.14; sleeve `girth_a` 0.36 | 0.685 | — | — | — | first complete figure |
| 2 | shirt `open_front` 0; sleeve and upper-arm `girth_a` 0.22 | 0.703 (0.740 after the watermark fix) | — | — | — | shirt V reads |
| 3 | trouser legs widened to the reference; blazer `hem_flare` 0.15, `shoulder_slope` 0.15 | 0.763 | — | — | — | |
| 4 | hands anchored at the wrist ×1.5; sasha elbow/wrist girths; `arm_w` 0.46 | 0.784 | — | — | — | hands attach |
| 5 | blazer `hem_flare` 0.25, waist 1.05; sleeve `girth_a` 0.18; trouser thigh 0.95; shoe girth | 0.806 | — | — | — | |
| 6 | blazer `hem_flare` 1.0 (hem reaches hip width); sasha `torso_hw_s` 0.58 | 0.859 | 5 | 5 | 6.5 | IoU clears 0.85 |
| 7 | trousers one tube hip→ankle (no knee line); `shoulder_slope` 0.30 | 0.855 | 5 | 5 | 6.5 | final |

Final Tier B: IoU **0.855** (≥ 0.85, passes); palette distance **87.6** (≤ 54.21, fails);
proportions — height/width 3.8% and waist/shoulder 10.6% off (pass), shoulder/head 15% off
(fails).

## Where the bar is not met, and why

- **Palette distance and shoulder/head** both trace to the missing bob. The reference's
  second-largest colour cluster (19%) is the dark hair; with no hair the render's second
  cluster is skin, and the rank-paired distance for that pair alone is about 197. The bob
  also widens the reference head, which drives shoulder/head. Hair reaches the draw engine
  in Phase 4 Task 10; until then both tests stay as strict xfails naming that reason.
- **Tier C (5 / 5 / 6.5 against 7 / 7 / 8).** The figure has no face and no hair (Phase 4),
  the shoulders are flat-capped tubes at neck height (a primitive shape limit, not a
  registry value), lapels read as a single shape, and buttons and pocket flaps are too small
  to read. Silhouette and turnaround cannot honestly reach 7 on a faceless, hairless figure.

The field look has no reference art and is not scored; its pieces were brought to parity
with office (draw order, sleeve `girth_a`, single-tube legs) so it renders coherently.
