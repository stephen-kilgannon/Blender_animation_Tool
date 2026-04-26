---
title: README, Docs, and Manifest Completion Design
date: 2026-04-26
status: approved
---

# Sci-Fi Pipeline Toolkit — README, Docs & Manifest Design

## Scope

Finalize the extension for public/studio use by:
1. Adding `wheels` and `[permissions]` to `blender_manifest.toml`
2. Creating a root `README.md` as a universal entry point
3. Creating audience-split documentation under `docs/artist/` and `docs/developer/`

---

## 1. blender_manifest.toml Changes

Add two fields to the existing manifest:

```toml
wheels = ["wheels/gazu-0.8.25-py3-none-any.whl"]

[permissions]
network = "Communicate with Kitsu production server"
files = "Read/write shot files and asset libraries"
```

**Rationale:** The `wheels` field bundles the Gazu SDK used by `pipeline/kitsu.py` so it installs cleanly on isolated render nodes. The `[permissions]` block is required by Blender 5.0's extension security model for any add-on that touches the network or filesystem.

---

## 2. README.md (root)

Short entry point (~80 lines). Sections:

- **What it is** — one paragraph describing the sci-fi animation pipeline toolkit
- **Requirements** — Blender 5.0+, Python 3.11+
- **Installation** — drag-and-drop `.zip` into Extensions > Install from Disk
- **Feature Overview** — table: Operator | Category | Purpose (one row per registered operator)
- **Documentation links** — `docs/artist/` and `docs/developer/`
- **Development** — one-liner pointing to `docs/developer/`

---

## 3. docs/artist/

### docs/artist/README.md
Index listing each doc with a one-line description and link.

### docs/artist/modeling.md
Covers `ApplyBooleansOperator`, `GreebifyOperator`, `SmartUnwrapOperator`.
Per operator: what it does, when to use it, step-by-step UI usage.

### docs/artist/rigging.md
Covers `BuildBoneChainOperator`, `AddIKConstraintOperator`, `AddDriverOperator`.

### docs/artist/animation.md
Covers `InsertKeyframesOperator`, `BuildCameraRigOperator`, `DollyZoomOperator`.

### docs/artist/assets-and-shots.md
Covers `MarkAssetOperator`, `ClearAssetOperator`, `BuildShotCollectionsOperator`.
Includes Kitsu integration context (what gets synced to the server).

### docs/artist/rendering.md
Covers `CreatePBRShaderOperator`, `SetRenderSettingsOperator`.

---

## 4. docs/developer/

### docs/developer/README.md
Index listing each doc with a one-line description and link.

### docs/developer/architecture.md
- Repo layout diagram (tree of `pipeline/` modules)
- Module dependency map: which modules import which
- How `__init__.py` registers all classes via `_classes` tuple
- Handler registration lifecycle

### docs/developer/manifest.md
- Full `blender_manifest.toml` schema reference
- Explanation of `wheels` bundling workflow
- `[permissions]` security model
- Local dev setup: fake-bpy-module installation, symlink mounting

### docs/developer/testing.md
- How to run: `pytest tests/`
- Test structure: one `test_*.py` per `pipeline/*.py`
- `tests/conftest.py` mock fixtures
- How to add tests for a new module

### docs/developer/adding-an-operator.md
End-to-end walkthrough:
1. Write logic in `pipeline/<module>.py`
2. Write operator in `pipeline/<module>_operators.py`
3. Import and add to `_classes` in `pipeline/__init__.py`
4. Write tests in `tests/test_<module>_operators.py`

---

## Success Criteria

- `blender_manifest.toml` passes Blender 5.0 manifest validation (wheels + permissions present)
- `README.md` renders cleanly on GitHub with working links
- All docs files exist with correct headings and no placeholder content
- No existing pipeline code is modified
