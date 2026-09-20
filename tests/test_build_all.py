import os
from pipeline.build_all import STEPS, ROOT


def test_no_step_references_a_shim_path():
    shims = (
        "pipeline/assemble_characters.py",
        "pipeline/gen_humanoid_template.py",
        "pipeline/render_batch.py",
        "pipeline/render_scenes.py",
        "pipeline/shot_expander.py",
    )
    for _, cmd in STEPS:
        for shim in shims:
            assert shim not in cmd, f"{shim} still invoked by build_all"


def test_every_script_path_exists():
    for _, cmd in STEPS:
        idx = cmd.index("--python")
        script = cmd[idx + 1]
        assert os.path.exists(os.path.join(ROOT, script)), f"missing: {script}"


def test_assemble_step_points_at_the_registry_directory():
    cmd = next(c for name, c in STEPS if name == "Assemble characters")
    assert "registry/characters" in cmd
    assert "registry/characters.json" not in cmd
    assert os.path.isdir(os.path.join(ROOT, "registry", "characters"))


def test_every_step_puts_repo_root_on_sys_path():
    for _, cmd in STEPS:
        assert "--python-expr" in cmd
        expr = cmd[cmd.index("--python-expr") + 1]
        assert "sys.path.insert" in expr


def test_props_library_is_built_before_characters_are_assembled():
    names = [name for name, _ in STEPS]
    assert "Props library" in names, "build_all never builds library/props_library.blend"
    assert names.index("Props library") < names.index("Assemble characters")


def test_library_dir_is_present_in_a_fresh_checkout():
    keep = os.path.join(ROOT, "library", ".gitkeep")
    assert os.path.exists(keep), "library/ must survive a clean clone for the documented commands to work"
