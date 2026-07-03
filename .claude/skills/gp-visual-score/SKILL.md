---
name: gp-visual-score
description: Use when scoring Grease Pencil character renders after a render_batch.py run — apply the 0-10 checklist per category, check pass thresholds, and route failures to the correct fix skill. Invoke after every render iteration.
---

# GP Visual Score

## Overview

Structured scoring protocol for the 12-image evidence set in `renders/<name>/`. Every render iteration ends here before deciding whether to loop or commit.

## Scoring Protocol

View all 12 images: 3 silhouettes (front/side/quarter), 3 turnarounds (front/side/quarter), 6 emotions (neutral/angry/stressed/happy/focused/defeated).

Score each 0–10. Compare against `characters/<name>/*.jpeg` at every pass.

**Pass thresholds:**
- Silhouette avg ≥ 7.0
- Turnaround avg ≥ 7.0
- Emotion avg ≥ 7.0
- Technical avg ≥ 8.0

## Criteria

**Silhouettes** — score readability, shape language, distinctiveness:
- Readable at thumbnail size?
- Instantly distinguishable from other crew members?
- Matches reference JPEG distinctive shape?

**Turnarounds** — score proportions, line weight, color blocking, composition:
- Proportions match reference head count?
- Equipment and wardrobe present and correctly placed?
- Color blocking correct (right palette family)?

**Emotions** — score expression clarity, pose support, emotional range:
- Each emotion reads clearly without ambiguity?
- Personality matches character spec description?
- Posture supports facial expression?

**Technical** — score stroke quality, artifacts, intersections, material behavior:
- Fills rendering (not black/grey/missing)?
- Outlines tapered at tips (not uniform thickness)?
- No visible polygon edges on curved shapes?
- Colors correct?

## Fail → Fix Routing

| Category | Symptom | Route to |
|---|---|---|
| Technical < 8 | Fills black or missing | `gp-material-setup` — show_fill flag |
| Technical < 8 | Polygon edges on curves | `gp-stroke-geometry` — point count too low |
| Technical < 8 | Outlines uniform thickness | `gp-line-quality` — taper=0 on line layer |
| Technical < 8 | Wrong colors | `gp-material-setup` — check use_nodes |
| Silhouette < 7 | Boxy, unreadable at thumbnail | Increase `head_count` +0.25–0.5 in registry |
| Silhouette < 7 | Generic, not distinctive | Switch `build` in registry |
| Turnaround < 7 | Wrong proportions | Adjust `head_count` ±0.25 in registry |
| Turnaround < 7 | Equipment missing | Check `accessories` array in registry |
| Emotion < 7 | Expressions unclear | Remove face-covering accessories |
| Any < threshold | Need live inspection | `blender-mcp-iteration` |

## Reference Comparison Checklist

At every pass explicitly ask:
1. Does silhouette match reference JPEG distinctive shape?
2. Do proportions match target head count from `character_spec.md`?
3. Is color palette correct (crew cyan vs corp magenta family)?
4. Are signature equipment/wardrobe elements present?
5. Does personality come through (confident/nervous/cool/mechanical)?
