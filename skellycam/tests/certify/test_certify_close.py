"""T-CERT-179 to T-CERT-181: the close step of certify after a close that did not close each camera
(specs/certify.md 3.6.1, host-api.md 6; ADR-73MF, Q1154; ADR-VV36). Fake sources only; no test opens a camera."""
import logging

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.test_close_result import cameras_not_closed, failing_ring, zombie_worker
from skellycam.tests.certify.report_rules import camera_items, assert_valid
from skellycam.tests.certify.test_certify import by_name, good, labels, run_with
from skellycam.tests.certify.test_certify_review import record


def ring_fails(app, group, first):
    """The ring of the first camera does not close. The teardown unlinks it."""
    real_close = failing_ring(group, first)
    return real_close, None


def process_runs(app, group, first):
    """The camera process of the first camera gives "alive" after the kill. The teardown puts the real worker back,
    and waits until its thread ends."""
    holder = group.cameras.camera_workers[first]
    real = holder.worker
    holder.worker = zombie_worker()

    def teardown():
        holder.worker = real
        app.wait(lambda: not real.is_alive(), "the real thread of the first camera ends")
    return teardown, None


def group_key(app, group, first):
    """Each camera closes; then the close raises `CamerasNotClosed` that names no camera (a `group:<id>` key)."""
    return None, cameras_not_closed()({f"group:{group.id}": "ValueError: y"})


def other_error(app, group, first):
    """Each camera closes; then the close raises an error that is not `CamerasNotClosed`."""
    return None, RuntimeError("y")


def run_close(monkeypatch, tmp_path, caplog, plant, **options):
    """A quick run of two good fakes; at the close of the group, `plant` makes the close fail. Returns the report,
    the two labels and the class name of the error of the failed session (or None)."""
    with capture_app(monkeypatch, [good(), good()]) as app:
        first = app.factory.camera_ids[0]
        close = app.manager.close_all_camera_groups
        teardowns = []

        async def failing_close():
            monkeypatch.setattr(app.manager, "close_all_camera_groups", close)  # once: not at the teardown of the app
            teardown, error = plant(app, next(iter(app.manager.camera_groups.values())), first)
            teardowns.append(teardown)
            result = await close()
            if error is not None:
                raise error
            return result

        monkeypatch.setattr(app.manager, "close_all_camera_groups", failing_close)
        try:
            with caplog.at_level(logging.ERROR):
                report = run_with(app, tmp_path, **options)
        finally:
            for teardown in teardowns:
                if teardown is not None:
                    teardown()
        names = labels(app.factory.device_infos())
    assert_valid(report)
    failed = [r for r in caplog.records if r.getMessage() == "certify: the session failed"]
    return report, names, failed[0].exc_info[0].__name__ if failed else None


def _reason(row):
    """The reason of a row; for the common code `raised`, `raised` and the fact `error` (format 1.13.0, ADR-9BCA)."""
    if row["reason"] == "raised":
        return f"raised {row['facts']['error']}"
    return row["reason"]


def outcome(report, names):
    checks = by_name(report)
    return dict(rows=[(checks[f"{n}:live-at-close"]["result"], _reason(checks[f"{n}:live-at-close"])) for n in names],
                items=[item["result"] for item in camera_items(report)],
                cleanup=[(c["name"], c["reason"]) for c in report.get("cleanup", [])],
                notices=[(n["code"], n["values"]["camera"]) for n in report.get("notices", [])])


@pytest.mark.parametrize("plant", [ring_fails, process_runs], ids=["ring", "process"])
def test_t_cert_179_a_camera_that_does_not_close_keeps_the_rows_and_raises(monkeypatch, tmp_path, caplog, plant):
    """T-CERT-179: the first fake does not close (its ring, or its process). The close step writes each
    `live-at-close` row (the first `fail` `CamerasNotClosed`, the second `pass`), then raises: the session failed
    with `CamerasNotClosed`, and no record row is written. Phase G does not open the first again: it keeps
    `camera-not-restored`; the second, which closed, is re-checked and is healthy."""
    report, (first, second), error = run_close(monkeypatch, tmp_path, caplog, plant)
    assert outcome(report, (first, second)) == dict(
        rows=[("fail", "raised CamerasNotClosed"), ("pass", None)], items=["fail", "pass"],
        cleanup=[(f"release:{first}", "camera-not-restored")], notices=[("camera-not-restored", "Fake camera 0")])
    assert error == "CamerasNotClosed"
    assert record(tmp_path) == []


@pytest.mark.parametrize("plant, reason", [(group_key, "CamerasNotClosed"), (other_error, "RuntimeError")],
                         ids=["group-key", "other-error"])
def test_t_cert_180_181_a_close_error_that_names_no_judged_camera_raises_at_once(monkeypatch, tmp_path, caplog,
                                                                                 plant, reason):
    """T-CERT-180: `CamerasNotClosed` names no camera that the close judges (a `group:<id>` key). T-CERT-181: the
    close raises another error. The close step raises at once, as before Q1154: each `live-at-close` row is `not-run`
    with `raised` and the class name in the fact `error`, each item `partial`, and phase G gives `camera-not-restored` to each camera."""
    report, (first, second), error = run_close(monkeypatch, tmp_path, caplog, plant)
    assert outcome(report, (first, second)) == dict(
        rows=[("not-run", f"raised {reason}"), ("not-run", f"raised {reason}")], items=["partial", "partial"],
        cleanup=[(f"release:{first}", "camera-not-restored"), (f"release:{second}", "camera-not-restored")],
        notices=[("camera-not-restored", "Fake camera 0"), ("camera-not-restored", "Fake camera 1")])
    assert error == reason
    assert record(tmp_path) == []
