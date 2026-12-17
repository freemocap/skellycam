"""Hand-in of certify report files through the skellycertify relay (ep-certification-integration.md R1 to R5).

The backend sends. A file goes out only after the person viewed it and chose "send": the request names the
reports, the note and the SHA-256 of the file the person saw, and the file is rebuilt and must match. The
accepted bytes go to `<base data folder>/certify/outbox/` before the network call, and only those bytes are ever
sent. A relay error with `retry: true` keeps the file for the next backend start; after the first send and 3
retries failed, or on `retry: false` (413, 422 and the app-bug codes), the issue form is offered instead. A network
failure (no connection, TLS, proxy) offers the issue form at once, and the file still waits for the next start. A 200
marks the reports covered with the issue address and deletes the outbox copy. A report that the builder leaves out of
the file (ADR-4ZPY) is not in the outbox entry, so no answer marks it: it stays pending. When the person accepts a
file (send or issue form), each report left out of it goes in `<base data folder>/certify/left-out.json`, and the
hand-in list without the handed-in reports (`pending_reports` of the state) no longer holds it: the button suffix and
the count do not show it, and it is not left out again at each hand-in. Its file stays in the store (owner,
2026-12-15). A relay that is
switched off (`GET /health` gives `enabled: false`, or the POST answers `relay-off`) is `HandInError("relay-off")`:
the issue form at once, no new outbox copy, and no retry counted.

The hand-in list merges every package's reports: the app's own (`report_store`) and those of each store that the app
gives (freemocap: skellytracker's), which keep the same states. One file may hold modules of several packages, each
unchanged; each mark goes to the store that holds the report. Report ids are opaque v4 UUIDs, unique across the stores.
The relay address, its environment variable and the repository of its issues are app values (`CertifyApp`).
"""

import hashlib
import json
import logging
import os
import re
import threading
from pathlib import Path

import httpx

from . import report_store
from .app import certify_folder, current
from .report_file import ReportFileError, build_shareable_report_file, incomplete, scrub_note

logger = logging.getLogger(__name__)

RELAY_MAX_BYTES = 262_144
MAX_FAILED_ATTEMPTS = 4  # the first send and 3 retries (R1)
TIMEOUT_SECONDS = (5, 30)  # connect, read
ERROR_CODE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
DETAIL_MAX_CHARS = 200
RELAY_OFF_DETAIL = "the relay is off; use the issue form"

_send_lock = threading.Lock()  # one POST at a time: the start-up retry and a send route never race on one entry


class HandInError(Exception):
    """A hand-in request that cannot go ahead: `relay-off`, `file-changed` or `unknown-report`."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def relay_url() -> str:
    """The relay address: the app's environment variable when it is set (also to empty), else the app's address."""
    app = current()
    return os.environ.get(app.relay_url_env_var, app.relay_url).strip().rstrip("/")


def reporting_enabled() -> bool:
    """The reporting switch: a relay address is configured. With none, the app offers no hand-in, no issue form and no
    full benchmark. Configuration only: a relay that is down or switched off does not change it."""
    return bool(relay_url())


def _issue_url() -> re.Pattern:
    return re.compile(rf"^https://github\.com/{re.escape(current().relay_repository)}/issues/([1-9][0-9]{{0,9}})$")


def issue_url_or_none(value: object) -> str | None:
    """`value` when it is the https address of an issue of the relay's repository on github.com, else None."""
    return value if isinstance(value, str) and _issue_url().match(value) else None


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(TIMEOUT_SECONDS[1], connect=TIMEOUT_SECONDS[0])


def outbox_folder() -> Path:
    return certify_folder() / "outbox"


def _stores() -> dict:
    """The packages whose reports this host hands in, each with `pending_reports`, `read_report` and `mark_reports`:
    the app's own store first, then each store that the app gives."""
    app = current()
    return {app.name: report_store, **app.stores()}


def _left_out_path() -> Path:
    return certify_folder() / "left-out.json"


def left_out_ids() -> set[str]:
    """The ids of the reports that an accepted hand-in left out (ADR-4ZPY)."""
    ids = report_store.read_json(_left_out_path())
    return {str(report_id) for report_id in ids} if isinstance(ids, list) else set()


def hand_in_reports(include_handed_in: bool = False) -> list[dict]:
    """Every package's `pending_reports()` rows in one list, each with its `package` (the report's own when the row
    gives it, else its store's), the oldest first. Without `include_handed_in`, a report that an accepted hand-in left
    out is not in the list."""
    left_out = set() if include_handed_in else left_out_ids()
    rows = [{"package": package, **row} for package, store in _stores().items()
            for row in store.pending_reports(include_handed_in=include_handed_in) if row["report_id"] not in left_out]
    return sorted(rows, key=lambda row: (row.get("created_utc") or "", row["report_id"]))


def report_incomplete(report_id: str) -> bool:
    """The report's run did not end, by the rule of the report file's header; false when no store holds it any more."""
    try:
        return incomplete(_store_of(report_id)[1])
    except HandInError:
        return False


def _store_of(report_id: str):
    """(the store that holds this report, the report), or `unknown-report`."""
    for store in _stores().values():
        try:
            return store, store.read_report(report_id)
        except ValueError:
            continue
    raise HandInError("unknown-report", f"{report_id!r} is not a report of this host")


def _mark(report_ids: list[str], state: str, reference: str | None = None) -> None:
    """`mark_reports` of each store for its own reports; an id that no store holds changes nothing."""
    groups: dict = {}
    for report_id in dict.fromkeys(report_ids):
        groups.setdefault(_store_of(report_id)[0], []).append(report_id)
    for store, ids in groups.items():
        store.mark_reports(ids, state, reference=reference)


def report_file_for(report_ids: list[str], note: str | None) -> tuple[str, bytes, list[dict]]:
    """The file name and bytes of the report file that would be sent for these reports and this note, and each report
    left out of it (`report_id`, `code`, `rule`, `detail`; ADR-4ZPY). A left-out report stays pending."""
    modules = []
    for report_id in dict.fromkeys(report_ids):
        module = _store_of(report_id)[1]
        modules.append((str(module.get("created_utc") or ""), report_id, module))
    # The relay finds duplicates by the file's SHA-256: the same reports give the same bytes in any caller order.
    modules.sort(key=lambda row: row[:2])
    name, body, left_out = build_shareable_report_file([row[2] for row in modules], scrub_note(note), current().app_block())
    return name, body, [{"report_id": modules[index][1], "code": error.code, "rule": error.rule, "detail": error.detail}
                        for index, error in left_out]


def _in_file(report_ids: list[str], left_out: list[dict]) -> list[str]:
    """These reports less the ones left out of the file: only these are marked or kept in the outbox."""
    gone = {row["report_id"] for row in left_out}
    return [report_id for report_id in dict.fromkeys(report_ids) if report_id not in gone]


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def _accept(report_ids: list[str], note: str | None, sha256: str) -> tuple[str, bytes, list[str]]:
    """The file the person viewed, rebuilt, and the ids of the reports in it; it is kept as the local record
    (decision 10)."""
    name, body, left_out = report_file_for(report_ids, note)
    if hashlib.sha256(body).hexdigest() != sha256:
        raise HandInError("file-changed", "the report file is not the file that was viewed; view it again")
    if left_out:
        report_store.write_json(_left_out_path(), sorted(left_out_ids() | {row["report_id"] for row in left_out}))
    _write(certify_folder() / name, body)
    return name, body, _in_file(report_ids, left_out)


def _read_entry(sha256: str) -> dict | None:
    try:
        meta = json.loads((outbox_folder() / f"{sha256}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return meta if isinstance(meta, dict) else None


def _drop_entries(report_ids: list[str], keep: str | None = None) -> None:
    """Delete each outbox entry that holds one of these reports, except `keep`: a newer choice replaces it."""
    for path in outbox_folder().glob("*.json"):
        meta = _read_entry(path.stem)
        if path.stem != keep and meta is not None and set(meta.get("report_ids") or ()) & set(report_ids):
            for stale in (path, path.with_suffix(".md")):
                stale.unlink(missing_ok=True)


def outbox_entries() -> list[dict]:
    """Each outbox entry with its retry state, the oldest file name first."""
    entries = []
    for path in outbox_folder().glob("*.json"):
        meta = _read_entry(path.stem)
        if meta is None or not SHA256.match(path.stem) or not path.with_suffix(".md").is_file():
            continue
        error, failed = meta.get("last_error"), int(meta.get("failed_attempts") or 0)
        gave_up = error is not None and (not error.get("retry") or failed >= MAX_FAILED_ATTEMPTS)
        # A network failure (no connection, TLS, proxy) offers the issue form at once; the retry still waits (ADR-5BZG).
        network = error is not None and error.get("error") == "network"
        entries.append({"sha256": path.stem, "file_name": str(meta.get("file_name")),
                        "report_ids": [str(i) for i in meta.get("report_ids") or ()], "failed_attempts": failed,
                        "last_error": error, "retry_pending": not gave_up, "offer_issue_form": gave_up or network})
    return sorted(entries, key=lambda entry: (entry["file_name"], entry["sha256"]))


def _relay_error(response: httpx.Response) -> dict:
    """The relay's `{error, retry, detail}` as plain data; a body that is not that shape is a `bad-response` to retry."""
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict) and isinstance(body.get("retry"), bool) and isinstance(body.get("error"), str) \
            and ERROR_CODE.match(body["error"]):
        detail = body.get("detail")
        return {"status": response.status_code, "error": body["error"], "retry": body["retry"],
                "detail": None if detail is None else str(detail)[:DETAIL_MAX_CHARS]}
    return {"status": response.status_code, "error": "bad-response", "retry": True, "detail": None}


def _switched_off(url: str) -> bool:
    """True only when the relay's `GET /health` answers `enabled: false`. An unreachable relay or an unclear answer
    is not "off": the send goes ahead and a failure counts as today."""
    try:
        body = httpx.get(f"{url}/health", timeout=_timeout(), follow_redirects=False).json()
    except (httpx.HTTPError, ValueError):
        return False
    return isinstance(body, dict) and body.get("enabled") is False


def _accepted(response: httpx.Response) -> dict | None:
    """The relay's 200 body when its issue address is an issue of the expected repository, else None."""
    try:
        body = response.json()
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    url = issue_url_or_none(body.get("issue_url"))
    number = body.get("issue_number")
    if url is None or type(number) is not int or number != int(_issue_url().match(url).group(1)):
        return None
    return {"issue_url": url, "issue_number": body["issue_number"], "duplicate": body.get("duplicate") is True}


def _outcome(state: str, error: dict | None = None, accepted: dict | None = None, offer: bool = False) -> dict:
    accepted = accepted or {}
    return {"state": state, "issue_url": accepted.get("issue_url"), "issue_number": accepted.get("issue_number"),
            "duplicate": accepted.get("duplicate", False), "error": error, "offer_issue_form": offer}


def send_entry(sha256: str) -> dict:
    """POST one outbox file to the relay and act on the answer. The outcome `state` is `covered`, `kept` (the file
    stays for the next start) or `refused` (never retried; the issue form is offered)."""
    with _send_lock:
        meta = _read_entry(sha256)
        if meta is None:
            raise HandInError("unknown-report", "that file is not in the outbox")
        url = relay_url()
        if not url:
            raise HandInError("relay-off", RELAY_OFF_DETAIL)
        body = (outbox_folder() / f"{sha256}.md").read_bytes()
        try:
            response = httpx.post(f"{url}/reports", content=body, timeout=_timeout(), follow_redirects=False,
                                  headers={"Content-Type": "text/markdown; charset=utf-8"})
        except httpx.HTTPError as error:
            failure = {"status": None, "error": "network", "retry": True, "detail": type(error).__name__}
        else:
            accepted = _accepted(response) if response.status_code == 200 else None
            if accepted is not None:
                known = {row["report_id"] for row in hand_in_reports(include_handed_in=True)}
                ids = [report_id for report_id in meta.get("report_ids") or () if report_id in known]
                if ids:
                    _mark(ids, "covered", reference=accepted["issue_url"])
                for path in (outbox_folder() / f"{sha256}.json", outbox_folder() / f"{sha256}.md"):
                    path.unlink(missing_ok=True)
                logger.info("Certify report %s handed in as issue %s", sha256[:12], accepted["issue_number"])
                return _outcome("covered", accepted=accepted)
            failure = _relay_error(response) if response.status_code != 200 else \
                {"status": 200, "error": "bad-response", "retry": True, "detail": None}
            if failure["error"] == "relay-off":  # switched off after the health check: count nothing
                raise HandInError("relay-off", RELAY_OFF_DETAIL)
        meta["failed_attempts"] = int(meta.get("failed_attempts") or 0) + 1
        meta["last_error"] = failure
        _write(outbox_folder() / f"{sha256}.json", json.dumps(meta, indent=1).encode("utf-8"))
        logger.warning("Certify report %s not handed in: %s %s (retry %s)", sha256[:12], failure["status"],
                       failure["error"], failure["retry"])
        gave_up = not failure["retry"] or meta["failed_attempts"] >= MAX_FAILED_ATTEMPTS
        return _outcome("kept" if failure["retry"] else "refused", error=failure,
                        offer=gave_up or failure["error"] == "network")


def send_report(report_ids: list[str], note: str | None, sha256: str) -> dict:
    """The person's "send": keep the accepted file in the outbox, then send it."""
    url = relay_url()
    if not url:
        raise HandInError("relay-off", RELAY_OFF_DETAIL)
    name, body, ids = _accept(report_ids, note, sha256)
    if len(body) > RELAY_MAX_BYTES:
        return _outcome("refused", offer=True, error={"status": None, "error": "too-large", "retry": False,
                                                      "detail": f"the limit is {RELAY_MAX_BYTES} bytes"})
    if _switched_off(url):
        raise HandInError("relay-off", RELAY_OFF_DETAIL)
    _drop_entries(ids, keep=sha256)
    created = _read_entry(sha256) is None
    if created:
        _write(outbox_folder() / f"{sha256}.md", body)
        _write(outbox_folder() / f"{sha256}.json",
               json.dumps({"file_name": name, "report_ids": ids, "failed_attempts": 0, "last_error": None},
                          indent=1).encode("utf-8"))
    try:
        return send_entry(sha256)
    except HandInError as error:
        if error.code == "relay-off" and created:  # the relay went off after the health check: keep no copy
            for path in (outbox_folder() / f"{sha256}.json", outbox_folder() / f"{sha256}.md"):
                path.unlink(missing_ok=True)
        raise


def mark_opened(report_ids: list[str], note: str | None, sha256: str) -> None:
    """The person saved this file and opened the issue form: the reports are handed in, with no link."""
    ids = _accept(report_ids, note, sha256)[2]
    _drop_entries(ids)
    _mark(ids, "opened")


def mark_not_sent(report_ids: list[str]) -> None:
    """"Not sent" (decisions 22 to 24, F19, F20): the reports are pending again, from opened or covered, with no
    reference, and every kept outbox entry that holds one of them is deleted so that nothing is retried."""
    ids = list(dict.fromkeys(report_ids))
    with _send_lock:  # an answer in flight must not mark them covered after this
        try:
            _mark(ids, "pending")
        except ValueError:
            raise HandInError("unknown-report", "one of these is not a report of this host") from None
        _drop_entries(ids)


def retry_outbox() -> None:
    """At backend start: send each kept file again, as it was accepted (R1, R3). While the relay is switched off
    nothing is sent and no retry is counted."""
    url = relay_url()
    if not url or not any(entry["retry_pending"] for entry in outbox_entries()) or _switched_off(url):
        return
    for entry in outbox_entries():
        if entry["retry_pending"]:
            try:
                send_entry(entry["sha256"])
            except Exception as error:  # one entry must not stop the others or the backend
                if isinstance(error, HandInError) and error.code == "relay-off":
                    logger.info("The certify relay is off; kept reports wait for a later start")
                    return
                logger.exception("A kept certify report could not be sent again")


def start_outbox_retry() -> None:
    """Retry the outbox on a daemon thread so that start-up and shutdown never wait on the network."""
    threading.Thread(target=retry_outbox, name="CertifyOutboxRetry", daemon=True).start()
