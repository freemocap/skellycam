#!/usr/bin/env python3
"""Check that the test lists, the parity table, the counts and the decision rows of windows-capture.md agree.

Usage::

    python tools/check_spec_counts.py [PATH]   # default: specs/windows-capture.md

The tool reads only ``specs/windows-capture.md`` (ADR-F6Y6, Q1359). It finds each section by its heading
(``### 16.2 ...``), not by a line number. It checks these rules (ADR-F6Y6, Q1357 and Q1358):

1. A test row is a row ``| T-CAP-n | <step> | <kind> | ... |`` of a test list: 16.2, 16.8, 21.10, 22.3 and
   22.7. An ID counts one time. Its step and its kind come from its first row in that order.
2. Each test row has a row ``| T-CAP-n | <Windows> | <Linux> | <macOS> |`` in the parity table 16.7. Each row of
   16.7 has a test row.
3. A test runs on a system when its cell of 16.7 starts with "runs". A test that runs on no system does not count.
4. Each cell of the counts table 16.6 (one row for each step and the row ``All``, one column for each kind and
   the column ``Total``) is ``N (W / L / M)`` from the rows: N tests, and the tests of them that run on Windows,
   Linux and macOS. A cell with no test is ``0``. The kind of each counted test has a column, and its step has a
   row.
5. The "Short form" line of 16.7 gives the count of the rows for each of these: the tests that run on Windows,
   on Linux and on macOS; the tests that run on Windows and not on Linux, by the start of their Linux cell:
   "counterpart", "no counterpart until phase 7" and "not applicable", with the reason letters of the last two;
   and the IDs of the tests that run on Linux and not on Windows.
6. Each ``T-CAP-n`` that a row of the decision table 16.5 names runs on at least one system. Thus 16.5 names no
   retired, removed or replaced test. ``T-CAP-a to T-CAP-b`` names each ID from a to b.

The tool prints each error and exits 1 when it finds one. ``tools/tests/test_check_spec_counts.py`` runs it on
the spec. Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1] / "specs" / "windows-capture.md"
TEST_LISTS = ("16.2", "16.8", "21.10", "22.3", "22.7")
SECTIONS = ("16.5", "16.6", "16.7", *TEST_LISTS)
ID = r"T-CAP-(\d+)"


def sections(text: str) -> dict[str, str]:
    """The body of each numbered heading, to the next heading of any level."""
    found: dict[str, str] = {}
    parts = re.split(r"^(#{1,6} .*)$", text, flags=re.MULTILINE)
    for heading, body in zip(parts[1::2], parts[2::2], strict=True):
        m = re.match(r"#+ (\d+\.\d+) ", heading)
        if m:
            found.setdefault(m.group(1), body)
    return found


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_rows(body: str) -> list[list[str]]:
    """The cells of each body row of the tables of a section (not the head row and not the rule row)."""
    rows = []
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|") and not re.match(r"^\|[-| ]+\|$", line):
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not re.match(r"^\|[-| ]+\|$", nxt):
                rows.append(cells(line))
    return rows


def count_cell(tests: list[tuple[bool, bool, bool]]) -> str:
    if not tests:
        return "0"
    w, lx, m = (sum(t[i] for t in tests) for i in range(3))
    return f"{len(tests)} ({w} / {lx} / {m})"


def check_short_form(body: str, counted: dict[str, tuple[bool, bool, bool]], parity: dict[str, list[str]]) -> list[str]:
    m = re.search(r"^Short form:(.*?)(?:\n\n|\Z)", body, flags=re.MULTILINE | re.DOTALL)
    if not m:
        return ["16.7 Short form: no line that starts with 'Short form:'"]
    line = " ".join(m.group(1).split())
    windows_only: dict[str, list[str]] = {"counterpart": [], "no counterpart until phase 7": [], "not applicable": []}
    for tid, runs in counted.items():
        if runs[0] and not runs[1]:
            linux = parity[tid][1]
            kind = next((k for k in ("no counterpart until phase 7", "counterpart", "not applicable") if linux.startswith(k)), None)
            if kind is None:
                return [f"16.7 Short form: the Linux cell of {tid} starts with no word that the Short form counts"]
            windows_only[kind].append(linux)

    def reasons(linux_cells: list[str]) -> list[str]:
        return sorted({r for c in linux_cells for r in re.findall(r"\(([a-z])\)", c)})

    expect = [
        (r"Windows runs (\d+) tests?, Linux (\d+) and macOS (\d+)", [str(sum(r[i] for r in counted.values())) for i in range(3)]),
        (r"(\d+) Windows hardware tests? (?:has|have) a counterpart", [str(len(windows_only["counterpart"]))]),
        (r"(\d+) tests? (?:has|have) no counterpart there until phase 7 \(reasons? ([a-z, ]+)\)",
         [str(len(windows_only["no counterpart until phase 7"])), ", ".join(reasons(windows_only["no counterpart until phase 7"]))]),
        (r"(\d+) tests? (?:is|are) not applicable there \(reasons? ([a-z, ]+)\)",
         [str(len(windows_only["not applicable"])), ", ".join(reasons(windows_only["not applicable"]))]),
    ]
    errors = []
    for pattern, want in expect:
        found = re.search(pattern, line)
        if not found:
            errors.append(f"16.7 Short form: no phrase that matches {pattern!r}")
            continue
        got = list(found.groups())
        if "reasons?" in pattern:  # "a, b and c" and "a, b, c" give the same letters
            got[-1] = ", ".join(sorted(re.findall(r"\b[a-z]\b", got[-1])))
        if got != want:
            errors.append(f"16.7 Short form: {found.group(0)!r} gives {got}; the rows give {want}")
    unix_only = sorted((t for t, r in counted.items() if r[1] and not r[0]), key=lambda t: int(t[6:]))
    found = re.search(r"(\d+) tests?, ([^.]*?), runs? on Linux and macOS only", line)
    if not found:
        errors.append("16.7 Short form: no phrase '<n> test(s), <IDs>, run(s) on Linux and macOS only'")
    else:
        got = [found.group(1), *re.findall(r"T-CAP-\d+", found.group(2))]
        if got != [str(len(unix_only)), *unix_only]:
            errors.append(f"16.7 Short form: {found.group(0)!r}; the rows give {len(unix_only)} test(s): {unix_only}")
    return errors


def check(text: str) -> list[str]:
    """Each error of the rules of the module docstring, for the text of the spec."""
    found = sections(text)
    missing = [s for s in SECTIONS if s not in found]
    if missing:
        return [f"{s}: no section with this heading number" for s in missing]

    tests: dict[str, tuple[str, str]] = {}
    for sec in TEST_LISTS:
        for row in table_rows(found[sec]):
            if re.fullmatch(ID, row[0]):
                tests.setdefault(row[0], (row[1], row[2]))
    parity = {row[0]: row[1:4] for row in table_rows(found["16.7"]) if re.fullmatch(ID, row[0])}

    errors = [f"{t} has a row in a test list and no row in 16.7" for t in tests if t not in parity]
    errors += [f"{t} has a row in 16.7 and no row in a test list" for t in parity if t not in tests]

    runs = {t: tuple(c.startswith("runs") for c in cs) for t, cs in parity.items()}
    counted = {t: r for t, r in runs.items() if any(r) and t in tests}

    table = table_rows(found["16.6"])
    head = cells(next(line for line in found["16.6"].splitlines() if line.startswith("| Step |")))
    kinds = head[1:-1]
    by_cell: dict[tuple[str, str], list[tuple[bool, bool, bool]]] = {}
    steps = [row[0] for row in table if row[0] != "All"]
    for t, r in counted.items():
        step, kind = tests[t]
        if kind not in kinds or step not in steps:
            errors.append(f"16.6: {t} has step {step!r} and kind {kind!r}; the table has no such row or column")
            continue
        for key in ((step, kind), (step, "Total"), ("All", kind), ("All", "Total")):
            by_cell.setdefault(key, []).append(r)
    for row in table:
        for kind, cell in zip(head[1:], row[1:], strict=True):
            want = count_cell(by_cell.get((row[0], kind), []))
            if cell != want:
                what = "Total" if kind == "Total" else f"kind {kind}"
                errors.append(f"16.6 step {row[0]}, {what}: the cell is {cell!r}; the rows give {want!r}")

    errors += check_short_form(found["16.7"], counted, parity)

    for row in table_rows(found["16.5"]):
        text_of_row = " | ".join(row[1:])
        named = set(re.findall(ID, text_of_row))
        for a, b in re.findall(rf"{ID} to {ID}", text_of_row):
            named.update(str(n) for n in range(int(a), int(b) + 1))
        for n in sorted({int(n) for n in named}):
            tid = f"T-CAP-{n:02d}"
            if not any(runs.get(tid, ())):
                errors.append(f"16.5 {row[0]} names {tid}, which runs on no system in 16.7")
    return errors


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0]) if args else SPEC
    errors = check(path.read_text(encoding="utf-8"))
    for error in errors:
        print(error)
    if not errors:
        print(f"spec counts: {path.name} passes")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
