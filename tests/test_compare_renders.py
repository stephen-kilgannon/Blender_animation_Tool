import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.compare_renders import compare_trees

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "compare_renders.py"


def _png(path, pixel=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.zeros((8, 8, 4), dtype=np.uint8)
    if pixel is not None:
        arr[3, 4] = pixel
    Image.fromarray(arr, "RGBA").save(path)


def test_identical_trees_report_zero(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    _png(tmp_path / "cur" / "a" / "x.png")
    assert compare_trees(str(tmp_path / "base"), str(tmp_path / "cur")) == {"a/x.png": 0}


def test_one_changed_pixel_is_counted(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    _png(tmp_path / "cur" / "a" / "x.png", pixel=(255, 0, 0, 255))
    assert compare_trees(str(tmp_path / "base"), str(tmp_path / "cur")) == {"a/x.png": 1}


def test_a_missing_file_is_minus_one(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    (tmp_path / "cur").mkdir()
    assert compare_trees(str(tmp_path / "base"), str(tmp_path / "cur")) == {"a/x.png": -1}


def test_underscore_folders_in_current_are_skipped(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    _png(tmp_path / "cur" / "a" / "x.png")
    _png(tmp_path / "cur" / "_old" / "y.png")
    assert compare_trees(str(tmp_path / "base"), str(tmp_path / "cur")) == {"a/x.png": 0}


def test_cli_exits_nonzero_on_any_difference(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    _png(tmp_path / "cur" / "a" / "x.png", pixel=(1, 2, 3, 255))
    r = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "base"), str(tmp_path / "cur")],
        capture_output=True,
    )
    assert r.returncode == 1


def test_cli_exits_zero_when_identical(tmp_path):
    _png(tmp_path / "base" / "a" / "x.png")
    _png(tmp_path / "cur" / "a" / "x.png")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "base"), str(tmp_path / "cur")],
        capture_output=True,
    )
    assert r.returncode == 0
