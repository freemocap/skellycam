"""T-CERT-333: each file of `skellycam/certify_app/` imports only a relative module, the standard library, `fastapi`,
`pydantic`, `httpx`, `psutil` or `skellycam` (specs/certify.md 22.1, specs/shared-packages.md 5.5).

FreeMoCap imports the folder, so it must not need a package that FreeMoCap does not install. The gaps of `imported()`
in `test_tools_import_no_product.py` apply: an `importlib.import_module` or `__import__` call is not found.
"""

from __future__ import annotations

import ast
import sys

from test_tools_import_no_product import ROOT, imported

ALLOWED = {"fastapi", "pydantic", "httpx", "psutil", "skellycam"}


def outside(source: str) -> set[str]:
    return {name for name in imported(ast.parse(source)) if name not in ALLOWED | sys.stdlib_module_names}


def test_each_file_of_the_folder_imports_only_the_allowed_modules() -> None:
    files = sorted((ROOT / "skellycam" / "certify_app").glob("*.py"))
    assert files
    found = [f"{path.relative_to(ROOT).as_posix()}: imports {', '.join(sorted(hits))}"
             for path in files if (hits := outside(path.read_text(encoding="utf-8")))]
    assert not found, "The certify folder imports outside its boundary:\n" + "\n".join(found)


def test_the_check_refuses_another_app_and_a_package_that_is_not_allowed() -> None:
    for source in ("import skellytracker", "from freemocap.x import y", "def f():\n    import requests"):
        assert outside(source), source
    allowed = ("from . import relay\nfrom .app import current\nimport json\nimport fastapi\n"
               "from skellycam.core.types.type_overloads import SharedValue\n")
    assert outside(allowed) == set()
