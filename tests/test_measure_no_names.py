import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).parent.parent
VIEWS = {"front", "side", "quarter", "back"}
IMAGE_SIZES = {512, 1024}
# Phase 5 tools that predate the measurement system and name characters on purpose
EXCLUDED = {"measure_character.py", "measure_depth.py"}
REFERENCE_FILE = re.compile(r"[^'\"]\.(jpeg|jpg|png)$", re.IGNORECASE)


def _scanned():
    files = [*(ROOT / "pipeline" / "qa" / "measure").rglob("*.py"),
             *(ROOT / "scripts").glob("measure*.py")]
    return sorted(f for f in files if f.name not in EXCLUDED)


def _trees():
    return [(f, ast.parse(f.read_text(encoding="utf-8"))) for f in _scanned()]


def _where(f, node):
    return f"{f.relative_to(ROOT)}:{node.lineno}"


def test_the_scan_covers_the_measure_package():
    names = {f.name for f in _scanned()}
    assert {"raster.py", "vocabulary.py", "reach.py"} <= names
    assert not names & EXCLUDED


def test_measure_code_names_no_character():
    characters = sorted(p.stem for p in (ROOT / "registry" / "characters").glob("*.json"))
    assert len(characters) == 9
    pattern = re.compile(r"\b(" + "|".join(characters) + r")\b", re.IGNORECASE)
    hits = [f"{f.relative_to(ROOT)}:{i}: {m.group(0)}"
            for f in _scanned()
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
            for m in pattern.finditer(line)]
    assert not hits, hits


def test_measure_code_names_no_reference_file():
    hits = [f"{_where(f, n)}: {n.value!r}" for f, tree in _trees() for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and REFERENCE_FILE.search(n.value)]
    assert not hits, hits


def test_measure_code_has_no_image_size_or_view_list():
    sizes, lists = [], []
    for f, tree in _trees():
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and type(n.value) is int and n.value in IMAGE_SIZES:
                sizes.append(_where(f, n))
            if isinstance(n, (ast.Tuple, ast.List, ast.Set)):
                named = [e.value for e in n.elts if isinstance(e, ast.Constant) and e.value in VIEWS]
                if len(named) >= 2:
                    lists.append(_where(f, n))
    assert not sizes, sizes
    assert not lists, lists


def test_nothing_under_pipeline_qa_imports_bpy():
    hits = []
    for f in (ROOT / "pipeline" / "qa").rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            modules = ([a.name for a in n.names] if isinstance(n, ast.Import)
                       else [n.module or ""] if isinstance(n, ast.ImportFrom) else [])
            if any(m == "bpy" or m.startswith("bpy.") for m in modules):
                hits.append(_where(f, n))
    assert not hits, hits
