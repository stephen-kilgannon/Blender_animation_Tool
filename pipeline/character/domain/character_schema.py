def validate_character(name: str, cfg: dict) -> None:
    try:
        import jsonschema  # noqa: F401
    except ImportError:
        # jsonschema is venv-only, so inside Blender the schema is enforced by the test suite instead
        return
    from pipeline.draw.schema import validate
    validate("character", cfg, name)
