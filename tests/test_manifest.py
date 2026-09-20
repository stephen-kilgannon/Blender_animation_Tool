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


def test_every_declared_wheel_exists():
    missing = [w for w in _load().get("wheels", []) if not (ROOT / w).exists()]
    assert not missing, f"manifest declares wheels that are not in wheels/: {missing}"
