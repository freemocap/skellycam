"""The test lists, the parity table, the counts and the decision rows of windows-capture.md agree (ADR-F6Y6)."""

from __future__ import annotations

from pathlib import Path

import check_spec_counts as csc
import pytest

REPO_ROOT = Path(csc.__file__).resolve().parents[1]

ROW_HEAD = "| ID | Step | Kind | What it does | Pass criterion |\n|---|---|---|---|---|\n"

GOOD = f"""# Spec

## 16. Tests

### 16.2 Test list

{ROW_HEAD}| T-CAP-01 | 3a | fake | a | b |
| T-CAP-02 | 3a | hardware | a | b |
| T-CAP-03 | 3a | fake | a | b |

### 16.5 Decision to tests

| Decision | Tests |
|---|---|
| D1 | T-CAP-01, T-CAP-02 |
| D2 | T-CAP-04 to T-CAP-05; T-REQ-03 |
| D3 | no test |

### 16.6 Counts

| Step | fake | child | unit | hardware | Total |
|---|---|---|---|---|---|
| 3a | 2 (2 / 1 / 1) | 0 | 0 | 1 (1 / 0 / 0) | 3 (3 / 1 / 1) |
| 3b | 1 (0 / 1 / 1) | 1 (1 / 1 / 1) | 0 | 0 | 2 (1 / 2 / 2) |
| 3c | 0 | 0 | 1 (1 / 0 / 0) | 0 | 1 (1 / 0 / 0) |
| All | 3 (2 / 2 / 2) | 1 (1 / 1 / 1) | 1 (1 / 0 / 0) | 1 (1 / 0 / 0) | 6 (5 / 3 / 3) |

### 16.7 Parity of the systems [U22]

| ID | Windows | Linux | macOS |
|---|---|---|---|
| T-CAP-01 | runs | runs | runs |
| T-CAP-02 | runs | counterpart certify `x` | counterpart certify `x` |
| T-CAP-03 | retired (16.8) | retired (16.8) | retired (16.8) |
| T-CAP-04 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-05 | runs (case 1) | not applicable (c) | not applicable (c) |
| T-CAP-06 | not applicable: x | runs | runs |
| T-CAP-07 | runs | runs | runs |

Short form: Windows runs 5 tests, Linux 3 and macOS 3 (16.6). 1 Windows hardware test has a counterpart
on Linux and macOS. 1 test has no counterpart there until phase 7 (reason a), and 1 test
is not applicable there (reason c). 1 test, T-CAP-06, runs on Linux and macOS only.

### 16.8 Tests of step 3c

{ROW_HEAD}| T-CAP-04 | 3c | unit | a | b |

## 21. Exclusive access

### 21.10 Test list

{ROW_HEAD}| T-CAP-05 | 3a | fake | a | b |

## 22. Step 3b

### 22.3 Test list of the encode at capture

{ROW_HEAD}| T-CAP-01 | 3b | child | the first row counts, not this one | b |
| T-CAP-06 | 3b | fake | a | b |

### 22.7 The Quick Sync check

{ROW_HEAD}| T-CAP-07 | 3b | child | a | b |
"""


def changed(old: str, new: str) -> str:
    assert GOOD.count(old) == 1, old
    return GOOD.replace(old, new)


def test_the_fixture_passes() -> None:
    assert csc.check(GOOD) == []


def test_a_test_row_with_no_parity_row_fails() -> None:
    errors = csc.check(changed("| T-CAP-05 | runs (case 1) | not applicable (c) | not applicable (c) |\n", ""))
    assert any("T-CAP-05" in e and "no row in 16.7" in e for e in errors), errors


def test_a_parity_row_with_no_test_row_fails() -> None:
    errors = csc.check(changed("| T-CAP-07 | runs | runs | runs |\n", "| T-CAP-07 | runs | runs | runs |\n| T-CAP-09 | runs | runs | runs |\n"))
    assert any("T-CAP-09" in e and "no row in a test list" in e for e in errors), errors


def test_a_wrong_count_cell_fails() -> None:
    errors = csc.check(changed("| 3a | 2 (2 / 1 / 1) |", "| 3a | 2 (2 / 2 / 2) |"))
    assert errors == ["16.6 step 3a, kind fake: the cell is '2 (2 / 2 / 2)'; the rows give '2 (2 / 1 / 1)'"]


def test_a_test_whose_kind_has_no_column_fails() -> None:
    errors = csc.check(changed("| T-CAP-07 | 3b | child |", "| T-CAP-07 | 3b | process |"))
    assert any("T-CAP-07" in e and "process" in e for e in errors), errors


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Windows runs 5 tests", "Windows runs 6 tests"),
        ("Linux 3 and", "Linux 4 and"),
        ("1 Windows hardware test has", "2 Windows hardware tests have"),
        ("1 test has no counterpart", "2 tests have no counterpart"),
        ("(reason a)", "(reasons a, b)"),
        ("1 test\nis not applicable", "3 tests\nare not applicable"),
        ("1 test, T-CAP-06, runs", "1 test, T-CAP-07, runs"),
    ],
)
def test_a_wrong_short_form_number_fails(old: str, new: str) -> None:
    errors = csc.check(changed(old, new))
    assert errors, new
    assert all(e.startswith("16.7 Short form") for e in errors), errors


def test_a_decision_row_that_names_a_test_that_runs_on_no_system_fails() -> None:
    errors = csc.check(changed("| D3 | no test |", "| D3 | T-CAP-01 to T-CAP-03 |"))
    assert errors == ["16.5 D3 names T-CAP-03, which runs on no system in 16.7"]


def test_a_missing_section_fails() -> None:
    errors = csc.check(GOOD.replace("### 16.7 Parity of the systems [U22]", "### 16.70 Other"))
    assert any("16.7" in e and "no section" in e for e in errors), errors


def test_main_reads_the_file_and_gives_the_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = tmp_path / "good.md"
    good.write_text(GOOD, encoding="utf-8")
    bad = tmp_path / "bad.md"
    bad.write_text(changed("Linux 3 and", "Linux 4 and"), encoding="utf-8")
    assert csc.main([str(good)]) == 0
    assert csc.main([str(bad)]) == 1
    assert "Short form" in capsys.readouterr().out


def test_the_windows_capture_spec_passes() -> None:
    assert csc.check((REPO_ROOT / "specs" / "windows-capture.md").read_text(encoding="utf-8")) == []
