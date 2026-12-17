"""The citation markers and the two bibliography files of this repository (`CITATIONS.md`).

`references.bib` holds the sources of a published or decided thing. `research/references.bib` holds
the sources of research-only work. A file under `research/` can cite an entry of each file. Each
other file can cite only an entry of `references.bib`. A missing file has no entries.

This file runs the tests of `tools/test_references.py`, and it checks the tracked files with the
parser of `tools/check_references.py`. That tool walks the file system and reads only the root file.
These tests read the files of `git ls-files` and the two bibliography files.

The rules that these tests add to the rules of `tools/check_references.py` (decision 0001):

- A key is in one of the two bibliography files only.
- A file outside `research/` cites no entry of `research/references.bib`.
- An entry that a file in a folder named `decisions` cites, and whose URL is on `github.com` or
  `raw.githubusercontent.com`, must pin a full 40-character SHA.
- A marker group must close on its line. The pattern of the tool does not find a group that goes
  across a line end.
"""

import re
import shutil
import subprocess
from pathlib import Path

import check_references as cr
from test_references import ReferencesTests  # noqa: F401  pytest runs the tests of the tool from here

ROOT = Path(__file__).resolve().parents[2]
PINNED = re.compile(r"^https://(github\.com/[^/]+/[^/]+/(blob|tree|commit)|raw\.githubusercontent\.com/[^/]+/[^/]+)/[0-9a-f]{40}(/|$)")
GITHUB = re.compile(r"^https://(github\.com|raw\.githubusercontent\.com)/")
OPEN_GROUP = re.compile(r"\[\s*-?@" + cr.KEY + cr.END + r"[^\[\]\n]*$", re.MULTILINE)


def tracked_texts() -> dict[str, str]:
    """Return the text of each tracked file that the tool reads, without the two test files."""
    names = subprocess.run([shutil.which("git"), "-C", str(ROOT), "ls-files", "-z"], capture_output=True, check=True).stdout  # noqa: S603
    texts = {}
    for name in filter(None, names.decode("utf-8").split("\0")):
        path = ROOT / name
        if path.suffix in cr.EXTENSIONS and path.name not in ("test_references.py", "test_references_repo.py") and path.is_file():
            texts[name] = path.read_text(encoding="utf-8", errors="replace")
    return texts


def entries(path: Path) -> dict[str, dict[str, str]]:
    return cr.parse_bib(path.read_text(encoding="utf-8")) if path.is_file() else {}


def decided() -> dict[str, dict[str, str]]:
    return entries(ROOT / "references.bib")


def research() -> dict[str, dict[str, str]]:
    return entries(ROOT / "research" / "references.bib")


def test_the_two_bibliography_files_are_valid_and_share_no_key() -> None:
    for found in (decided(), research()):
        assert (cr.validate_entries(found) if found else []) == []
    assert sorted(set(decided()) & set(research())) == []


def test_each_marker_names_an_entry_that_its_file_can_cite_and_closes_on_its_line() -> None:
    problems = []
    for name, text in tracked_texts().items():
        allowed = set(decided()) | (set(research()) if name.startswith("research/") else set())
        for key in sorted(cr.citation_keys(text) - allowed):
            where = "an entry of research/references.bib, which only a file under research/ can cite" if key in research() else "no entry"
            problems.append(f"{name}: the citation {key} names {where}")
        problems += [f"{name}: a marker group does not close on its line: {found[:60]}" for found in OPEN_GROUP.findall(text)]
    assert problems == []


def test_a_github_source_that_a_decision_cites_pins_a_full_sha() -> None:
    found = decided() | research()
    problems = []
    for name, text in tracked_texts().items():
        if "/decisions/" not in f"/{name}":
            continue
        for key in sorted(cr.citation_keys(text) & set(found)):
            url = found[key]["url"]
            if GITHUB.match(url) and not PINNED.match(url):
                problems.append(f"{name}: the entry {key} has a GitHub URL with no full SHA: {url}")
    assert problems == []
