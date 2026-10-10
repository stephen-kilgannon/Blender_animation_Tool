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


def test_library_dir_is_present_in_a_fresh_checkout():
    keep = os.path.join(ROOT, "library", ".gitkeep")
    assert os.path.exists(keep), "library/ must survive a clean clone for the documented commands to work"


def test_no_step_generates_a_humanoid_template():
    for name, cmd in STEPS:
        joined = " ".join(cmd)
        assert "gen_humanoid_template" not in joined, name
        assert "humanoid_template.blend" not in joined, name


def test_the_module_is_gone():
    import importlib
    import pytest as _pytest
    with _pytest.raises(ModuleNotFoundError):
        importlib.import_module(
            "pipeline.character.infrastructure.gen_humanoid_template"
        )


def test_the_build_still_has_an_assemble_and_a_render_step():
    names = [n for n, _ in STEPS]
    assert any("ssemble" in n for n in names)
    assert any("ender" in n for n in names)


def test_the_assemble_step_takes_no_library_argument():
    cmd = next(c for name, c in STEPS if name == "Assemble characters")
    assert cmd[cmd.index("--") + 1:] == ["registry/characters", "characters"]
