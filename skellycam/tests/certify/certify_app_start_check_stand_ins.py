"""The stand-ins of the start check tests of `skellycam/certify_app/` (`test_certify_app_start_check.py`,
`test_certify_app_unchecked.py`). They came from FreeMoCap `freemocap/tests/test_start_check.py` at `0766df7b`.

A spawn child of a check imports this module by name, so it imports only the standard library and the folder.
`start_check_job` is a host job with three packages in the order of the start check of FreeMoCap: `skellycam` (the
camera part, whose reports the app keeps), the app's own checks (`camapp`), then `skellytracker`. Each `certify` is a
module-level stand-in, so no camera opens.
"""
import os
import time
from pathlib import Path

from skellycam.certify_app.app import certify_folder
from skellycam.certify_app.start_check import PackageRun, run_start_check


def start_check_job(progress, cancel, wrap=lambda certify, cameras_part=False: certify, *, ui_remote=None,
                    blender_exe_path=None, cameras=None, only_cameras=False, own_certify=None, certify=None,
                    camera_certify=None) -> tuple:
    camera, own, tracker = wrap(camera_certify, True), wrap(own_certify), wrap(certify)
    wedged = set()
    return run_start_check(progress, cancel, (
        PackageRun("skellycam", lambda level, progress, cancel, earlier: camera(
            level, progress, cancel, cameras=cameras, test_media_dir=None, recording_folder=str(certify_folder()),
            wedged_out=wedged), keep_report=True, cameras=True, wedged_out=wedged),
        PackageRun("camapp", lambda level, progress, cancel, earlier: own(
            level, progress, cancel, ui_remote=ui_remote, blender_exe_path=blender_exe_path, test_media_dir=None)),
        PackageRun("skellytracker", lambda level, progress, cancel, earlier: tracker(
            level, progress, cancel, test_media_dir=None)),
    ), only_cameras=only_cameras)


def own_pass(level, progress, cancel, *, ui_remote, blender_exe_path=None, **options):
    progress({"package": "camapp", "kind": level, "state": "done", "step": None, "checks": [], "done": 6, "total": 6,
              "seconds_left": None})
    return {"checks": [{"name": "spawn-child", "result": "pass", "reason": None}], "evidence": {"reasons": []}}


def own_fail(level, progress, cancel, *, ui_remote, blender_exe_path=None, **options):
    return {"checks": [{"name": "data-folder", "result": "fail", "reason": "PermissionError"}], "evidence": {"reasons": []}}


def own_until_cancelled(level, progress, cancel, *, ui_remote, blender_exe_path=None, **options):
    while not cancel.is_set():
        time.sleep(0.05)
    return {"checks": [{"name": "spawn-child", "result": "not-run", "reason": "cancelled"}], "evidence": {"reasons": ["cancelled"]}}


def tracker_quick(level, progress, cancel, **options):
    assert level == "quick" and set(options) == {"test_media_dir", "abandon"}
    progress({"package": "skellytracker", "kind": level, "state": "running", "step": None, "checks": [], "done": 1,
              "total": 3, "seconds_left": 9})
    return {"checks": [{"name": "cpu:video", "result": "pass", "reason": None}, {"name": "cpu:live", "result": "pass", "reason": None},
                       {"name": "dml@x-0:probe", "result": "pass", "reason": None},
                       {"name": "dml@x-0:video", "result": "fail", "reason": "keypoints-differ"},
                       {"name": "dml@x-0:live", "result": "not-run", "reason": "video-not-passed"},
                       {"name": "dml@x-0", "result": "fail", "reason": "keypoints-differ"}], "evidence": {"reasons": []}}


CAMERA_FAIL = "cam.media-foundation.046d-085c.0:rate"


def camera_quick(level, progress, cancel, **options):
    """The quick check of skellycam, which runs first: a stand-in, so that no test opens a camera. Its report has no
    `id`, as the reports of skellycam."""
    assert level == "quick" and set(options) >= {"test_media_dir", "recording_folder", "abandon"}
    progress({"package": "skellycam", "kind": level, "state": "running", "step": {"section": None, "name": "detect"},
              "checks": [{"section": None, "name": "detect", "result": None}], "done": 0, "total": 2, "seconds_left": None})
    return {"schema": "skellycertify.report/1.7.0", "kind": level, "created_utc": "2026-12-04T10:00:00Z", "host": {},
            "package": {"name": "skellycam", "version": "2.0.0-alpha.6", "commit": None, "tree_modified": None},
            "checks": [{"name": "detect", "result": "pass", "reason": None},
                       {"name": CAMERA_FAIL, "result": "fail", "reason": "frames-late"}],
            "cleanup": [], "evidence": {"valid": False, "reasons": ["no-commit", "modified-tree"]}}


def camera_until_cancelled(level, progress, cancel, **options):
    while not cancel.is_set():
        progress({"package": "skellycam", "kind": level, "state": "running", "step": None, "checks": [], "done": 0,
                  "total": 2, "seconds_left": None})
        time.sleep(0.05)
    return {"checks": [{"name": "detect", "result": "not-run", "reason": "cancelled"}], "evidence": {"reasons": ["cancelled"]}}


def tracker_until_released(level, progress, cancel, **options):
    """The part of skellytracker, which runs until the test writes `release` in the data folder (the spawn child
    inherits `CAMAPP_DATA_FOLDER`)."""
    release = Path(os.environ["CAMAPP_DATA_FOLDER"]) / "release"
    while not release.exists() and not cancel.is_set():
        progress({"package": "skellytracker", "kind": level, "state": "running", "step": None, "checks": [], "done": 2,
                  "total": 11, "seconds_left": None})
        time.sleep(0.1)
    return {"checks": [{"name": "cpu:video", "result": "pass", "reason": None}], "evidence": {"reasons": []}}


def tracker_until_cancelled(level, progress, cancel, **options):
    while not cancel.is_set():
        progress({"package": "skellytracker", "kind": level, "state": "running", "step": None, "checks": [], "done": 2,
                  "total": 11, "seconds_left": None})
        time.sleep(0.1)
    return {"checks": [{"name": "cpu:video", "result": "not-run", "reason": "cancelled"}], "evidence": {"reasons": ["cancelled"]}}


C922, KIYO, USB = "Logitech C922", "Razer Kiyo Pro", "USB Camera"


def camera_report(*cameras, other_fail=False):
    """A quick report of skellycam with a summary item for each `(name, result, reason)` camera, and a check row with
    that reason: a `fail` row for a failed camera (a `fail` row with an info code also for a passed one), else
    `not-run`."""
    checks = [{"name": "detect", "result": "pass", "reason": None}]
    for index, (name, result, reason) in enumerate(cameras):
        if reason is not None and result != "skipped":
            failed = result == "fail" or reason == "no-native-jpeg"
            checks.append({"name": f"cam.{index}:rate", "result": "fail" if failed else "not-run", "reason": reason, "module": name})
    if other_fail:
        checks.append({"name": "group:take:finished", "result": "fail", "reason": "take-error"})
    return {"checks": checks, "evidence": {"reasons": []},
            "summary": [{"group": "camera", "name": name, "device": "046d:085c", "result": result,
                         **({"reason": reason} if result == "skipped" else {})} for name, result, reason in cameras]}


def camera_warned(level, progress, cancel, **options):
    """The report of skellycam with one passed and one failed camera."""
    return camera_report((C922, "fail", "no-mjpg-mode"), (KIYO, "pass", None))
