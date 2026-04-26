# Extension Framework & Dev Environment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bootstrap a version-controlled Blender 5.0 extension project with IDE autocompletion, a validated manifest, minimal registration, and a symlinked dev workflow so all subsequent pipeline subsystems can be built and tested without touching the Blender installation.

**Architecture:** The project root (`DevSecOps_2/`) is itself the extension package. A single symlink mounts it into Blender's `extensions/user_default/scifi_pipeline/` directory. `fake-bpy-module` provides `bpy` stubs so VS Code resolves all Blender symbols without a running instance. Tests run in two tiers: pure-Python (`pytest`) for structure and registration, and headless Blender CLI for integration smoke tests.

**Tech Stack:** Python 3.14, Blender 5.0 extensions API, `blender_manifest.toml` schema 1.0.0, `fake-bpy-module-latest`, `pytest`, VS Code

---

## File Map

| Path | Responsibility |
|------|---------------|
| `blender_manifest.toml` | Extension metadata, permissions, Blender version lock |
| `__init__.py` | Entry point — `register()` / `unregister()` only |
| `requirements-dev.txt` | Dev-only tools: fake-bpy-module, pytest |
| `.vscode/settings.json` | Points VS Code at venv interpreter for bpy stubs |
| `.gitignore` | Excludes venv, `__pycache__`, `.pytest_cache` |
| `tests/test_manifest.py` | Validates manifest schema fields and types |
| `tests/test_registration.py` | Verifies register/unregister run without errors |
| `tests/blender_smoke_test.py` | Headless Blender integration — confirms import + version |

---

## Task 1: Git Init & Project Scaffolding

**Files:**
- Create: `.gitignore`
- Create: `requirements-dev.txt`

- [ ] **Step 1: Initialize git repo**

```bash
cd "C:/Users/Stephen/Documents/DevSecOps_2"
git init
```

Expected output: `Initialized empty Git repository in .../DevSecOps_2/.git/`

- [ ] **Step 2: Create `.gitignore`**

```
.venv/
__pycache__/
*.pyc
.pytest_cache/
*.blend1
*.blend2
```

- [ ] **Step 3: Create `requirements-dev.txt`**

```
fake-bpy-module-latest
pytest
```

- [ ] **Step 4: Create virtual environment and install deps**

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt
```

Expected: both packages install without errors. Verify:

```bash
python -c "import bpy; print(bpy.app.version)"
```

Expected output: a version tuple like `(4, 3, 0)` — the stub version. This confirms stubs are importable.

- [ ] **Step 5: Commit**

```bash
git add .gitignore requirements-dev.txt
git commit -m "chore: init repo with dev dependencies"
```

---

## Task 2: VS Code IDE Configuration

**Files:**
- Create: `.vscode/settings.json`

- [ ] **Step 1: Create `.vscode/settings.json`**

```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe",
    "python.analysis.extraPaths": [
        "${workspaceFolder}/.venv/Lib/site-packages"
    ]
}
```

- [ ] **Step 2: Reload VS Code Python interpreter**

Open the Command Palette (`Ctrl+Shift+P`) → `Python: Select Interpreter` → choose `.venv`.

- [ ] **Step 3: Verify bpy autocompletion**

Open any `.py` file, type `import bpy` then `bpy.` — VS Code IntelliSense should show `bpy.data`, `bpy.context`, `bpy.ops`, `bpy.app`, etc.

If completion does not appear, run:

```bash
source .venv/Scripts/activate
pip show fake-bpy-module-latest
```

Confirm the package is installed in the active venv.

- [ ] **Step 4: Commit**

```bash
git add .vscode/settings.json
git commit -m "chore: configure VS Code for bpy stub completion"
```

---

## Task 3: blender_manifest.toml

**Files:**
- Create: `tests/test_manifest.py`
- Create: `blender_manifest.toml`

- [ ] **Step 1: Write the failing test**

Create `tests/test_manifest.py`:

```python
import tomllib
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
MANIFEST = ROOT / "blender_manifest.toml"


def _load():
    with open(MANIFEST, "rb") as f:
        return tomllib.load(f)


def test_manifest_file_exists():
    assert MANIFEST.exists(), f"blender_manifest.toml not found at {MANIFEST}"


def test_required_fields_present():
    m = _load()
    required = [
        "schema_version", "id", "version", "name",
        "tagline", "maintainer", "type",
        "blender_version_min", "license",
    ]
    for field in required:
        assert field in m, f"Missing required field: '{field}'"


def test_type_is_addon():
    assert _load()["type"] == "add-on"


def test_id_is_valid_python_identifier():
    addon_id = _load()["id"]
    assert addon_id.isidentifier(), f"id '{addon_id}' is not a valid Python identifier"
    assert "-" not in addon_id, "id must use underscores, not hyphens"


def test_blender_version_min_is_semver():
    version = _load()["blender_version_min"]
    parts = version.split(".")
    assert len(parts) == 3, f"blender_version_min must have 3 parts, got: {version}"
    assert all(p.isdigit() for p in parts), f"All version parts must be digits: {version}"


def test_license_is_list():
    assert isinstance(_load()["license"], list)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
source .venv/Scripts/activate
pytest tests/test_manifest.py -v
```

Expected: `FAILED tests/test_manifest.py::test_manifest_file_exists` — file doesn't exist yet.

- [ ] **Step 3: Create `blender_manifest.toml`**

```toml
schema_version = "1.0.0"
id = "scifi_pipeline"
version = "0.1.0"
name = "Sci-Fi Pipeline Toolkit"
tagline = "Production automation tools for sci-fi animation"
maintainer = "Studio Pipeline <pipeline@studio.com>"
type = "add-on"
blender_version_min = "5.0.0"
license = ["SPDX:GPL-2.0-or-later"]
category = "Pipeline"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_manifest.py -v
```

Expected: all 6 tests `PASSED`.

- [ ] **Step 5: Commit**

```bash
git add blender_manifest.toml tests/test_manifest.py
git commit -m "feat: add blender_manifest.toml with schema validation tests"
```

---

## Task 4: Minimal `__init__.py` with Registration

**Files:**
- Create: `tests/test_registration.py`
- Create: `__init__.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_registration.py`:

```python
import sys
import pathlib
import importlib.util
from unittest.mock import MagicMock


def _load_addon():
    """Load __init__.py with bpy mocked so it runs outside Blender."""
    sys.modules["bpy"] = MagicMock()
    sys.modules["bpy.props"] = MagicMock()
    sys.modules["bpy.types"] = MagicMock()
    sys.modules["bpy.utils"] = MagicMock()

    init_path = pathlib.Path(__file__).parent.parent / "__init__.py"
    spec = importlib.util.spec_from_file_location("scifi_pipeline_init", init_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_register_is_callable():
    mod = _load_addon()
    assert callable(mod.register), "__init__.py must define a register() function"


def test_unregister_is_callable():
    mod = _load_addon()
    assert callable(mod.unregister), "__init__.py must define an unregister() function"


def test_register_does_not_raise():
    mod = _load_addon()
    mod.register()


def test_unregister_does_not_raise():
    mod = _load_addon()
    mod.register()
    mod.unregister()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_registration.py -v
```

Expected: `FAILED` — `__init__.py` does not exist.

- [ ] **Step 3: Create `__init__.py`**

```python
def register():
    pass


def unregister():
    pass
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_registration.py -v
```

Expected: all 4 tests `PASSED`.

- [ ] **Step 5: Run full test suite**

```bash
pytest tests/ -v
```

Expected: all 10 tests `PASSED`.

- [ ] **Step 6: Commit**

```bash
git add __init__.py tests/test_registration.py
git commit -m "feat: add minimal register/unregister entry point with tests"
```

---

## Task 5: Symlink into Blender 5.0 Extensions Directory

**Files:** None modified — filesystem operation only.

**Prerequisite:** Windows Developer Mode must be enabled (Settings → System → For Developers → Developer Mode: ON), or run the terminal as Administrator. This allows `ln -s` to create symlinks in Git Bash.

- [ ] **Step 1: Verify the extensions target directory exists**

```bash
ls "/c/Users/Stephen/AppData/Roaming/Blender Foundation/Blender/5.0/extensions/user_default/"
```

Expected: directory listing (may be empty or contain other extensions).

- [ ] **Step 2: Create the symlink**

```bash
ln -s \
  "C:/Users/Stephen/Documents/DevSecOps_2" \
  "/c/Users/Stephen/AppData/Roaming/Blender Foundation/Blender/5.0/extensions/user_default/scifi_pipeline"
```

If `ln -s` fails with a permissions error, use PowerShell as Administrator instead:

```powershell
New-Item -ItemType SymbolicLink `
  -Path "C:\Users\Stephen\AppData\Roaming\Blender Foundation\Blender\5.0\extensions\user_default\scifi_pipeline" `
  -Target "C:\Users\Stephen\Documents\DevSecOps_2"
```

- [ ] **Step 3: Verify the symlink resolves correctly**

```bash
ls "/c/Users/Stephen/AppData/Roaming/Blender Foundation/Blender/5.0/extensions/user_default/scifi_pipeline/"
```

Expected: you see `blender_manifest.toml`, `__init__.py`, `tests/`, etc. — the contents of your project root.

- [ ] **Step 4: Verify Blender sees the extension**

Open Blender 5.0 → Edit → Preferences → Extensions → scroll to find `Sci-Fi Pipeline Toolkit` under `user_default`. It should appear as a locally installed extension. Enable it if not already enabled.

> If Blender shows a red error badge, open the Blender System Console (Window → Toggle System Console on Windows) to read the error message and fix the manifest or `__init__.py` accordingly.

---

## Task 6: Headless Blender Smoke Test

**Files:**
- Create: `tests/blender_smoke_test.py`

This test runs **inside Blender**, not via pytest. It verifies the extension is importable in the real Blender Python environment.

- [ ] **Step 1: Locate the Blender executable**

```bash
ls "/c/Program Files/Blender Foundation/Blender 5.0/" | grep -i blender
```

Expected output includes `blender.exe`. Note the full path — used in Step 3.

If Blender is installed elsewhere:

```bash
find "/c/Program Files" -name "blender.exe" 2>/dev/null
```

- [ ] **Step 2: Create `tests/blender_smoke_test.py`**

```python
"""
Headless Blender integration smoke test.
Run from project root with:
    "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
        --background --python tests/blender_smoke_test.py
"""
import sys
import bpy


def main():
    version = bpy.app.version
    version_str = ".".join(str(v) for v in version)
    print(f"[SMOKE] Blender version: {version_str}")

    if version[0] < 5:
        print(f"[SMOKE] FAIL: expected Blender 5.x, got {version_str}")
        sys.exit(1)

    try:
        import scifi_pipeline
        print("[SMOKE] PASS: scifi_pipeline is importable")
    except ImportError as exc:
        print(f"[SMOKE] FAIL: cannot import scifi_pipeline: {exc}")
        print("[SMOKE] Ensure the symlink exists and the extension is enabled in preferences.")
        sys.exit(1)

    try:
        scifi_pipeline.register()
        print("[SMOKE] PASS: register() completed without error")
        scifi_pipeline.unregister()
        print("[SMOKE] PASS: unregister() completed without error")
    except Exception as exc:
        print(f"[SMOKE] FAIL: register/unregister raised: {exc}")
        sys.exit(1)

    print("[SMOKE] All checks passed.")


main()
```

- [ ] **Step 3: Run the smoke test headlessly**

```bash
"/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
  --background \
  --python tests/blender_smoke_test.py
```

Expected output (within Blender's verbose stdout):

```
[SMOKE] Blender version: 5.0.x
[SMOKE] PASS: scifi_pipeline is importable
[SMOKE] PASS: register() completed without error
[SMOKE] PASS: unregister() completed without error
[SMOKE] All checks passed.
```

If you see `FAIL: cannot import scifi_pipeline`, the symlink is not in place or the extension was never enabled. Re-run Task 5 Step 4.

- [ ] **Step 4: Commit**

```bash
git add tests/blender_smoke_test.py
git commit -m "test: add headless Blender smoke test for extension load"
```

---

## Self-Review

**Spec coverage:**
- Extension manifest schema → Task 3
- fake-bpy-module IDE stubs → Tasks 1 & 2
- Symlink dev workflow → Task 5
- register/unregister entry point → Task 4
- Headless verification → Task 6
- Git version control → Task 1

**No gaps found.** All spec requirements for Subsystem 1 have corresponding tasks.

**Type consistency:** No shared types across tasks — each task is self-contained.

**Placeholder scan:** No TBDs, no "implement later", no steps without code.
