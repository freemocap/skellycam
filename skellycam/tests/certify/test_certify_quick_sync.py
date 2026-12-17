"""T-CERT-152: the record-only check `system:quick-sync` (specs/certify.md 3.6.2; windows-capture.md 22.7; Q879,
ADR-VTW3). A fake `check_quick_sync` gives each answer; the backend is patched, so the test runs on the three
systems. T-CERT-175 to T-CERT-178: the rows `system:quick-sync-rate:...` of full (3.6.2, Q1146, ADR-E30T), with a
fake `check_quick_sync_rate`. No test starts the real check or opens a camera."""

import threading
import time

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.conftest import RATE_ROW, rate_answer
from skellycam.tests.certify.report_rules import camera_items, assert_valid
from skellycam.tests.certify.test_certify import CATALOG, IDENTITY, RUN, by_name, good, paths, product, run_with

ENCODER = "skellycam.core.camera.capture.encoder"
NAME = "system:quick-sync"
KEYS = ("works", "check_ms", "encode_ms", "failure", "exit_code")
ANSWERS = {
    "works": dict(works=True, failure=None, check_ms=1052.4, encode_ms=551.2, exit_code=None),
    "no-jpeg": dict(works=False, failure="no-jpeg", check_ms=1003.0, encode_ms=540.5, exit_code=None),
    "RuntimeError": dict(works=False, failure="RuntimeError", check_ms=612.3, encode_ms=101.9, exit_code=None),
    "timed-out": dict(works=False, failure="timed-out", check_ms=5004.7, encode_ms=None, exit_code=None),
    "crashed": dict(works=False, failure="crashed", check_ms=451.0, encode_ms=None, exit_code=3),
}


@pytest.fixture
def backend(monkeypatch):
    identity = product(IDENTITY)

    def set_backend(name):
        monkeypatch.setattr(identity, "system_backend", lambda: name)
    set_backend("media-foundation")
    return set_backend


def answer(monkeypatch, values, calls=None, gate=None):
    """Replace the product call with a fake that gives `values`; `gate` (an Event) holds the fake until it is set."""
    encoder = product(ENCODER)

    def fake(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        if gate is not None:
            gate.wait(30)
        return encoder.QuickSyncCheck(**values)
    monkeypatch.setattr(encoder, "check_quick_sync", fake)


def quick_no_camera(tmp_path, level="quick", **options):
    (tmp_path / "recordings").mkdir(exist_ok=True)
    return product(RUN).run(level, devices=[], **paths(tmp_path), **options)


@pytest.mark.parametrize("level", ["quick", "full"])
@pytest.mark.parametrize("kind", list(ANSWERS))
def test_t_cert_152_each_answer_gives_one_record_only_row(monkeypatch, tmp_path, backend, level, kind):
    """T-CERT-152: with no camera, each answer of cap 22.7 item 4 gives in full one row `system:quick-sync` right after
    `detect`, `record-only` with no reason and no `module`, and the five numbers of the fake. Quick with no camera
    checks nothing: no row and no call [U Q1458, 3.6.1]."""
    calls = []
    answer(monkeypatch, ANSWERS[kind], calls)
    report = quick_no_camera(tmp_path, level)
    assert_valid(report)
    names = [check["name"] for check in report["checks"]]
    if level == "quick":
        assert names == [] and not calls, (names, calls)
        return
    assert names[:2] == ["detect", NAME], names
    row = by_name(report)[NAME]
    assert (row["result"], row["reason"], row.get("module")) == ("record-only", None, None), row
    assert row["numbers"] == {key: ANSWERS[kind][key] for key in KEYS}, row
    assert len(calls) == 1, calls


@pytest.mark.parametrize("kind", ["works", "crashed"])
def test_t_cert_152_the_row_changes_no_summary_item(monkeypatch, tmp_path, backend, kind):
    """T-CERT-152: a quick run with one fake camera that passes each check gives the item `pass` and no camera row
    that is not `pass` or `record-only`, with a check that works and with a crashed check."""
    answer(monkeypatch, ANSWERS[kind])
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path)
    assert_valid(report)
    assert [item["result"] for item in camera_items(report)] == ["pass"], camera_items(report)
    assert not [c for c in report["checks"] if c["name"] != NAME and c["result"] not in ("pass", "record-only")]
    row, failure = by_name(report)[NAME], ANSWERS[kind]["failure"]
    if failure == "RuntimeError":  # ADR-9BCA: the class name is the fact `error`, the reason is `raised`
        assert row["reason"] == "raised" and row["facts"]["error"] == failure, row
    else:
        assert row["numbers"]["failure"] == failure, row


@pytest.mark.alone  # Q1584: a bound of 2 s of real time
def test_t_cert_152_a_cancel_during_the_check(monkeypatch, tmp_path, backend):
    """T-CERT-152, 9.3: a cancel while the fake check still runs gives `not-run` `cancelled` within 1 s. Full: with no
    camera, quick has no row [U Q1458]."""
    gate, started = threading.Event(), threading.Event()
    cancel = threading.Event()
    encoder = product(ENCODER)

    def fake(**kwargs):
        started.set()
        gate.wait(30)
        return encoder.QuickSyncCheck(**ANSWERS["works"])
    monkeypatch.setattr(encoder, "check_quick_sync", fake)
    threading.Thread(target=lambda: started.wait(30) and cancel.set(), daemon=True).start()
    t0 = time.monotonic()
    try:
        report = quick_no_camera(tmp_path, "full", cancel=cancel)
        seconds = time.monotonic() - t0
    finally:
        gate.set()
    assert_valid(report)
    row = by_name(report)[NAME]
    assert (row["result"], row["reason"]) == ("not-run", "cancelled"), row
    assert seconds < 1.0 + 1.0, f"the run returned {seconds:.2f} s after the start"  # the check started at once


def test_t_cert_152_a_refused_run(monkeypatch, tmp_path, backend):
    """T-CERT-152, 9.7: a refused run gives `not-run` `cameras-busy` and calls no check. Full: with no camera, quick
    has no row [U Q1458]."""
    calls = []
    answer(monkeypatch, ANSWERS["works"], calls)
    monkeypatch.setattr(product(RUN), "_group_open", lambda: True)
    report = quick_no_camera(tmp_path, "full")
    row = by_name(report)[NAME]
    assert (row["result"], row["reason"]) == ("not-run", "cameras-busy"), row
    assert not calls


@pytest.mark.parametrize("other", ["v4l2", "avfoundation"])
def test_t_cert_152_no_row_on_linux_and_macos(monkeypatch, tmp_path, backend, other):
    """T-CERT-152: Linux and macOS have no row and call no check; the plan does not list it there."""
    calls = []
    answer(monkeypatch, ANSWERS["works"], calls)
    backend(other)
    report = quick_no_camera(tmp_path, "full")
    assert NAME not in by_name(report)
    assert not calls
    plan = product(RUN).plan("full", devices=[], checks_path=tmp_path / "camera_checks.json")
    assert NAME not in plan["details"]["checks"]


def test_t_cert_152_the_plan_lists_the_row(tmp_path, backend):
    """T-CERT-152: on Windows the plan lists the row right after `detect`, and `total` counts it in full."""
    plan = product(RUN).plan("full", devices=[], checks_path=tmp_path / "camera_checks.json")
    assert plan["details"]["checks"][:2] == ["detect", NAME]
    assert plan["total"] == len(plan["details"]["checks"])


# ---------------------------------------------------------------------------
# T-CERT-175 to T-CERT-178: the Quick Sync rate rows of full (3.6.2, Q1146, ADR-E30T)
# ---------------------------------------------------------------------------

RATE = "system:quick-sync-rate:"
RATE_CASES = (("YUY2", 1280, 720), ("NV12", 1280, 720), ("YUY2", 1920, 1080), ("NV12", 1920, 1080))


def rate_names(case=None):
    cases = RATE_CASES if case is None else (case,)
    return [f"{RATE}{f}:{w}x{h}{s}" for f, w, h in cases for s in ("@30", "@60", ":max")]


def rate_fake(monkeypatch, answer, calls=None, gate_case=None, gate=None, started=None):
    """Replace the product call with a fake that gives `answer` for each case; the call for `gate_case` sets `started`
    and waits for `gate`."""
    encoder = product(ENCODER)

    def fake(fmt, width, height, **kwargs):
        if calls is not None:
            calls.append((fmt, width, height))
        if (fmt, width, height) == gate_case:
            started.set()
            gate.wait(30)
        return answer
    monkeypatch.setattr(encoder, "check_quick_sync_rate", fake)


@pytest.mark.parametrize("name", ["media-foundation", "v4l2", "avfoundation"])
def test_t_cert_175_the_plan_lists_the_rate_rows_in_full(tmp_path, backend, name):
    """T-CERT-175: full plans the twelve rows in the order of 3.6.2, right after `system:camera-links` on Windows and
    right after `detect` on Linux and macOS; quick plans none; `total` counts them; full adds 25 s."""
    backend(name)
    run = product(RUN)
    full = run.plan("full", devices=[], checks_path=tmp_path / "camera_checks.json")
    quick = run.plan("quick", devices=[], checks_path=tmp_path / "camera_checks.json")
    checks = full["details"]["checks"]
    first = 3 if name == "media-foundation" else 1
    assert checks[first:first + 12] == rate_names(), checks
    assert [n for n in checks if n.startswith(RATE)] == rate_names()
    assert full["total"] == len(checks)
    assert not [n for n in quick["details"]["checks"] if n.startswith(RATE)]
    assert product(CATALOG).seconds_estimate("full", 0, 1) == 265 + 25 + 16 + 35 + 100  # and the encode rate and the disk


LATE = dict(RATE_ROW, late_frames=2)
RAISED = dict(RATE_ROW, frames_in=9, frames_out=8, late_frames=1, failure="RuntimeError")
RATE_ANSWERS = {
    "on-time": rate_answer(),
    "late": rate_answer(**{"60": LATE}),
    "raises": rate_answer(**{"30": RAISED}),
    "open": dict(failure=None, exit_code=None, open_error="RuntimeError", rows={}),
    "timed-out": dict(failure="timed-out", exit_code=None, open_error=None, rows={}),
    "crashed": dict(failure="crashed", exit_code=3, open_error=None, rows={}),
}
EXPECTED = {  # (result, reason) of @30, @60, :max
    "on-time": [("pass", None), ("pass", None), ("record-only", None)],
    "late": [("pass", None), ("fail", "frames-late"), ("record-only", None)],
    "raises": [("fail", "raised"), ("pass", None), ("record-only", None)],  # ADR-9BCA: the class name is a fact
    "open": [("not-run", "no-quick-sync")] * 3,
    "timed-out": [("fail", "timed-out"), ("fail", "timed-out"), ("not-run", "timed-out")],
    "crashed": [("fail", "crashed"), ("fail", "crashed"), ("not-run", "crashed")],
}


@pytest.mark.parametrize("kind", list(RATE_ANSWERS))
def test_t_cert_176_each_answer_gives_its_rate_rows(monkeypatch, tmp_path, backend, kind):
    """T-CERT-176: a full run with no camera, with each answer of the fake rate call for each case. The rows of each
    case have the results of 3.6.2, the numbers of the fake, no `module`; the report is valid; one call per case. The
    class name of an error and the exit code are facts (format 1.13.0-alpha.3, ADR-9BCA)."""
    calls = []
    rate_fake(monkeypatch, RATE_ANSWERS[kind], calls)
    report = quick_no_camera(tmp_path, "full")
    assert_valid(report)
    rows = by_name(report)
    assert calls == list(RATE_CASES)
    answer = RATE_ANSWERS[kind]
    for case in RATE_CASES:
        got = [rows[name] for name in rate_names(case)]
        assert [(row["result"], row["reason"]) for row in got] == EXPECTED[kind], got
        assert not [row for row in got if "module" in row], got
        for row, key in zip(got, ("30", "60", "max")):
            if key in answer["rows"]:
                given = answer["rows"][key]
                expected = {k: v for k, v in given.items() if k != "failure"}
                assert row["numbers"] == expected, row
                assert row.get("facts") == ({"error": given["failure"]} if given.get("failure") else None), row
            elif kind == "open":
                assert "numbers" not in row and row["facts"] == {"error": "RuntimeError"}, row
            else:
                assert "numbers" not in row, row
                assert row.get("facts") == ({"exit_code": answer["exit_code"]} if answer["exit_code"] else None), row


def test_t_cert_177_failed_rate_rows_change_no_summary_item(monkeypatch, tmp_path, backend):
    """T-CERT-177: a full run of one fake camera that passes each check, with each rate row `fail` or `not-run`
    (`timed-out`): the item of the camera stays `pass`, because the rate rows are "no verdict" checks (3.6.10)."""
    rate_fake(monkeypatch, RATE_ANSWERS["timed-out"])
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path, level="full")
    assert_valid(report)
    rows = by_name(report)
    assert all(rows[name]["result"] in ("fail", "not-run") for name in rate_names())
    assert [item["result"] for item in camera_items(report)] == ["pass"], camera_items(report)


@pytest.mark.alone  # Q1584: a bound of 2 s of real time
def test_t_cert_178_a_cancel_during_the_rate_rows_and_a_refused_run(monkeypatch, tmp_path, backend):
    """T-CERT-178, 9.3, 9.7: a cancel while the fake call of the second case runs: the rows of the first case keep
    their results, each other rate row is `not-run` `cancelled`, and the run returns within 2 s of the cancel. A
    refused run gives `not-run` `cameras-busy` on each rate row and calls no check."""
    gate, started, cancel, when = threading.Event(), threading.Event(), threading.Event(), {}
    rate_fake(monkeypatch, RATE_ANSWERS["on-time"], gate_case=RATE_CASES[1], gate=gate, started=started)

    def cancel_at_the_second_case():
        started.wait(30)
        when["cancel"] = time.monotonic()
        cancel.set()
    threading.Thread(target=cancel_at_the_second_case, daemon=True).start()
    try:
        report = quick_no_camera(tmp_path, "full", cancel=cancel)
        seconds = time.monotonic() - when["cancel"]
    finally:
        gate.set()
    assert_valid(report)
    rows = by_name(report)
    assert [rows[n]["result"] for n in rate_names(RATE_CASES[0])] == ["pass", "pass", "record-only"]
    rest = [rows[n] for n in rate_names() if n not in rate_names(RATE_CASES[0])]
    assert all((row["result"], row["reason"]) == ("not-run", "cancelled") for row in rest), rest
    assert seconds < 2.0, f"the run returned {seconds:.2f} s after the cancel"
    calls = []
    rate_fake(monkeypatch, RATE_ANSWERS["on-time"], calls)
    monkeypatch.setattr(product(RUN), "_group_open", lambda: True)
    report = run_full_refused(tmp_path)
    rows = by_name(report)
    assert all((rows[n]["result"], rows[n]["reason"]) == ("not-run", "cameras-busy") for n in rate_names())
    assert not calls


def run_full_refused(tmp_path):
    (tmp_path / "refused").mkdir(exist_ok=True)
    return product(RUN).run("full", devices=[], **paths(tmp_path / "refused"))
