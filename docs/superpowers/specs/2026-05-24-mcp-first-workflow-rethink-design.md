# MCP-First Workflow Rethink — Design Spec

**Date:** 2026-05-24
**Scope:** Replace the headless-Blender iteration loop with a Blender MCP-first development workflow across all pipeline stages. Diagnose and fix the current character quality failures (no face, broken emotions) as the first exercise of the new loop.

---

## Problem

The current pipeline development loop is:

```
write code → run headless Blender (30–90s) → check PNG → guess root cause → repeat
```

This loop is too slow and too opaque for visual work. Bugs compound faster than they can be diagnosed. The result is visible in the current Sasha renders: no face (blazer collar has consumed the head geometry), all 6 emotion renders are pixel-identical, and colors do not match the registry. Multiple fix cycles have not resolved these issues because each cycle is blind — there is no visibility into the live scene state.

Additionally, the project is migrating from Blender 5.0 to Blender 5.1, which is already installed.

---

## Solution

Replace headless Blender as the primary development interface with the **Blender MCP server** — a live TCP bridge between Claude Code and a running Blender 5.1 session. MCP becomes the primary tool for all Blender-touching work. Full headless builds are reserved for final output only.

**New inner loop:**
```
adjust code or params → execute in running Blender via MCP → see result in viewport immediately → iterate
```

---

## Infrastructure (Phase 0)

**Already complete:**
- Blender 5.1 installed at `C:\Program Files\Blender Foundation\Blender 5.1\`
- Official Blender Lab MCP extension installed in Blender 5.1 from `lab.blender.org`
- `uv` package manager installed at `C:\Users\Stephen\.local\bin\`
- `blender-mcp` bridge added to Claude Code project config via `claude mcp add blender cmd -- /c uvx blender-mcp`

**User step (manual, one-time):**
In Blender 5.1: 3D viewport → press N → MCP panel → **Start MCP Server**. Server listens on `localhost:9876`. Verify with `claude mcp list` — blender entry should show Connected.

**Project migration:**
- Update all `CLAUDE.md` build commands from Blender 5.0 path to 5.1
- Verify extension import namespace still resolves (`bl_ext.user_default.scifi_pipeline.*`)
- Run full test suite against 5.1 Python environment

---

## MCP Integration Map

MCP replaces the headless loop at every stage where it currently requires a full rebuild to get visual feedback:

### Character template & assembly
- Run `gen_humanoid_template.py` and `assemble_characters.py` scripts through the live Blender session via MCP `execute_python` tool
- Inspect GP layer stack, material slot assignments, and object structure directly — no PNG needed
- Apply targeted fixes to the running scene and see the result in the viewport before committing to code

### Layer & frame debugging
- Print the full GP layer stack order via MCP to find misorderings (the root cause of face being covered by costume)
- Scrub to any emotion frame via MCP to see what's actually rendering at each frame number
- Verify emotion layer switching is working without a full render

### Material & color tuning
- Load updated `humanoid_materials.json` or registry color changes into the running Blender session via MCP
- See fill color updates live without re-assembling the character
- Eliminates the full template → assemble → render cycle for color iteration

### Registry parameter iteration
- Adjust `head_count`, `build`, proportions, or any registry parameter
- Apply to the live scene via MCP to preview the change in viewport
- Commit a full rebuild only when the viewport result looks correct

### Viewport render preview
- Use MCP to trigger a viewport render or inspect the live 3D view for fast visual assessment during iteration
- Reserve full EEVEE PNG render for final quality scoring only (silhouette/turnaround/emotion ≥7.0, technical ≥8.0)

### Scene assembly
- Build and inspect scene `.blend` files in a live Blender session
- Place characters in layout slots, check camera framing, adjust positions interactively via MCP
- No scene rebuild needed to verify slot placement

### Animation preview
- Play animation clips in the running Blender session to verify timing and motion
- Check NLA strip assignments and channel data via MCP before rendering frame sequences

---

## Character Quality Fix (Phase 1 — first MCP exercise)

The immediate use of the new MCP loop is diagnosing and fixing the Sasha quality failures. These are the confirmed visible problems:

1. **No face** — the head area renders as a flat trapezoid block; the blazer collar has covered or displaced the face layers
2. **Identical emotion renders** — all 6 emotions produce the same pixel output; emotion frame selection or layer switching is not working
3. **Colors don't match registry** — look colors from `characters_registry.json` are not reaching GP material fills

**Diagnostic steps via MCP (Phase 1a):**
1. Open `characters/sasha/sasha.blend` in Blender 5.1
2. Use MCP to print the full GP layer stack and identify where `face.base`, `face.brows`, `face.eyes`, `face.mouth` sit relative to costume layers
3. Scrub to emotion frames (e.g., frame 1 for neutral, frame 10 for angry) via MCP and inspect which layers are visible at each frame
4. Check material slot fill colors via MCP — are they the registry values or defaults?

**Decision gate after diagnosis:**
- If the GP polyline geometry is structurally correct and the problems are layer ordering + material assignment → **fix mode (Phase 2A)**
- If the drawing functions generate fundamentally wrong geometry even with correct layers → **redesign mode (Phase 2B)**

---

## Phase 2A — MCP-Accelerated Bug Fix

Apply fixes identified in Phase 1 with live MCP feedback:

- Fix costume layer draw order — insert costume layers below `face.base` in the GP stack
- Fix color override chain — ensure look colors from registry reach GP material `fill_color`
- Fix emotion frame selection — verify frame numbers map to correct emotion layers
- Each change: execute in running Blender via MCP → viewport result visible immediately → no headless rebuild

Acceptance criteria: face visible, 6 distinct emotion expressions readable at 512px, fill colors match registry hex values.

---

## Phase 2B — GP Drawing Redesign (if Phase 2A insufficient)

If live inspection reveals the drawing functions generate structurally wrong shapes:

- Keep the registry, variant system, and data-driven architecture
- Rewrite character drawing functions with live MCP feedback — load reference images as GP backgrounds in Blender and rebuild geometry against them interactively
- Target visual style: Rick and Morty — spline-based curves, expressive line weight variation, readable silhouettes at 512px
- Tight loop: adjust drawing function → execute via MCP → compare against reference background in viewport → adjust

---

## Phase 3 — Quality Gate

After Phase 2 resolves the core failures:

- Full rebuild render (template → assemble → render) for all turnaround/silhouette/emotion views
- Score each render against the visual quality checklist (silhouettes ≥7.0, turnarounds ≥7.0, emotions ≥7.0, technical ≥8.0)
- Registry-only iteration for any remaining proportion or color issues (no code changes)
- Only proceed to other characters once Sasha passes all thresholds

---

## Files Changed / Added

| Change | Detail |
|---|---|
| `CLAUDE.md` | Update Blender path from 5.0 → 5.1; add MCP workflow section |
| `~/.claude.json` (local project config) | `blender-mcp` server entry (already written by `claude mcp add`) |
| `docs/superpowers/specs/2026-05-24-mcp-first-workflow-rethink-design.md` | This file |

No pipeline Python files change in Phase 0 — the MCP setup is tooling infrastructure only.

---

## Out of Scope

- Applying the new MCP loop to characters other than Sasha before Sasha passes quality gate
- Phase 4 production tooling (Kitsu, camera rigs, video export)
- Replacing the data-driven registry/JSON architecture
- Building a custom MCP tool layer on top of `blender-mcp` (use built-in `execute_python` tool)
