"""The app's hand-in list: its module reports and their hand-in states (the shapes of skellytracker's
`pending_reports`, `read_report` and `mark_reports`), and the result of a module report.

`keep_report()` keeps each module report with a `pass` or `fail` check in `<data folder>/certify/reports/<id>.json`,
unchanged, and its hand-in state in `<data folder>/certify/hand-in.json`. A new quick report deletes each older report of
a pass that it repeats, when the person did not hand that report in. The app's own reports are kept here, and the
reports of a package that has no store of its own (skellycam's).
"""
import json
import logging
import os
import re
import threading
import uuid
from pathlib import Path

from .app import certify_folder, current

logger = logging.getLogger(__name__)

SCHEMA_PREFIX = "skellycertify.report/1."
REPORT_STATES = ("pending", "opened", "covered")  # as skellytracker's: `opened` = issue form opened, `covered` = an issue holds it
REPORT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")  # a safe file name only; ids are v4 UUIDs, never parsed


def keep_report(report: dict) -> bool:
    """Keep a module report with a `pass` or `fail` check in the app's hand-in list, unchanged; a report with no `id`
    gets a new file name. True when the report is kept."""
    if not any(isinstance(row, dict) and row.get("result") in ("pass", "fail") for row in report.get("checks") or ()):
        return False
    try:
        write_json(reports_dir() / f"{report.get('id') or uuid.uuid4()}.json", report)
        _prune_reports()
    except OSError:  # a data folder that cannot be written is the `data-folder` check's result, not a crash
        logger.warning("The certify report of %s could not be kept", (report.get("package") or {}).get("name"),
                       exc_info=True)
        return False
    return True


# - The hand-in list (the shapes of skellytracker's `pending_reports`, `read_report` and `mark_reports`) -

# shortcut: a lock in this process only, while the start check's child prunes and the server may mark at once. Upgrade
# to a file lock if that race ever matters (only an older pass that a newer pass repeats can be pruned then).
_store_lock = threading.Lock()


def reports_dir() -> Path:
    return certify_folder() / "reports"


def _marks_path() -> Path:
    return reports_dir().parent / "hand-in.json"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _marks() -> dict:
    marks = read_json(_marks_path())
    return marks if isinstance(marks, dict) else {}


def pending_reports(include_handed_in: bool = False) -> list[dict]:
    """The app's reports that the person did not hand in, the oldest first; with `include_handed_in`, each report in
    each state. Each row is `{"report_id", "package", "kind", "created_utc", "has_failure", "evidence_valid", "state",
    "reference"}`; `package` is the report's own (a crash record keeps skellytracker's interrupted run here too)."""
    marks, rows = _marks(), []
    for path in sorted(reports_dir().glob("*.json")):
        report = read_json(path)
        if not isinstance(report, dict) or not str(report.get("schema")).startswith(SCHEMA_PREFIX) or not REPORT_ID.match(path.stem):
            continue
        results = {check.get("result") for check in report.get("checks", ()) if isinstance(check, dict)}
        if not results & {"pass", "fail"}:
            continue
        mark = marks.get(path.stem) if isinstance(marks.get(path.stem), dict) else {}
        state = mark.get("state") if mark.get("state") in REPORT_STATES else "pending"
        if state == "pending" or include_handed_in:
            rows.append({"report_id": path.stem, "package": str((report.get("package") or {}).get("name") or current().name),
                         "kind": report.get("kind"), "created_utc": report.get("created_utc"),
                         "has_failure": "fail" in results, "evidence_valid": bool((report.get("evidence") or {}).get("valid")),
                         "state": state, "reference": mark.get("reference") if state != "pending" else None})
    return sorted(rows, key=lambda row: (row["created_utc"] or "", row["report_id"]))


def read_report(report_id: str) -> dict:
    """The module report of a row of `pending_reports()`, unchanged. An id that is not a report here raises `ValueError`."""
    report = read_json(reports_dir() / f"{report_id}.json") if REPORT_ID.match(str(report_id)) else None
    if not isinstance(report, dict) or not str(report.get("schema")).startswith(SCHEMA_PREFIX):
        raise ValueError(f"{report_id!r} is not a report of this host")
    return report


def mark_reports(report_ids, state: str, *, reference: str | None = None) -> None:
    """Set the hand-in state: `covered` (an issue holds them, `reference` its address), `opened` (the person saved the
    file and opened the issue form) or `pending` ("Not sent": back in the list, no reference). An unknown state, an id
    that is not a report here, or a reference with `pending` raises `ValueError` and changes nothing."""
    if isinstance(report_ids, str):
        raise ValueError("report_ids is a list of report ids")
    if state not in REPORT_STATES:
        raise ValueError(f"the state must be one of {', '.join(REPORT_STATES)}, not {state!r}")
    if state == "pending" and reference is not None:
        raise ValueError("a pending report has no reference")
    ids = list(dict.fromkeys(report_ids))
    for report_id in ids:
        read_report(report_id)
    with _store_lock:
        marks = _marks()
        for report_id in ids:
            if state == "pending":
                marks.pop(report_id, None)
            else:
                marks[report_id] = {"state": state, "reference": reference}
        write_json(_marks_path(), marks)


def _prune_reports() -> None:
    """Delete each older quick report of a pass whose passed checks newer passes repeat (as skellytracker's). A report
    stays when it has a failed check, when the person handed it in, or when it is not of the level `quick`."""
    with _store_lock:
        marks, found = _marks(), []
        for path in reports_dir().glob("*.json"):
            report = read_json(path)
            if not isinstance(report, dict) or not str(report.get("schema")).startswith(SCHEMA_PREFIX) \
                    or path.stem in marks or report.get("kind") != "quick":
                continue
            checks = [check for check in report.get("checks", ()) if isinstance(check, dict)]
            passed = {check.get("name") for check in checks if check.get("result") == "pass"}
            if passed and not any(check.get("result") == "fail" for check in checks):
                found.append((str(report.get("created_utc") or ""), path.stem, path, passed))
        newer: set = set()
        for _, _, path, passed in sorted(found, key=lambda item: item[:2], reverse=True):
            if passed <= newer:
                try:
                    path.unlink()
                except OSError:
                    pass
            newer |= passed


def module_result(report: dict) -> tuple[str, str | None]:
    """A module report's result by the section rule (any fail, else any pass, else record-only, else not-run); a
    cancelled run is `not-run`. The reason is the first failed check's name, or the reason code of a run that did not run."""
    reasons = (report.get("evidence") or {}).get("reasons") or []
    if "cancelled" in reasons or not report.get("checks"):
        return "not-run", "cancelled" if "cancelled" in reasons else "no-check"
    for result in ("fail", "pass", "record-only", "not-run"):
        row = next((row for row in report.get("checks", ()) if row.get("result") == result), None)
        if row is not None:
            return result, row.get("name") if result == "fail" else row.get("reason") if result == "not-run" else None
    return "not-run", None  # rows with no result: not a report of this format
