"""T-CERT-179: the close step of certify after a ring that does not close (specs/certify.md 3.6.1, host-api.md 6;
ADR-73MF, Q1154). Fake sources only; no test opens a camera."""
import logging

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.test_close_result import failing_ring
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import by_name, good, labels, run_with
from skellycam.tests.certify.test_certify_review import record


def test_t_cert_179_a_ring_that_does_not_close_keeps_the_rows_and_raises(monkeypatch, tmp_path, caplog):
    """T-CERT-179: the ring of the first fake does not close at the close of the group. The close step writes each
    `live-at-close` row (the first `fail` `CamerasNotClosed`, the second `pass`), then raises: the session failed
    with `CamerasNotClosed`, and no record row is written."""
    with capture_app(monkeypatch, [good(), good()]) as app:
        first = app.factory.camera_ids[0]
        close = app.manager.close_all_camera_groups

        async def close_with_a_ring_that_fails():
            monkeypatch.setattr(app.manager, "close_all_camera_groups", close)  # once: not at the teardown of the app
            failing_ring(next(iter(app.manager.camera_groups.values())), first)
            return await close()

        monkeypatch.setattr(app.manager, "close_all_camera_groups", close_with_a_ring_that_fails)
        with caplog.at_level(logging.ERROR):
            report = run_with(app, tmp_path)
        failed, good_one = labels(app.factory.device_infos())
    assert_valid(report)
    checks = by_name(report)
    assert checks[f"{failed}:live-at-close"]["result"] == "fail", checks[f"{failed}:live-at-close"]
    assert checks[f"{failed}:live-at-close"]["reason"] == "CamerasNotClosed"
    assert checks[f"{good_one}:live-at-close"]["result"] == "pass", checks[f"{good_one}:live-at-close"]
    assert report["summary"][0]["result"] == "fail", report["summary"]
    # the raise: the session failed with the error of the close, so no model is recorded (2.5)
    failures = [r for r in caplog.records if r.getMessage() == "certify: the session failed"]
    assert failures and failures[0].exc_info[0].__name__ == "CamerasNotClosed", failures
    assert record(tmp_path) == []
