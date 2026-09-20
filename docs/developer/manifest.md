# Manifest & Local Dev Setup

## blender_manifest.toml Schema

The manifest is the sole source of truth for extension metadata. Blender 5.1 validates it on install.

```toml
schema_version = "1.0.0"      # manifest format version — always "1.0.0"
id = "scifi_pipeline"          # globally unique snake_case identifier
version = "0.1.0"              # semantic version shown in the Extensions panel
name = "Sci-Fi Pipeline Toolkit"
tagline = "Production automation tools for sci-fi animation"
maintainer = "Studio Pipeline <pipeline@studio.com>"
type = "add-on"                # always "add-on" for operator/panel extensions
blender_version_min = "5.0.0"  # minimum Blender version; extension won't load below this
license = ["SPDX:GPL-2.0-or-later"]
category = "Pipeline"
wheels = [
    "wheels/pillow-10.4.0-cp311-cp311-win_amd64.whl",
    "wheels/numpy-2.4.4-cp311-cp311-win_amd64.whl",
    "wheels/scikit_learn-1.5.2-cp311-cp311-win_amd64.whl",
    "wheels/scipy-1.17.1-cp311-cp311-win_amd64.whl",
    "wheels/joblib-1.5.3-py3-none-any.whl",
    "wheels/threadpoolctl-3.6.0-py3-none-any.whl",
]  # bundled Python packages

[permissions]
network = "Communicate with Kitsu production server"  # required for gazu HTTP calls
files = "Read/write shot files and asset libraries"   # required for asset library crawling
```

### wheels

The `wheels` list declares `.whl` files to bundle inside the extension archive. Blender extracts and installs them into an isolated environment when the extension is enabled — no `pip install` step is needed on artist machines or render nodes.

To bundle a package:
1. Download the wheel for your target platform: `pip download <package> --no-deps -d wheels/`
2. Add the filename to the `wheels` list in `blender_manifest.toml`.
3. Commit the `.whl` file to the repository (or your package registry).

**Phase 4 (Kitsu integration):** When Kitsu integration begins in Phase 4, add `gazu` to both `wheels/` and this manifest: `pip download gazu==0.8.25 --no-deps -d wheels/`

### [permissions]

Blender 5.1 requires extensions to declare any sensitive capability at install time. Users see these descriptions in the install confirmation dialog. The two capabilities used by this extension:

| Key | When required |
|---|---|
| `network` | Any `gazu` / HTTP call (Kitsu integration) |
| `files` | Reading or writing files outside the blend file (asset library crawling, render output) |

---

## Local Development Setup

### 1. Install fake-bpy-module

`fake-bpy-module` provides stub files so your IDE (VS Code, PyCharm) autocompletes `bpy.*` symbols without a running Blender instance.

```bash
pip install fake-bpy-module-latest
```

### 2. Symlink the repo into Blender's extensions directory

Blender loads extensions from a local directory. Symlink the repo so Blender reads it as an installed extension while you edit with your IDE.

**macOS / Linux:**
```bash
ln -s /path/to/scifi_pipeline \
  ~/Library/Application\ Support/Blender/5.0/extensions/user_default/scifi_pipeline
```

**Windows (run as Administrator):**
```powershell
New-Item -ItemType SymbolicLink `
  -Path "$env:APPDATA\Blender Foundation\Blender\5.0\extensions\user_default\scifi_pipeline" `
  -Target "C:\path\to\scifi_pipeline"
```

After symlinking, enable **Sci-Fi Pipeline Toolkit** in **Edit → Preferences → Extensions**. Changes to Python files take effect after reloading scripts (`App Menu → System → Reload Scripts`) or restarting Blender.

### 3. Packaging for distribution

```bash
cd ..
zip -r scifi_pipeline-0.1.0.zip scifi_pipeline/ \
  --exclude "scifi_pipeline/.git/*" \
  --exclude "scifi_pipeline/.venv/*" \
  --exclude "scifi_pipeline/tests/*"
```

The resulting `.zip` is installable via **Edit → Preferences → Extensions → Install from Disk**.
