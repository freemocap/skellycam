"""The crash record of a certify run (fifth grilling, "Crash, both levels"): the running check outlives a crash of the app.

While a check runs, `<base data folder>/certify/running-check.json` holds `{"level", "pair", "created_utc", "message"}`:
the run's level, its EP and GPU (None: the start check), its start, and the newest progress message (each is the
complete state; its `step` names the running check). It is replaced at each new message and removed when the run ends
in any ordinary way. A file found at launch, or left by a certify child that died, becomes the module report of an
interrupted run (report format 2.5): the running check `fail` with `crashed`, each finished check with its result (the
progress holds no reasons: a `fail` or `not-run` gets `reason-lost`), each other check `not-run` with `interrupted`. The
crashed check has the exit code of the certify child in `facts.exit_code` when it is known (format 1.13.0, 5.9). It
joins the app's hand-in list. The app does its own work after the crash (`CertifyApp.on_crash`; freemocap: at level
quick a crashed check of an EP on a GPU is stored as skellytracker's failed quick check of that pair, so Auto never
chooses it; at level full only a crashed probe or video check is). A start check that crashed, in any package's part,
is a finished start check: it is recorded in `start-check.json` for this platform, so it is not asked for again on this
platform (ADR-KW7P). Nothing runs again by itself.
"""
import json
import logging
import time
import uuid
from pathlib import Path

from .app import certify_folder, current
from .report_file import SCHEMA
from .report_store import read_json, reports_dir, write_json

logger = logging.getLogger(__name__)

REASON_LOST = "reason-lost"


def path() -> Path:
    return certify_folder() / "running-check.json"


def write(record: dict) -> None:
    try:
        write_json(path(), record)
    except OSError:  # an unwritable data folder must not stop the check; only the crash record is lost
        logger.warning("The crash record of the running check could not be written", exc_info=True)


def remove() -> None:
    """Remove the record of an ended run. Another program (backup, sync, indexing, antivirus) can hold the file open for
    a moment, so it tries again for about 1 s; then it writes `{"ended": true}` into the file in place, which `read()`
    ignores, so the next start does not record the ended run as interrupted. The callers run off the event loop (the
    server's refresh thread, the shutdown and the start-up)."""
    for delay in (0.1, 0.2, 0.3, 0.4, None):
        try:
            path().unlink(missing_ok=True)
            return
        except OSError:
            if delay is None:
                break
            time.sleep(delay)
    try:
        path().write_text(json.dumps({"ended": True}), encoding="utf-8")  # in place: a held file may still take a write
        logger.warning("The crash record of the ended check could not be removed; it is marked as ended")
    except OSError:
        logger.warning("The crash record of the ended check could not be removed", exc_info=True)


def read() -> dict | None:
    """The record of a run that did not end, or None (no file, or a file that `remove()` marked as ended)."""
    record = read_json(path())
    return record if isinstance(record, dict) and not record.get("ended") else None


def interrupted_report(record: dict, exit_code: int | None = None) -> tuple[dict | None, str | None]:
    """The module report of the interrupted run (None when no check was listed yet), and the crashed check's name."""
    app = current()
    message = record.get("message") if isinstance(record.get("message"), dict) else {}
    rows = [row for row in message.get("checks") or () if isinstance(row, dict) and isinstance(row.get("name"), str)]
    step = message.get("step") if message.get("state") == "running" and isinstance(message.get("step"), dict) else {}
    crashed = next((row["name"] for row in rows if row["name"] == step.get("name") and row.get("result") is None), None)
    if not rows:
        return None, crashed
    checks = []
    for row in rows:
        if row.get("result") is not None:
            checks.append({"name": row["name"], "result": row["result"],
                           "reason": REASON_LOST if row["result"] in ("fail", "not-run") else None})
        elif row["name"] == crashed:
            checks.append({"name": crashed, "result": "fail", "reason": "crashed",
                           **({"facts": {"exit_code": exit_code}} if exit_code is not None else {})})  # format 1.13.0, 5.9
        else:
            checks.append({"name": row["name"], "result": "not-run", "reason": "interrupted"})
    name = message.get("package") or app.name
    media = app.interrupted_media(checks) if name == app.name else []
    details = None
    if name == app.name:
        package, reasons, details = app.own_identity(record.get("level") == "full")
    else:  # the package's own commit and tree state are not in its progress
        package, reasons = ({"name": name, "version": app.versions().get(name), "commit": None, "tree_modified": None},
                            ["no-commit", "modified-tree"])
    return {"schema": SCHEMA, "id": str(uuid.uuid4()), "package": package, "kind": record.get("level"),
            "created_utc": record.get("created_utc"), "host": app.host_block(), "checks": checks,
            **({"test_media": media} if media else {}), **({"details": details} if details else {}), "evidence": {"valid": False, "reasons": [*reasons, "interrupted"]}}, crashed


def recover(record: dict, exit_code: int | None = None) -> str | None:
    """Keep the interrupted run's report, give the crash to the app (`on_crash`), and return the crashed package. It
    never raises: a crash record must not stop the app."""
    try:
        report, crashed = interrupted_report(record, exit_code)
        if report is not None:
            write_json(reports_dir() / f"{report['id']}.json", report)
        on_crash = current().on_crash
        if on_crash is not None:
            on_crash(record, crashed)
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        if record.get("level") == "quick" and record.get("pair") is None:  # the start check: a crash counts as finished
            from .start_check import record_finished
            record_finished([(message.get("package"), "fail", "crashed")])
    except Exception:  # noqa: BLE001
        logger.exception("The crash record of a certify run could not be kept")
    message = record.get("message")
    return message.get("package") if isinstance(message, dict) else None
