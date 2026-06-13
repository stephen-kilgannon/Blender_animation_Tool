---
title: MCP-First Workflow Rethink
spec: 2026-05-24-mcp-first-workflow-rethink-design.md
date: 2026-05-24
status: in_progress
---

## Phase 0 — Infrastructure

- [x] Blender 5.1 installed at `C:\Program Files\Blender Foundation\Blender 5.1\`
- [x] Blender MCP extension installed in Blender 5.1
- [x] `uv` package manager installed
- [x] `blender-mcp` added to Claude Code project config
- [x] `CLAUDE.md` updated: Blender 5.0 → 5.1 paths, MCP workflow section added
- [ ] MCP server running in live Blender session (user starts manually per session)
- [ ] Test suite verified against Blender 5.1 Python environment

## Phase 1 — Sasha Diagnosis (first MCP exercise)

Open `characters/sasha/sasha.blend` in Blender 5.1, then via MCP:

- [ ] Print full GP layer stack — identify where face layers sit relative to costume layers
- [ ] Scrub to emotion frames (frame 1 = neutral, frame 10 = angry, etc.) — confirm distinct layer visibility
- [ ] Check material slot fill colors — are they registry values or defaults?

**Decision gate:** layer ordering + material assignment fixable → Phase 2A. Wrong geometry → Phase 2B.

## Phase 2A — MCP-Accelerated Bug Fix (if applicable)

- [ ] Fix costume layer draw order (costume below `face.base` in GP stack)
- [ ] Fix color override chain (registry hex → GP material `fill_color`)
- [ ] Fix emotion frame selection (frame numbers → correct emotion layers)
- [ ] Acceptance: face visible, 6 distinct emotions at 512px, fill colors match registry

## Phase 2B — GP Drawing Redesign (if Phase 2A insufficient)

- [ ] Rewrite character drawing functions with live MCP feedback
- [ ] Load reference images as GP backgrounds in Blender, rebuild geometry interactively
- [ ] Target style: Rick and Morty — spline curves, expressive line weight, readable at 512px

## Phase 3 — Quality Gate

- [ ] Full rebuild render for all turnaround/silhouette/emotion views
- [ ] Score all renders: silhouettes ≥7.0, turnarounds ≥7.0, emotions ≥7.0, technical ≥8.0
- [ ] Registry-only iteration for proportion/color issues
- [ ] Only proceed to other characters once Sasha passes all thresholds
