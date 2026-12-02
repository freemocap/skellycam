"""No file in `skellycam/`, also a test, imports `freemocap`, `skellytracker` or `skellyforge` (AGENTS.md section 4).

SkellyCam must stay usable alone (Q1104, ADR-3M79). The gaps of `imported()` in `test_tools_import_no_product.py`
apply: an `importlib.import_module` or `__import__` call is not found.
"""

from __future__ import annotations

import ast

from test_tools_import_no_product import ROOT, imported

OTHER_APPS = {"freemocap", "skellytracker", "skellyforge"}


def test_no_file_in_the_product_imports_another_app() -> None:
    found = [
        f"{path.relative_to(ROOT).as_posix()}: imports {', '.join(sorted(hits))}"
        for path in sorted((ROOT / "skellycam").rglob("*.py"))
        if (hits := imported(ast.parse(path.read_bytes(), str(path))) & OTHER_APPS)
    ]
    assert not found, "SkellyCam must not import another app:\n" + "\n".join(found)
