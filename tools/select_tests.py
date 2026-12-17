#!/usr/bin/env python3
"""Print the test commands that a change must run, from the "When to run" table of AGENTS.md.

Usage::

    uv run python tools/select_tests.py                 # the changes since the merge base, and the uncommitted files
    uv run python tools/select_tests.py --base <ref>    # the changes since the merge base with <ref>
    uv run python tools/select_tests.py PATH ...        # the given paths
    uv run python tools/select_tests.py --json PATH ... # the result as JSON

Each row of the table whose files match adds its commands, with no duplicate. A docs file and a test file
add the commands of their row, also in a change with other files (``MIXED``). "Each other file" matches
the files that no other row matches. ``uv run pytest tools/tests`` runs for each change; the tool prints it
only when no other command runs it. ``tools/tests/test_select_tests.py`` checks that ``ROWS`` agrees with
the table. The quick set prints as its two phases. Standard library and the git CLI only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tomllib
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASES = ("dom/native-jpeg-next", "dom/native-jpeg", "origin/development")
TOOLS = "uv run pytest tools/tests"
QUICK_SET = ("not pace and not capture_timing and not capture_local and not ring_slow and not recorder_slow"
             " and not certify_slow and not sample_data and not real_data")
QUICK_DEFINITION = f'uv run pytest -m "{QUICK_SET}"'
# The two phases of the quick set (ADR-QEB4): phase 1 on 4 workers, then phase 2 alone. Their union is the quick set.
QUICK = [f'uv run pytest -n 4 --dist loadgroup -m "{QUICK_SET} and not camera_hardware and not recorder_bench and not alone"',
         f'uv run pytest -m "{QUICK_SET} and (camera_hardware or recorder_bench or alone)"']
QUICK_NOTES = {QUICK[0]: "phase 1; needs the exclusive test lock", QUICK[1]: "phase 2; needs the exclusive test lock"}
DOCS = (f"{TOOLS} skellycam/tests/preview/test_interface_note.py skellycam/tests/certify/test_source_tree.py"
        " skellycam/tests/certify/test_certify_check_list.py skellycam/tests/preview/test_old_format_deleted.py"
        " skellycam/tests/frame_ring/test_camera_process.py::test_t_ring_32_old_code_gone")
UI_SUITES = ["npm run test:player:unit", "npm run test:player:browser"]
UI = ["npm run test:cameras", *UI_SUITES, "npm run test:recording-shutdown", "npm run test:certify",
      "npx tsc --noEmit",
      "npx tsc -p tsconfig.tests.json --noEmit",
      "uv run pytest skellycam/tests/preview/test_camera_message_fixture.py skellycam/tests/preview/test_old_format_deleted.py"]
MIXED = ("A file of the first row or of the row \"Only test files\" in a change with other files adds the"
         " commands of its row.")
TEST_FILES = "uv run pytest <changed test files>"
CODE_TESTS = "uv run pytest <test files of the changed code>"


def is_test(path: str) -> bool:
    return path.startswith("skellycam/tests/") and fnmatch(path.rsplit("/", 1)[-1], "test_*.py")


def is_docs(path: str) -> bool:
    if path.startswith(("decisions/", "specs/", "tools/", "skellycam-docs/")):
        return True
    return path.endswith(".md") and not path.startswith(("skellycam/", "skellycam-ui/"))


def is_helper(path: str) -> bool:
    """A shared test helper: each file under skellycam/tests/ that is not a test_*.py file."""
    return path.startswith("skellycam/tests/") and not is_test(path)


def is_product(path: str) -> bool:
    return path.startswith("skellycam/") and path.endswith(".py") and not path.startswith("skellycam/tests/")


# One row for each row of the table, in its order: (name, the code spans of its first column, the
# kind of match, a test for the files that the first column names in words, its commands).
ROWS = [
    ("Only docs, decisions/, specs/ or tools/", ["decisions/", "specs/", "tools/"], "each", is_docs, [DOCS]),  # MIXED
    ("skellycam-ui/**", ["skellycam-ui/**"], "each", None, UI),
    ("paths of the UI suites", ["skellycam/__init__.py", "skellycam/api/**", "skellycam/core/**",
                                "skellycam/utilities/**", "pyproject.toml", "uv.lock", "skellycam/tests/preview/**",
                                "skellycam/tests/capture/fake_source.py",
                                "skellycam/tests/capture_timings/summary_fixture.json"], "each", None, UI_SUITES),
    ("Only test files", [], "each", is_test, [TEST_FILES]),  # MIXED
    ("conftest.py, mocks, shared test helper, pyproject.toml or uv.lock",
     ["conftest.py", "skellycam/tests/mocks/**", "pyproject.toml", "uv.lock"], "each", is_helper, QUICK),
    ("Python product code", [], "each", is_product, [*QUICK, CODE_TESTS]),
    # The patterns of this row are only the examples of the table: the row takes each file left over.
    ("Each other file", [".github/workflows/**", "certify-tree-rule*.toml", "kit.toml"], "rest", None, QUICK),
]


def matches(path: str, pattern: str) -> bool:
    if pattern == "conftest.py":  # a conftest.py in each folder, but tools/tests/conftest.py is a file of tools/
        return path.rsplit("/", 1)[-1] == pattern and not path.startswith("tools/")
    return fnmatch(path, pattern.replace("**", "*") + ("*" if pattern.endswith("/") else ""))


def slow_markers(root: Path) -> set[str]:
    """The markers of pyproject.toml that need the exclusive test lock: the markers that phase 1 of the quick set
    leaves out."""
    try:
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        names = {m.split(":")[0].strip() for m in data["tool"]["pytest"]["ini_options"]["markers"]}
    except (OSError, KeyError):
        names = set()
    return names & set(re.findall(r"not (\w+)", QUICK[0]))


def importers(paths: list[str], root: Path) -> list[str]:
    """The test files that import a changed module by its dotted path or by `from <package> import <name>`."""
    # shortcut: direct imports only, a test that uses the module through a helper is missed; the quick set runs
    # it only when it has no timed marker. Upgrade to an import graph if an audit shows a missed timed test.
    modules = {p[:-3].replace("/", ".").removesuffix(".__init__") for p in paths} - {"skellycam"}
    if not modules:
        return []
    found = []
    for m in modules:
        package, _, name = m.rpartition(".")
        found.append(rf"\b{re.escape(m)}\b|from {re.escape(package)} import (?:\([^)]*|[^\n]*)\b{name}\b")
    pattern = re.compile("|".join(found))
    return sorted(p.relative_to(root).as_posix() for p in (root / "skellycam/tests").rglob("test_*.py")
                  if pattern.search(p.read_text(encoding="utf-8", errors="replace")))


def select(paths: list[str], root: Path = ROOT) -> list[dict[str, str]]:
    """The commands for the changed paths (relative to root): a list of {command, row, note}."""
    paths = sorted({p.replace("\\", "/").removeprefix("./") for p in paths if p.strip()})
    done: set[str] = set()
    out: dict[str, dict[str, str]] = {}
    for name, patterns, kind, test, commands in ROWS:
        hit = [p for p in paths if any(matches(p, x) for x in patterns) or (test and test(p))]
        if kind == "rest":
            hit = [p for p in paths if p not in done]
        done |= set(hit)
        for command in commands if hit else []:
            files = []
            if command == TEST_FILES:
                files = [p for p in hit if (root / p).is_file()]
            elif command == CODE_TESTS:
                files = importers(hit, root)
            note = QUICK_NOTES.get(command, "")
            if command.startswith(("npm", "npx")):
                note = "in skellycam-ui/"
            if "<" in command:
                if not files:
                    continue
                command = command[:command.index("<")] + " ".join(files)
                slow = sorted(slow_markers(root) & {m for f in files for m in re.findall(
                    r"pytest\.mark\.(\w+)", (root / f).read_text(encoding="utf-8", errors="replace"))})
                note = "no marker filter" + (f"; needs the exclusive test lock (markers {', '.join(slow)})"
                                             if slow else "")
            out.setdefault(command, {"command": command, "row": name, "note": note})
    if not any(c in QUICK or c.startswith(TOOLS) for c in out):
        out[TOOLS] = {"command": TOOLS, "row": "each change", "note": ""}
    return list(out.values())


def git(*args: str) -> list[str]:
    result = subprocess.run(["git", *args, "-z"], cwd=ROOT, capture_output=True, encoding="utf-8", check=True)
    return [p for p in result.stdout.split("\0") if p]


def changed(base: str | None) -> list[str]:
    if base is None:
        base = next((b for b in DEFAULT_BASES if subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", b], cwd=ROOT, capture_output=True).returncode == 0), "HEAD")
    # --no-renames: a moved module gives its old path too, so the importers of the old path are found
    return [*git("diff", "--name-only", "--no-renames", f"{base}...HEAD"), *git("diff", "--name-only", "--no-renames", "HEAD"),
            *git("ls-files", "--others", "--exclude-standard")]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="changed paths, relative to the repository root")
    parser.add_argument("--base", help=f"the ref for the merge base (default: the first of {', '.join(DEFAULT_BASES)})")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    result = select(args.paths or changed(args.base))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for r in result:
            print(f"{r['command']}    # {r['row']}" + (f"; {r['note']}" if r["note"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
