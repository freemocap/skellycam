"""`tools/select_tests.py` gives the commands of the "When to run" table of AGENTS.md.

The drift check reads the table. Each row of the table must have a row of `ROWS` in the same order, with
the same code spans in the first column and the same commands in the second column. A sample file of each
row must give each command of that row. Edit the table and the tool together.
It compares the row order, the code spans of column 1, the `uv run pytest`, `npm run` and `npx` commands and
the quick set. It does not compare the prose.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
import select_tests as st

AGENTS = Path(__file__).resolve().parents[2] / "AGENTS.md"
PYPROJECT = '[tool.pytest.ini_options]\nmarkers = ["pace: x", "ring_slow: x", "camera_hardware: x"]\n'


def section() -> str:
    return AGENTS.read_text(encoding="utf-8").split("### When to run", 1)[1].split("\n### ", 1)[0]


def table() -> list[tuple[str, str]]:
    lines = [line for line in section().splitlines() if line.startswith("|")][2:]  # no header, no separator
    return [tuple(cell.strip() for cell in line.strip().strip("|").split("|")) for line in lines]


def table_commands(cell: str) -> set[str]:
    spans = {s for s in re.findall(r"`([^`]+)`", cell) if s.startswith(("uv run pytest", "npm run", "npx "))}
    return spans | (set(st.QUICK) if "quick set" in cell else set())


def sample(pattern: str) -> str:
    return pattern.replace("**", "x.py").replace("*", "x") + ("x.md" if pattern.endswith("/") else "")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    tests = tmp_path / "skellycam/tests/x"
    tests.mkdir(parents=True)
    (tests / "test_sample.py").write_text("from skellycam.core import (\n    other,\n    sample,\n)\n", encoding="utf-8")
    (tests / "test_slow.py").write_text("import pytest\npytestmark = [pytest.mark.ring_slow]\n", encoding="utf-8")
    (tests / "test_other.py").write_text("import skellycam.api.other\n", encoding="utf-8")
    return tmp_path


def commands(paths: list[str], root: Path) -> list[str]:
    return [r["command"] for r in st.select(paths, root)]


def test_the_quick_set_is_the_quick_set_of_agents_md() -> None:
    found = re.search(r"The quick set is\s*`([^`]+)`", AGENTS.read_text(encoding="utf-8"))
    assert found and found[1] == st.QUICK_DEFINITION, "The quick set of AGENTS.md and tools/select_tests.py differ."
    for command in st.QUICK:
        assert f"`{command}`" in section(), f"AGENTS.md does not give the phase {command!r}."


def test_the_quick_set_leaves_out_certify_slow() -> None:
    """specs/certify.md 9.3.1 rule 15.4: the console tests of certify are not in the quick set, and a change to
    their test file needs the exclusive test lock."""
    assert "certify_slow" in st.slow_markers(AGENTS.parent)


def test_a_docs_or_test_file_in_a_mixed_change_follows_the_sentence_of_agents_md(root: Path) -> None:
    assert st.MIXED in " ".join(section().split()), "The sentence MIXED is not under the table. Edit both together."
    rows = {r["command"]: r["row"] for r in st.select(["skellycam/tests/x/test_slow.py", "kit.toml"], root)}
    assert rows["uv run pytest skellycam/tests/x/test_slow.py"] == "Only test files"
    for docs in ("decisions/x.md", "specs/x.md", "tools/x.py", "AGENTS.md", "skellycam-docs/x.mdx"):
        rows = {r["command"]: r["row"] for r in st.select([docs, ".github/workflows/x.yml"], root)}
        assert rows.get(st.DOCS) == st.ROWS[0][0], f"{docs} in a mixed change does not add the command of the first row."
        assert rows[st.QUICK[0]] == rows[st.QUICK[1]] == "Each other file"
        assert len(st.select([docs, "skellycam-ui/x.tsx"], root)) == len(st.UI) + 1, f"{docs} gives the quick set."


def test_rows_agree_with_the_table(root: Path) -> None:
    rows = table()
    assert len(rows) == len(st.ROWS), f"The table has {len(rows)} rows and ROWS has {len(st.ROWS)}. Edit both."
    for (first, second), (name, patterns, _, _, tool_commands) in zip(rows, st.ROWS, strict=True):
        spans = set(re.findall(r"`([^`]+)`", first))
        assert spans == set(patterns), f"Row {first!r}: the table has {sorted(spans)}, ROWS has {sorted(patterns)}."
        assert table_commands(second) == set(tool_commands), (
            f"Row {first!r}: the table has {sorted(table_commands(second))}, ROWS has {sorted(tool_commands)}.")
        samples = [sample(p) for p in patterns] or [
            {"Only test files": "skellycam/tests/x/test_sample.py", "Python product code": "skellycam/core/sample.py"}[name]]
        for path in samples:
            result = st.select([path], root)
            assert name in {r["row"] for r in result}, f"Row {first!r}: the sample {path} does not match the row."
            for command in tool_commands:
                head = command.split("<")[0]
                assert any(r["command"].startswith(head) for r in result), (
                    f"Row {first!r}: the sample {path} does not give {command!r}.")


def test_docs_only(root: Path) -> None:
    paths = ["AGENTS.md", "decisions/entries/X.md", "specs/certify.md", "skellycam-docs/docs/a.mdx", "tools/x.py"]
    assert commands(paths, root) == [st.DOCS]


def test_ui_only(root: Path) -> None:
    assert commands(["skellycam-ui/src/App.tsx"], root) == [*st.UI, st.TOOLS]


def test_core_product_file(root: Path) -> None:
    assert commands(["skellycam/core/sample.py"], root) == [
        *st.UI_SUITES, *st.QUICK, "uv run pytest skellycam/tests/x/test_sample.py"]


def test_a_test_file_with_a_timed_marker_needs_the_lock(root: Path) -> None:
    result = st.select(["skellycam/tests/x/test_slow.py", "skellycam/tests/x/test_other.py"], root)
    assert result[0]["command"] == "uv run pytest skellycam/tests/x/test_other.py skellycam/tests/x/test_slow.py"
    assert "exclusive test lock (markers ring_slow)" in result[0]["note"]
    assert "exclusive" not in st.select(["skellycam/tests/x/test_other.py"], root)[0]["note"]


def test_conftest(root: Path) -> None:
    assert commands(["skellycam/tests/conftest.py"], root) == st.QUICK
    assert commands(["tools/tests/conftest.py"], root) == [st.DOCS]


def test_pyproject(root: Path) -> None:
    assert commands(["pyproject.toml"], root) == [*st.UI_SUITES, *st.QUICK]


def test_workflow(root: Path) -> None:
    assert commands([".github/workflows/test.yml"], root) == st.QUICK


def test_ui_and_decision_entry_give_the_docs_command_and_no_quick_set(root: Path) -> None:
    result = st.select(["skellycam-ui/src/App.tsx", "decisions/entries/X.md"], root)
    assert [r["command"] for r in result] == [st.DOCS, *st.UI]
    assert not set(st.QUICK) & {r["command"] for r in result}


def test_a_tool_and_a_test_file_run_the_test_file_with_no_marker_filter(root: Path) -> None:
    result = st.select(["tools/check_links.py", "skellycam/tests/x/test_slow.py"], root)
    assert [r["command"] for r in result] == [st.DOCS, "uv run pytest skellycam/tests/x/test_slow.py"]
    assert "exclusive test lock" in result[1]["note"]


def test_dotted_import_and_package_root(root: Path) -> None:
    assert commands(["skellycam/api/other.py"], root)[-1] == "uv run pytest skellycam/tests/x/test_other.py"
    assert st.importers(["skellycam/__init__.py"], root) == []


def test_main_prints_one_line_for_each_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert st.main([".github/workflows/test.yml"]) == 0
    assert capsys.readouterr().out == (f"{st.QUICK[0]}    # Each other file; phase 1; needs the exclusive test lock\n"
                                       f"{st.QUICK[1]}    # Each other file; phase 2; needs the exclusive test lock\n")


def test_the_marker_alone_needs_the_exclusive_test_lock() -> None:
    assert "alone" in st.slow_markers(AGENTS.parent)


def test_the_two_phases_of_each_run_are_its_whole_set_with_no_overlap() -> None:
    """ADR-QEB4: phase 1 and phase 2 of the quick set select the quick set, and those of the full run select each
    test. Each test is in one phase only, and phase 2 holds each test with a phase-2 marker: no phase 1 can select a
    `camera_hardware` or `recorder_bench` test. Phase 1 runs on 4 workers and phase 2 in one process. The check runs
    each expression on each set of the markers of pyproject.toml."""
    from _pytest.mark.expression import Expression

    lines = [line for line in section().splitlines() if line.startswith("- Phase ")]
    assert [line.split(": ", 1)[1].strip("`") for line in lines if "quick set" in line] == st.QUICK
    found = {(run, phase): Expression.compile(expression) for phase, run, expression in
             (re.fullmatch(r'- Phase ([12]) of the (quick set|full run): `uv run pytest[^`]*-m "([^"]+)"`', line).groups()
              for line in lines)}
    assert sorted(found) == [("full run", "1"), ("full run", "2"), ("quick set", "1"), ("quick set", "2")]
    for line in lines:
        if line.startswith("- Phase 1 "):
            assert " -n 4 " in line, line
        else:
            for flag in (" -n", "--numprocesses", "--dist", " -d "):
                assert flag not in line, f"phase 2 runs in one process: {line}"
    quick = Expression.compile(st.QUICK_SET)
    pyproject = tomllib.loads((AGENTS.parent / "pyproject.toml").read_text(encoding="utf-8"))
    names = [m.split(":")[0].strip() for m in pyproject["tool"]["pytest"]["ini_options"]["markers"]]
    for bits in range(2 ** len(names)):
        marks = {name for index, name in enumerate(names) if bits >> index & 1}
        has = lambda name, **_: name in marks  # noqa: E731
        for run, whole in (("quick set", quick.evaluate(has)), ("full run", True)):
            one, two = (found[run, phase].evaluate(has) for phase in "12")
            assert (one or two) == whole and not (one and two), (run, sorted(marks), one, two)
        phase_2 = bool(marks & {"pace", "capture_timing", "capture_local", "camera_hardware", "recorder_bench", "alone"})
        assert found["full run", "2"].evaluate(has) == phase_2
        if marks & {"camera_hardware", "recorder_bench"}:
            assert not found["quick set", "1"].evaluate(has) and not found["full run", "1"].evaluate(has), marks
