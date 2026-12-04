"""T-CERT-215 (specs/certify.md 3.5.16 "Why class B is safe"): no file of the product imports a module or names a
path under an allowed folder of the tree rule.

A path of class B does not make the tree modified. Thus no file of class B can be imported or run by the product at
run time. A file that the product reads or runs under an allowed folder must be in `code` of `[repo]`.

The check reads each `.py` file of `skellycam/` outside `skellycam/tests/` (the tests are not the product at run
time): the first name of each import (`imported()` of `test_tools_import_no_product.py`) and each string constant
that is not a docstring. A string names a path when its first name before `/` or `\\`, or its first module name
before `.`, is the first name of a pattern of `allowed`. The gaps: a path that the code builds at run time from
data; a pattern with a wildcard in its first name (`*.md`, `**/...`, `.venv*/**`, `*-docs/**`), because a bare file
name does not tell its folder.
"""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import PurePosixPath

from test_tools_import_no_product import ROOT, imported

RULE = tomllib.loads((ROOT / "certify-tree-rule.toml").read_text(encoding="utf-8"))


def allowed_names(rule: dict) -> set[str]:
    """The first name of each pattern of `allowed` that has no wildcard in its first name."""
    patterns = rule["shared"]["allowed"] + rule["repo"]["allowed"]
    return {first for first in (p.split("/")[0] for p in patterns) if not re.search(r"[*?\[]", first)}


def docstrings(tree: ast.AST) -> set[int]:
    nodes = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    return {id(node.body[0].value) for node in ast.walk(tree) if isinstance(node, nodes) and node.body
            and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}


def named(tree: ast.AST, names: set[str], code: list[str]) -> set[str]:
    """Each import and each string of `tree` that names a path under an allowed folder, less the paths of `code`."""
    found = {f"import {name}" for name in imported(tree) & names}
    skip = docstrings(tree)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in skip:
            continue
        text = node.value.strip()
        first = re.split(r"[/\\]", text)[0]
        module = text.split(".")[0] if re.fullmatch(r"[A-Za-z_][\w.]*", text) else None
        if (first in names or module in names) and not any(
                PurePosixPath(text.replace("\\", "/")).full_match(p, case_sensitive=False) for p in code):
            found.add(repr(text))
    return found


def test_t_cert_215_no_product_file_imports_or_names_an_allowed_folder() -> None:
    names, code = allowed_names(RULE), RULE["repo"].get("code", [])
    found = [
        f"{path.relative_to(ROOT).as_posix()}: {', '.join(sorted(hits))}"
        for path in sorted((ROOT / "skellycam").rglob("*.py"))
        if "tests" not in path.relative_to(ROOT / "skellycam").parts[:1]
        and (hits := named(ast.parse(path.read_bytes(), str(path)), names, code))
    ]
    assert not found, ("A product file reads or runs a path of class B. Put the path in `code` of `[repo]` of "
                       "certify-tree-rule.toml:\n" + "\n".join(found))


def test_t_cert_215_the_check_finds_each_form() -> None:
    names = allowed_names(RULE)
    assert {"docs", "specs", ".github", "decisions"} <= names
    tree = ast.parse('"""A docstring about docs/a.md."""\nimport docs\nopen("specs/a.md")\nroot / ".github"\n'
                     'importlib.import_module("decisions.x")\n')
    assert named(tree, names, []) == {"import docs", "'specs/a.md'", "'.github'", "'decisions.x'"}
    assert named(tree, names, ["specs/a.md"]) == {"import docs", "'.github'", "'decisions.x'"}
