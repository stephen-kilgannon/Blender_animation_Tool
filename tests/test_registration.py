import sys
import pathlib
import importlib.util


def _load_addon():
    """Load __init__.py via importlib. Relies on conftest.py for bpy mock."""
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
