"""The template file `certify-templates.toml` (failure-text.md of skellyspecs) against `skellycam/REASON_CODES.md` and
`specs/certify-checks.yaml`. No camera, no network, and no import of skellyspecs.

The CI job "Certify templates" of `.github/workflows/doc-checks.yml` runs the checker of skellyspecs on the file. That
checker checks the form and the text rules. These tests check that the file agrees with the files of this repository.
"""

import re
import tomllib
from pathlib import Path

from skellycam.tests.certify.report_rules import NOTE_MARK, reason_tables

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = REPO / "certify-templates.toml"
CHECK_LIST = REPO / "specs" / "certify-checks.yaml"
LIST, NOTICES = "Codes of skellycam", "Notice codes"
NOTICE_PREFIX = "Camera <name>: "
# The class name of an exception is not one fixed code, so it has no entry.
NO_ENTRY = {"<ExceptionClass>"}
# The cells of "Text for the person" that break a text rule of the checker (a banned word). The template file has
# a new text for each. The value is the cell as it is now. When the cell changes to the text of the template file,
# the test passes with no use of this table.
CELLS_THAT_BREAK_A_RULE: dict = {}  # the texts of REASON_CODES.md and the templates are the same


def templates() -> dict:
    with TEMPLATES.open("rb") as fh:
        return tomllib.load(fh)


def table_texts(heading: str) -> dict[str, str]:
    _, header, rows = next(t for t in reason_tables() if t[0] == heading)
    column = header.index("Text for the person")
    return {cells[0].strip("`"): cells[column] for cells in rows}


def check_names() -> list[str]:
    text = CHECK_LIST.read_text(encoding="utf-8")
    return [match.strip().strip("\"'") for match in re.findall(r"^  - name: (.+)$", text, re.MULTILINE)]


def test_the_file_has_the_format_and_the_package():
    data = templates()
    assert data["format"] == "skellycertify.templates/1.0.0-alpha.2"
    assert data["package"] == "skellycam"
    assert {"USB controller", "CPU JPEG encode", "Quick Sync JPEG encode"} <= set(data["names"])


def test_each_code_of_reason_codes_md_has_an_entry():
    """Each code of "Codes of skellycam" and of "Notice codes" has an entry, except `<ExceptionClass>`. A notice code
    has the result `notice`."""
    entries = templates()["codes"]
    codes = (set(table_texts(LIST)) | set(table_texts(NOTICES))) - NO_ENTRY
    assert codes
    missing = sorted(codes - set(entries))
    assert not missing, missing
    for code in table_texts(NOTICES):
        assert "notice" in entries[code]["results"], code


def test_each_text_is_the_text_for_the_person():
    """`text` is the cell "Text for the person" of "Codes of skellycam", and `team_note = true` is the mark. A code
    that only "Notice codes" has gets the cell with no "Camera <name>: " at the start."""
    entries = templates()["codes"]
    reasons, notices = table_texts(LIST), table_texts(NOTICES)
    wrong = {}
    for code, cell in reasons.items():
        if code in NO_ENTRY:
            continue
        entry = entries[code]
        if cell == NOTE_MARK:
            if entry.get("team_note") is not True or "text" in entry:
                wrong[code] = "team_note"
        elif entry.get("text") != cell and CELLS_THAT_BREAK_A_RULE.get(code) != cell:
            wrong[code] = (entry.get("text"), cell)
    for code, cell in notices.items():
        if code in reasons:
            continue
        assert cell.startswith(NOTICE_PREFIX), code
        if entries[code].get("text") != cell[len(NOTICE_PREFIX):]:
            wrong[code] = (entries[code].get("text"), cell)
    assert not wrong, wrong


def test_each_check_name_has_a_text():
    """Each check name of `specs/certify-checks.yaml`, also a name that is not built, has a text in `checks`."""
    names = check_names()
    assert "detect" in names and "<label>:opens" in names
    missing = [name for name in names if name not in templates()["checks"]]
    assert not missing, missing
