import json
import os
import tempfile
import pytest

from pipeline.asset.application.validate_colors import (
    hex_to_lab,
    delta_e,
    dominant_colors_from_image,
    validate_character,
)


def test_hex_to_lab_black():
    lab = hex_to_lab("#000000")
    assert lab[0] == pytest.approx(0.0, abs=1.0)
    assert lab[1] == pytest.approx(0.0, abs=1.0)
    assert lab[2] == pytest.approx(0.0, abs=1.0)


def test_hex_to_lab_white():
    lab = hex_to_lab("#FFFFFF")
    assert lab[0] == pytest.approx(100.0, abs=1.0)


def test_delta_e_same_colour_is_zero():
    lab = hex_to_lab("#00FFFF")
    assert delta_e(lab, lab) == pytest.approx(0.0, abs=0.01)


def test_delta_e_black_vs_white_is_large():
    black = hex_to_lab("#000000")
    white = hex_to_lab("#FFFFFF")
    assert delta_e(black, white) > 50.0


def test_delta_e_similar_colours_under_threshold():
    cyan1 = hex_to_lab("#00FFFF")
    cyan2 = hex_to_lab("#00FFFE")
    assert delta_e(cyan1, cyan2) < 1.0


def test_dominant_colors_from_image_returns_n_colors():
    from PIL import Image
    import numpy as np
    img = Image.new("RGB", (64, 64), (0, 255, 255))
    for x in range(32, 64):
        for y in range(64):
            img.putpixel((x, y), (0, 0, 0))
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        img.save(f.name)
        path = f.name
    try:
        colors = dominant_colors_from_image(path, n=2)
        assert len(colors) == 2
        hexes = set(colors)
        assert len(hexes) == 2
    finally:
        os.unlink(path)


def test_validate_character_passes_when_colors_match():
    from PIL import Image
    img = Image.new("RGB", (64, 64), (0x2C, 0x2C, 0x2C))
    with tempfile.TemporaryDirectory() as renders_dir:
        char_dir = os.path.join(renders_dir, "sasha")
        os.makedirs(char_dir)
        img.save(os.path.join(char_dir, "turnaround_front.png"))
        colors = {"suit": "#2C2C2C"}
        result = validate_character("sasha", colors, renders_dir, threshold=15)
    assert result["pass"] is True
    assert result["suit"]["delta_e"] < 15


def test_validate_character_fails_when_colors_mismatch():
    from PIL import Image
    img = Image.new("RGB", (64, 64), (255, 0, 0))
    with tempfile.TemporaryDirectory() as renders_dir:
        char_dir = os.path.join(renders_dir, "sasha")
        os.makedirs(char_dir)
        img.save(os.path.join(char_dir, "turnaround_front.png"))
        colors = {"suit": "#2C2C2C"}
        result = validate_character("sasha", colors, renders_dir, threshold=15)
    assert result["pass"] is False


def test_run_validation_reads_a_registry_directory(tmp_path):
    import json
    from pipeline.asset.application.validate_colors import run_validation
    reg = tmp_path / "characters"
    reg.mkdir()
    (reg / "sasha.json").write_text(json.dumps({"archetype": "humanoid"}), encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(SystemExit):
        run_validation(str(reg), str(tmp_path / "renders"), str(out))
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary == {"sasha": {"pass": False, "reason": "render missing"}}


def test_the_registry_loader_needs_no_bpy():
    import ast
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character" / "domain"
           / "registry.py").read_text(encoding="utf-8")
    imports = [n.names[0].name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import)]
    assert "bpy" not in imports
