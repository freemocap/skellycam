"""T-CERT-236 to T-CERT-247: the command `skellycam certify` (specs/certify.md section 21, ADR-9H8G). The tests patch
`skellycam.certify` and `skellycam.certify_plan`, or use the fakes and seams of `run.py`. No test opens a camera."""

import asyncio
import builtins
import importlib
import io
import json
import os
import signal
import sys
import threading
from types import SimpleNamespace

import pytest

import skellycam
from skellycam.core.certify import phase_g, session_host
from skellycam.system import default_paths
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.test_certify import RUN, good, paths, product, run_with, virtual_sleep

COMMAND = "skellycam.core.certify.command"
CREATED = "2026-12-08T10:11:12Z"
RISK = "A made-up risk sentence."
CANCEL_LINE = "Cancel: the run stops and puts the cameras back. Wait."


def plan_of(level="quick", total=3, labels=("cam-a",), risks=()):
    return {"package": "skellycam", "kind": level, "seconds_estimate": 75, "total": total, "risks": list(risks),
            "downloads": [], "system_changes": [], "questions": [],
            "details": {"cameras": [dict(label=label, name=f"Camera {label}", device=None, evidence="unknown",
                                         checked=False) for label in labels]}}


def report_of(*, results=("pass",), cleanup=(), reasons=(), created=CREATED, summary=True, notices=True):
    report = {"schema": "skellycertify.report/1.13.0-alpha.1", "package": {"name": "skellycam"}, "kind": "quick",
              "created_utc": created,
              "checks": [dict(section=None, name=f"cam-a:check-{i}", result=result,
                              reason="cameras-busy" if result == "not-run" else None)
                         for i, result in enumerate(results)],
              "cleanup": [dict(name=f"cleanup-{i}", result=result) for i, result in enumerate(cleanup)],
              "evidence": {"valid": not reasons, "reasons": list(reasons)}}
    if summary:
        report["summary"] = [dict(group="camera", name="Camera cam-a", device=None, result="pass"),
                             dict(group="camera", name="Camera cam-b", device=None, result="skipped", reason="busy")]
    if notices:
        report["notices"] = [dict(code="camera-not-restored", values=dict(camera="Camera cam-a"))]
    return report


class Fakes:
    def __init__(self, monkeypatch, tmp_path):
        self.base, self.recordings = tmp_path / "base", tmp_path / "recordings"
        self.plan, self.report = plan_of(), report_of()
        self.plan_calls, self.certify_calls = [], []
        monkeypatch.setattr(skellycam, "certify_plan", self._plan)
        monkeypatch.setattr(skellycam, "certify", self._certify)
        monkeypatch.setattr(default_paths, "get_default_skellycam_base_folder_path", lambda: str(self.base))
        monkeypatch.setattr(default_paths, "get_default_skellycam_recordings_path", lambda: str(self.recordings))

    def _plan(self, level, **kwargs):
        self.plan_calls.append((level, kwargs))
        if isinstance(self.plan, BaseException):
            raise self.plan
        return self.plan

    def _certify(self, level, progress=None, cancel=None, **kwargs):
        self.certify_calls.append((level, progress, cancel, kwargs))
        if isinstance(self.report, BaseException):
            raise self.report
        return self.report

    def files(self, folder=None):
        folder = folder or self.base / "certify_reports"
        return sorted(folder.iterdir()) if folder.is_dir() else []


@pytest.fixture
def fakes(monkeypatch, tmp_path):
    return Fakes(monkeypatch, tmp_path)


def command():
    return product(COMMAND)


def message(state, step, rows, done, total=3):
    return dict(package="skellycam", kind="quick", state=state,
                step=None if step is None else dict(section=None, name=step), seconds_left=None, done=done,
                total=total, checks=[dict(section=None, name=n, result=r, **({"reason": why} if why else {}))
                                     for n, r, why in rows])


def entry_point_patches(monkeypatch, argv):
    """The patches of T-CERT-236: no logging set-up, no server run, no process exit."""
    main_module = importlib.import_module("skellycam.__main__")
    skellylogs = importlib.import_module("skellylogs")
    calls = SimpleNamespace(run=[], exit=[])
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(skellylogs, "configure_logging", lambda **kwargs: None)
    monkeypatch.setattr(skellylogs, "get_websocket_log_queue", lambda: SimpleNamespace(cancel_join_thread=lambda: None))
    monkeypatch.setattr(asyncio, "run", lambda coroutine: (calls.run.append(coroutine.cr_code.co_name),
                                                           coroutine.close()))
    monkeypatch.setattr(main_module.os, "_exit", lambda code: calls.exit.append(code))
    return main_module, calls


@pytest.mark.parametrize("argv", [["skellycam"], ["skellycam", "--other"], ["skellycam", "--other", "certify"]])
def test_t_cert_236_each_other_call_starts_the_server(monkeypatch, fakes, argv):
    main_module, calls = entry_point_patches(monkeypatch, argv)
    main_module.entry_point()
    assert calls.run == ["main"] and calls.exit == [0]
    assert not fakes.plan_calls and not fakes.certify_calls
    import multiprocessing
    assert multiprocessing.get_start_method() == "spawn"


def test_t_cert_237_plan_calls_no_run_and_opens_nothing(monkeypatch, fakes, tmp_path, capsys):
    """(a) a fixed plan."""
    fakes.plan = plan_of("full", total=7, labels=("cam-a", "cam-b"), risks=(RISK,))
    assert command().main(["full", "--plan", "--camera", "cam-a", "--opencv-checks"]) == 0
    assert fakes.plan_calls == [("full", dict(cameras=["cam-a"], opencv_checks=True))]
    out = capsys.readouterr().out
    assert "cam-a" in out and "Camera cam-a" in out and RISK in out and "1 min 15 s" in out
    assert not fakes.certify_calls and not fakes.base.exists()


def test_t_cert_237_plan_with_the_real_plan_function(monkeypatch, tmp_path, capsys):
    """(b) the real `certify_plan` with two fake devices; each run seam raises."""
    run = product(RUN)
    base = tmp_path / "base"
    monkeypatch.setattr(default_paths, "get_default_skellycam_base_folder_path", lambda: str(base))

    def refuse(*args, **kwargs):
        raise AssertionError("the plan must not run or open a camera")

    with capture_app(monkeypatch, [good(), good()]) as app:
        devices = app.factory.device_infos()
        monkeypatch.setattr(run, "_enumerate", lambda backend: devices)
        for module, name in ((session_host, "_ChildSession"), (phase_g, "_recheck")):
            monkeypatch.setattr(module, name, refuse)
        monkeypatch.setattr(skellycam, "certify", refuse)
        # a stand-in for the module, as in T-CERT-32: its import loads comtypes, which only Windows has
        monkeypatch.setitem(sys.modules, "skellycam.core.camera.capture.media_foundation.source",
                            SimpleNamespace(MediaFoundationSource=type("MediaFoundationSource", (), {"open": refuse})))
        label = skellycam.certify_plan("quick")["details"]["cameras"][0]["label"]
        capsys.readouterr()
        assert command().main(["quick", "--plan"]) == 0
        quick_out = capsys.readouterr().out
        assert command().main(["full", "--plan", "--camera", label]) == 0
        full_out = capsys.readouterr().out
    assert label in quick_out and label in full_out and "Certify full" in full_out
    assert not base.exists()


def test_t_cert_238_the_arguments_of_the_two_functions(monkeypatch, fakes, tmp_path):
    fakes.plan = plan_of("full", labels=("A", "B"))
    answer = io.StringIO("yes\n")
    sys.stdin, old = answer, sys.stdin
    try:
        assert command().main(["full", "--camera", "A", "--camera", "B", "--opencv-checks",
                               "--output-folder", str(tmp_path / "out")]) == 0
    finally:
        sys.stdin = old
    (level, progress, cancel, kwargs), = fakes.certify_calls
    assert level == "full" and callable(progress) and cancel.is_set() is False
    assert kwargs == dict(cameras=["A", "B"], opencv_checks=True, recording_folder=str(fakes.recordings))
    assert fakes.plan_calls == [("full", dict(cameras=["A", "B"], opencv_checks=True))]
    fakes.certify_calls.clear()
    fakes.plan_calls.clear()
    assert command().main(["quick"]) == 0
    assert fakes.certify_calls[0][3] == dict(cameras=None, opencv_checks=False, recording_folder=str(fakes.recordings))
    assert fakes.plan_calls == [("quick", dict(cameras=None, opencv_checks=False))]


@pytest.mark.parametrize("argv, plan_calls", [([], 0), (["slow"], 0), (["quick", "--bad"], 0),
                                              (["quick", "--camera", "X"], 1)])
def test_t_cert_239_usage_errors(fakes, capsys, argv, plan_calls):
    assert command().main(argv) == 2
    assert len(fakes.plan_calls) == plan_calls and not fakes.certify_calls
    err = capsys.readouterr().err
    assert ("cam-a" in err) if argv[-1:] == ["X"] else ("usage:" in err)
    assert not fakes.base.exists()


def test_t_cert_240_the_console_lines(monkeypatch, fakes, capsys):
    def certify(level, progress=None, cancel=None, **kwargs):
        progress(message("starting", None, [], 0))
        progress(message("running", "cam-a:opens", [], 0))
        progress(message("running", "cam-a:rate", [("cam-a:opens", "pass", None)], 1))
        progress(message("running", None, [("cam-a:opens", "pass", None), ("cam-a:rate", "not-run", "camera-in-use")], 2))
        progress(message("cleaning-up", None, [("cam-a:opens", "pass", None), ("cam-a:rate", "not-run",
                                                                                "camera-in-use")], 2))
        progress(message("done", None, [("cam-a:opens", "pass", None), ("cam-a:rate", "not-run", "camera-in-use")], 3))
        return fakes.report

    fakes.report = report_of(results=("pass", "fail"), cleanup=("fail",), reasons=("modified-tree",))
    monkeypatch.setattr(skellycam, "certify", certify)
    assert command().main(["quick"]) == 1
    lines = capsys.readouterr().out.splitlines()
    text = "\n".join(lines)

    def at(part):
        return next(i for i, line in enumerate(lines) if part in line)

    order = [at("Certify quick"), at("... cam-a:opens"), at("[1/3] cam-a:opens: pass"), at("... cam-a:rate"),
             at("[2/3] cam-a:rate: not-run (camera-in-use)"), at("Cleaning up: the run puts the cameras back."),
             at("Camera cam-a: pass"), at("Camera cam-b: skipped (busy)"), at("not valid as evidence: modified-tree"),
             at("Failed checks: 2"), at("camera-not-restored"), at("Report file:")]
    assert order == sorted(order) and len(set(order)) == len(order), text
    assert text.count("Cleaning up") == 1 and lines[-1].startswith("Report file: ")
    assert "valid as evidence" in text


def test_t_cert_240_a_valid_report_says_valid(fakes, capsys):
    assert command().main(["quick"]) == 0
    assert "\nvalid as evidence\n" in capsys.readouterr().out


def test_t_cert_241_the_report_file(fakes, tmp_path):
    fakes.report = report_of()
    assert command().main(["quick"]) == 0
    first, = fakes.files()
    assert first.parent == fakes.base / "certify_reports" and first.name == "certify-report-20261208T101112Z.json"
    raw = first.read_bytes()
    assert json.loads(raw.decode("utf-8")) == fakes.report
    assert b"\r" not in raw and raw.endswith(b"}\n") and not raw.endswith(b"\n\n")
    before = raw
    assert command().main(["quick"]) == 0
    assert [f.name for f in fakes.files()] == ["certify-report-20261208T101112Z-1.json",
                                              "certify-report-20261208T101112Z.json"]
    assert first.read_bytes() == before
    given = tmp_path / "given" / "deeper"
    assert command().main(["quick", "--output-folder", str(given)]) == 0
    assert [f.name for f in fakes.files(given)] == ["certify-report-20261208T101112Z.json"]


@pytest.mark.parametrize("report, code", [
    (report_of(results=("pass", "pass")), 0),
    (report_of(results=("pass", "fail")), 1),
    (report_of(cleanup=("fail",)), 1),
    (report_of(results=("not-run", "not-run"), reasons=("cameras-busy",)), 1),
    (report_of(reasons=("modified-tree",)), 0),
])
def test_t_cert_242_exit_codes_of_a_report(fakes, report, code):
    fakes.report = report
    assert command().main(["quick"]) == code
    assert len(fakes.files()) == 1


@pytest.mark.parametrize("report, code", [(report_of(), 0), (report_of(results=("fail",)), 1)])
def test_t_cert_242_a_failed_print_after_the_run_keeps_the_file_and_the_code(monkeypatch, fakes, report, code):
    """21.3 item 5: the file is written before the summary is printed (a pipe to `head` can close the output)."""
    fakes.report = report
    original = fakes._certify

    def certify(*args, **kwargs):
        result = original(*args, **kwargs)
        monkeypatch.setattr(sys, "stdout", BrokenStdout(BrokenPipeError("pipe")))
        return result

    monkeypatch.setattr(skellycam, "certify", certify)
    assert command().main(["quick"]) == code
    first, = fakes.files()
    assert json.loads(first.read_text(encoding="utf-8")) == report


def test_t_cert_242_an_output_folder_that_cannot_be_written(monkeypatch, fakes, tmp_path, capsys):
    folder = tmp_path / "locked"
    real_open = builtins.open

    def refuse(file, *args, **kwargs):
        if str(file).startswith(str(folder)):
            raise PermissionError("denied")
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", refuse)
    assert command().main(["quick", "--output-folder", str(folder)]) == 3
    captured = capsys.readouterr()
    assert json.loads(captured.out[captured.out.index('{\n'):]) == fakes.report
    assert "PermissionError" in captured.err
    assert not any(folder.glob("*")) if folder.exists() else True


def test_t_cert_241_a_failure_leaves_no_partial_file(monkeypatch, fakes, tmp_path):
    """21.3 item 3: the file appears whole (write to a temporary name, then `os.replace`); no file stays after a
    failure; an existing report is never replaced."""
    folder = tmp_path / "out"
    assert command().main(["quick", "--output-folder", str(folder)]) == 0
    before = [(f.name, f.read_bytes()) for f in folder.iterdir()]

    def fail(source, target):
        raise OSError("disk")

    monkeypatch.setattr(os, "replace", fail)
    assert command().main(["quick", "--output-folder", str(folder)]) == 3
    assert [(f.name, f.read_bytes()) for f in folder.iterdir()] == before


def test_t_cert_242_a_failed_write_a_raised_run_and_a_raised_plan(fakes, tmp_path, capsys):
    blocker = tmp_path / "a-file"
    blocker.write_text("x", encoding="utf-8")
    assert command().main(["quick", "--output-folder", str(blocker)]) == 3
    captured = capsys.readouterr()
    assert json.loads(captured.out[captured.out.index('{\n'):]) == fakes.report
    assert "Error" in captured.err
    fakes.report = RuntimeError("planted")
    assert command().main(["quick"]) == 3
    assert "RuntimeError" in capsys.readouterr().err and not fakes.files()
    fakes.certify_calls.clear()
    fakes.plan = RuntimeError("planted plan")
    assert command().main(["quick"]) == 3
    assert "RuntimeError" in capsys.readouterr().err and not fakes.certify_calls and not fakes.files()


@pytest.mark.parametrize("stdin, ran", [("yes\n", True), ("no\n", False), ("\n", False), ("", False)])
def test_t_cert_243_the_full_run_asks(monkeypatch, fakes, stdin, ran):
    fakes.plan = plan_of("full", risks=(RISK,))
    both = io.StringIO()  # one buffer for the two streams: the order is the order of the person's screen
    monkeypatch.setattr(sys, "stdout", both)
    monkeypatch.setattr(sys, "stderr", both)
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    assert command().main(["full"]) == (0 if ran else 4)
    assert bool(fakes.certify_calls) == ran and bool(fakes.files()) == ran
    out = both.getvalue()
    assert out.index("Certify full") < out.index(RISK) < out.index("Start the full run? Type yes to start:")


@pytest.mark.parametrize("stdin", [None, "os-error"])
def test_t_cert_243_a_closed_stdin_is_no_consent(monkeypatch, fakes, stdin):
    """21.2 item 3: `sys.stdin` is None when the console is closed (`input()` raises RuntimeError)."""
    fakes.plan = plan_of("full")
    if stdin is None:
        monkeypatch.setattr(sys, "stdin", None)
    else:
        monkeypatch.setattr(builtins, "input", lambda prompt="": (_ for _ in ()).throw(OSError("closed")))
    assert command().main(["full"]) == 4
    assert not fakes.certify_calls and not fakes.files()


def test_t_cert_243_the_question_goes_to_stderr(monkeypatch, fakes, capsys):
    """21.2 item 3: with the output sent to a file, the person still sees the question."""
    fakes.plan = plan_of("full")
    monkeypatch.setattr(sys, "stdin", io.StringIO("yes\n"))
    assert command().main(["full"]) == 0
    captured = capsys.readouterr()
    assert "Start the full run? Type yes to start:" in captured.err
    assert "Start the full run" not in captured.out


def test_t_cert_243_quick_reads_no_stdin(monkeypatch, fakes):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    assert command().main(["quick"]) == 0 and fakes.certify_calls


def test_t_cert_244_ctrl_c_sets_the_cancel(monkeypatch, fakes, capsys):
    ctrl_c = [s for s in (signal.SIGINT, getattr(signal, "SIGBREAK", None)) if s is not None]
    old = {s: signal.getsignal(s) for s in ctrl_c}
    seen = []

    def certify(level, progress=None, cancel=None, **kwargs):
        for s in ctrl_c:
            handler = signal.getsignal(s)
            handler(s, None)
            seen.append(cancel.is_set())
            capsys.readouterr()  # the line of this press
            handler(s, None)  # a later press raises nothing and ends nothing
        return report_of(reasons=("cancelled",) if cancel.is_set() else ())

    monkeypatch.setattr(skellycam, "certify", certify)
    assert command().main(["quick"]) == 130
    assert seen == [True] * len(ctrl_c) and len(fakes.files()) == 1
    assert {s: signal.getsignal(s) for s in ctrl_c} == old


def test_t_cert_244_the_cancel_line_comes_one_time(monkeypatch, fakes, capsys):
    def certify(level, progress=None, cancel=None, **kwargs):
        for _ in range(3):
            signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
        return report_of(reasons=("cancelled",))

    monkeypatch.setattr(skellycam, "certify", certify)
    assert command().main(["quick"]) == 130
    assert capsys.readouterr().out.count(CANCEL_LINE) == 1


class BrokenStdout:
    def __init__(self, error):
        self.error = error

    def write(self, text):
        raise self.error

    def flush(self):
        raise self.error


@pytest.mark.parametrize("error", [BrokenPipeError("pipe"), RuntimeError("reentrant call"), OSError("closed")])
def test_t_cert_244_the_handler_sets_the_cancel_first_and_never_raises(monkeypatch, fakes, error):
    """21.5 item 1: a broken stdout must not stop the cancel or raise into the put-back step of `certify()`."""
    seen = []

    def certify(level, progress=None, cancel=None, **kwargs):
        monkeypatch.setattr(sys, "stdout", BrokenStdout(error))
        signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
        seen.append(cancel.is_set())
        return report_of(reasons=("cancelled",))

    monkeypatch.setattr(skellycam, "certify", certify)
    monkeypatch.setattr(sys, "stdout", sys.stdout)  # the monkeypatch puts the real stream back
    assert command().main(["quick"]) == 130
    assert seen == [True] and len(fakes.files()) == 1


def test_t_cert_244_ctrl_c_in_the_plan(fakes):
    fakes.plan = KeyboardInterrupt()
    assert command().main(["quick"]) == 130
    assert not fakes.certify_calls and not fakes.files()


def test_t_cert_245_a_cancel_in_the_quick_take(monkeypatch, fakes, tmp_path):
    """The fake source presses Ctrl-C during the take, after a control changed. The report is the cancel report of
    T-CERT-16, the file is written and the exit code is 130."""
    pressed = []

    def on_read(source, now_ns):
        if source.log.sets.value and source.log.taken and not pressed:
            pressed.append(True)
            handler = signal.getsignal(signal.SIGINT)
            handler(signal.SIGINT, None)

    run_folder = tmp_path / "run"
    run_folder.mkdir()
    threads_before = threading.active_count()
    with capture_app(monkeypatch, [good(), good()], on_read=on_read) as app:
        devices, clock = app.factory.device_infos(), app.factory.clock

        def certify(level, progress=None, cancel=None, **kwargs):
            (run_folder / "recordings").mkdir(exist_ok=True)
            return product(RUN).run(level, progress, cancel, manager=app.manager, devices=devices,
                                    sleep=virtual_sleep(clock), **paths(run_folder))

        monkeypatch.setattr(skellycam, "certify", certify)
        assert command().main(["quick"]) == 130
        opens = [app.factory.logs[c].opens.value for c in app.factory.camera_ids]
    assert pressed
    report = json.loads(fakes.files()[0].read_text(encoding="utf-8"))
    assert "cancelled" in report["evidence"]["reasons"]
    assert any(c["result"] == "not-run" and c["reason"] == "cancelled" for c in report["checks"])
    assert not [c for c in report["checks"] if c["result"] == "fail"]
    assert report["cleanup"] == [] and "notices" not in report  # a thread session closes its group (T-CERT-16)
    assert not list((run_folder / "recordings").iterdir()) and opens == [1, 1]
    assert threading.active_count() <= threads_before


def test_t_cert_246_nothing_to_check(fakes, capsys):
    fakes.plan = plan_of(total=0, labels=())
    assert command().main(["quick"]) == 0
    assert "Nothing to check at level quick." in capsys.readouterr().out
    assert not fakes.certify_calls and not fakes.base.exists()


def test_t_cert_247_the_command_starts_no_server(monkeypatch, fakes):
    def refuse(*args, **kwargs):
        raise AssertionError("the command must start no server")

    import uvicorn
    app_module = importlib.import_module("skellycam.app")
    registry = importlib.import_module("skellycam.core.ipc.process_management.worker_registry")
    monkeypatch.setattr(uvicorn, "Server", refuse)
    monkeypatch.setattr(app_module, "create_fastapi_app", refuse)
    monkeypatch.setattr(registry, "WorkerRegistry", refuse)
    main_module, calls = entry_point_patches(monkeypatch, ["skellycam", "certify", "quick"])
    with pytest.raises(SystemExit) as stop:
        main_module.entry_point()
    assert stop.value.code == 0 and not calls.run and not calls.exit and len(fakes.certify_calls) == 1
