"""No product module outside `skellycam/core/certify/` imports it (ADR-CM2T).

The entry points that start certify on purpose can import it, but only inside a function: `import skellycam` and
each spawned child then load no certify code. The check resolves relative imports. Known gaps: it does not find
`importlib.import_module`, `__import__`, a module name in a string (a spawn target, `-m`) or an entry point that calls
its own importing function at import time.
"""

from __future__ import annotations

import ast
from pathlib import PurePosixPath

from test_tools_import_no_product import ROOT

CERTIFY = "skellycam.core.certify"
ENTRY_POINTS = {"skellycam/__init__.py", "skellycam/__main__.py", "skellycam/certify_values.py"}
SKIPPED = ("skellycam/core/certify/", "skellycam/tests/")


def _modules(node: ast.Import | ast.ImportFrom, package: str) -> list[str]:
    """The modules that an import can load, with a relative import resolved against `package`."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    base = node.module or ""
    if node.level:
        parts = package.split(".")
        base = ".".join(parts[:len(parts) - node.level + 1] + ([base] if base else []))
    return [base] + [f"{base}.{alias.name}" for alias in node.names]


def certify_imports(tree: ast.AST, package: str, top_level_only: bool = False) -> list[int]:
    """The line of each import of certify; with `top_level_only`, not those inside a function."""
    lines, stack = [], [(tree, False)]
    while stack:
        node, in_function = stack.pop()
        if isinstance(node, (ast.Import, ast.ImportFrom)) and not (top_level_only and in_function):
            if any(name == CERTIFY or name.startswith(CERTIFY + ".") for name in _modules(node, package)):
                lines.append(node.lineno)
        inside = in_function or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        stack += [(child, inside) for child in ast.iter_child_nodes(node)]
    return sorted(lines)


def test_no_product_module_imports_certify() -> None:
    found = []
    for path in sorted((ROOT / "skellycam").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(SKIPPED):
            continue
        package = ".".join(PurePosixPath(rel).parent.parts)
        lines = certify_imports(ast.parse(path.read_bytes(), rel), package, top_level_only=rel in ENTRY_POINTS)
        found += [f"{rel}:{line}" for line in lines]
    assert not found, "Only certify and its entry points (in a function) import skellycam.core.certify:\n" + "\n".join(found)


def test_the_check_finds_each_form() -> None:
    package = "skellycam.core.camera_group"
    for text in ("from skellycam.core.certify import catalog", "import skellycam.core.certify.catalog as c",
                 "from skellycam.core import certify", "def f():\n    from skellycam.core.certify.run import certify",
                 "from ..certify import catalog", "from .. import certify", "class A:\n    import skellycam.core.certify"):
        assert certify_imports(ast.parse(text), package), text
    for text in ("from skellycam.core import certify_values", "import skellycam.certify_values",
                 "from skellycam.core.camera import identity", "from . import certify"):
        assert not certify_imports(ast.parse(text), package), text
    lazy = "def f():\n    from skellycam.core.certify import run\nfrom skellycam.core.certify import command\n"
    assert certify_imports(ast.parse(lazy), "skellycam", top_level_only=True) == [3]
