import ast
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
PIPELINE = ROOT / "pipeline"

ENTRY_POINTS = (
    ROOT / "__init__.py",
    PIPELINE / "__init__.py",
    PIPELINE / "build_all.py",
    PIPELINE / "analyze_iteration.py",
    PIPELINE / "iterate_quality.py",
    PIPELINE / "operators.py",
)


def _modules():
    return sorted(p for p in PIPELINE.rglob("*.py") if "__pycache__" not in p.parts)


def _module_name(path):
    rel = path.relative_to(ROOT).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _read(path):
    return path.read_text(encoding="utf-8-sig")


def _real_syspath_mutations(source: str, filename: str) -> list:
    hits = []
    for node in ast.walk(ast.parse(source, filename=filename)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in ("insert", "append", "extend"):
            value = func.value
            if (isinstance(value, ast.Attribute) and value.attr == "path"
                    and isinstance(value.value, ast.Name) and value.value.id == "sys"):
                hits.append(node.lineno)
    return hits


def test_no_module_uses_sys_path_insert():
    # Bans a module mutating its OWN sys.path — the import-hygiene debt the five deleted
    # shims embodied. The `sys.path.insert` inside build_all's and iterate_quality's
    # --python-expr strings is code for Blender's interpreter, not this one, so an AST
    # walk must be used here: a text grep cannot tell the two apart and fails on correct code.
    offenders = {}
    for path in _modules():
        hits = _real_syspath_mutations(_read(path), str(path))
        if hits:
            offenders[str(path)] = hits
    assert not offenders, f"modules mutating sys.path directly: {offenders}"


def test_no_module_uses_a_star_import():
    offenders = []
    for p in _modules():
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if any(a.name == "*" for a in node.names):
                    offenders.append(f"{p.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, f"star imports found in: {offenders}"


def _module_imports(source: str, filename: str) -> set:
    edges = set()
    for node in ast.walk(ast.parse(source, filename=filename)):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith("pipeline"):
                edges.add(node.module)
                for alias in node.names:
                    edges.add(f"{node.module}.{alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("pipeline"):
                    edges.add(alias.name)
    return edges


def _is_namespace_marker(path, source) -> bool:
    if path.name != "__init__.py":
        return False
    return all(
        isinstance(node, (ast.Import, ast.ImportFrom, ast.Expr, ast.Assign))
        for node in ast.parse(source).body
    )


def _has_main_block(source) -> bool:
    for node in ast.parse(source).body:
        if isinstance(node, ast.If) and "__name__" in ast.dump(node.test):
            return True
    return False


def test_every_module_is_reachable():
    sources = {p: _read(p) for p in _modules()}
    graph = {_module_name(p): _module_imports(sources[p], str(p)) for p in sources}
    known = set(graph)

    markers = {_module_name(p) for p, s in sources.items()
               if _is_namespace_marker(p, s)}

    # Blender invokes these directly with --python <file>, so a __main__ block
    # is an entry point, not dead code.
    frontier = [_module_name(p) for p, s in sources.items() if _has_main_block(s)]
    frontier += [_module_name(p) for p in ENTRY_POINTS
                 if p.exists() and p.is_relative_to(PIPELINE)]

    # A module under test is not dead. tests/ carries a UTF-8 BOM in two files.
    for test_file in sorted((ROOT / "tests").glob("*.py")):
        for edge in _module_imports(_read(test_file), str(test_file)):
            for candidate in (edge, edge.rsplit(".", 1)[0]):
                if candidate in known:
                    frontier.append(candidate)

    root_init = _read(ROOT / "__init__.py")
    frontier += [m for m in known if m in root_init]

    reachable = set()
    while frontier:
        module = frontier.pop()
        if module in reachable or module not in known:
            continue
        reachable.add(module)
        for edge in graph[module]:
            for candidate in (edge, edge.rsplit(".", 1)[0]):
                if candidate in known and candidate not in reachable:
                    frontier.append(candidate)

    orphans = sorted(known - reachable - markers)
    assert not orphans, f"unreachable modules under pipeline/: {orphans}"
