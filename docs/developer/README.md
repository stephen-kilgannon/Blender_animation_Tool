# Developer Guide

Architecture, tooling, and workflow reference for extending or integrating the Sci-Fi Pipeline Toolkit.

## Contents

| Guide | Description |
|---|---|
| [Architecture](architecture.md) | Module layout, dependency map, and registration lifecycle |
| [Manifest](manifest.md) | `blender_manifest.toml` schema, `wheels`, `permissions`, local dev setup |
| [Testing](testing.md) | Running the test suite, test structure, adding new tests |
| [Adding an Operator](adding-an-operator.md) | End-to-end walkthrough: logic → operator → registration → tests |

## Quick Start

```bash
# Install dev dependencies (fake-bpy-module for IDE completion + pytest)
pip install -r requirements-dev.txt

# Run the full test suite
pytest tests/ -v
```
