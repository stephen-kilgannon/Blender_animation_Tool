---
name: blender-mcp-iteration
description: Use when starting a live Blender MCP session for GP character work — covers MCP startup, GP object inspection patterns, material inspection, mode management, reload-without-restart workflow, and visual confirmation protocol.
---

# Blender MCP Iteration

## Overview

The MCP server is a live bridge between Claude Code and a running Blender 5.1 session. Use it for all iterative GP work — inspect layer stacks, material flags, stroke point counts, then adjust and re-render without restarting Blender.

## Startup

1. Open Blender 5.1
2. In 3D viewport press **N** → **MCP tab** → **Start MCP Server**
3. Server listens on `localhost:9876`
4. Use `mcp__blender__execute_blender_code` for all inspection and modification

## GP Object Inspection

```python
# List all GP objects and their layer stacks
for obj in bpy.data.objects:
    if obj.type == 'GREASE_PENCIL':
        gp = obj.data
        print(f"Object: {obj.name}")
        for layer in gp.layers:
            print(f"  Layer: {layer.name} blend={layer.blend_mode}")
            for frame in layer.frames:
                for stroke in frame.strokes:
                    pts = stroke.points
                    r0 = pts[0].radius if len(pts) > 0 else 0
                    rn = pts[-1].radius if len(pts) > 0 else 0
                    print(f"    stroke pts={len(pts)} cyclic={stroke.use_cyclic} r0={r0:.4f} rn={rn:.4f}")
```

## Material Inspection

```python
# Check all GP materials for correct flag state
for mat in bpy.data.materials:
    if mat.grease_pencil:
        gp = mat.grease_pencil
        print(f"{mat.name}: show_stroke={gp.show_stroke} show_fill={gp.show_fill} fill={gp.fill_color[:]}")
```

## Shader Effect Inspection

```python
for obj in bpy.data.objects:
    if obj.type == 'GREASE_PENCIL' and obj.shader_effects:
        for fx in obj.shader_effects:
            thresh = getattr(fx, 'threshold', 'n/a')
            print(f"{obj.name}: {fx.name} type={fx.type} threshold={thresh}")
```

## Mode Management

Before any material or modifier work:
```python
obj = bpy.data.objects['HUM.GP']  # 'BOT.GP' for steve
bpy.context.view_layer.objects.active = obj
bpy.ops.object.mode_set(mode='OBJECT')
```

Wrong mode silently does nothing. Always set explicitly.

## Reload Updated Python Without Restart

After editing a pipeline module, reload it in the live session:
```python
import importlib
import bl_ext.user_default.scifi_pipeline.pipeline.gp.infrastructure.gp_utils as gp_utils
importlib.reload(gp_utils)
```

No need to restart Blender — reload the module, then call the updated function.

## Visual Confirmation Protocol

After every change, render the viewport before drawing conclusions:
```python
# Use MCP tool — not execute_blender_code
mcp__blender__render_viewport_to_path(path="C:/tmp/check.png")
```

Don't assess quality from the Blender viewport alone — the rendered output can differ. Always render to a file and view it.

## Operators vs Data API

- **`bpy.ops.*`**: use for standard actions (adding objects, applying modifiers, switching modes) — handles context and defaults automatically
- **`bpy.data.*`**: use for precise control or when you need to avoid side effects (reading properties, setting material flags, inspecting strokes)

Operators change selection and active state as side effects. Re-set `bpy.context.view_layer.objects.active` between sequential operator calls on different objects.

## Common Issues

| Issue | Fix |
|---|---|
| MCP not connecting | Blender → N → MCP tab → Start MCP Server (check it's green) |
| Operator fails silently | Wrong mode — run `bpy.ops.object.mode_set(mode='OBJECT')` first |
| Changes not visible after reload | Call `bpy.context.view_layer.depsgraph.update()` after data changes |
| Material color wrong after change | `mat.grease_pencil.fill_color = (r, g, b, a)` — not `mat.diffuse_color` |
