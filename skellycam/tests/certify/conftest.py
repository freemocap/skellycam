"""The set-up of each certify test: no certify test starts the real Quick Sync check or the real Quick Sync rate check
(specs/certify.md 3.6.2, ADR-VTW3 item 15, ADR-E30T), and none lists the real camera interfaces (ADR-31CX item 3). The row `system:quick-sync` then has the values of a check that
works, and the rows `system:quick-sync-rate:...` of full the values of an encoder that keeps up; T-CERT-152 and
T-CERT-175 to T-CERT-178 replace the fakes."""

import importlib
from types import SimpleNamespace

import pytest

WORKS = dict(works=True, failure=None, check_ms=1050.0, encode_ms=550.0, exit_code=None)
RATE_ROW = dict(frames_in=60, frames_out=60, held_max=1, encode_ms_p50=0.9, encode_ms_p99=1.6, encode_ms_max=2.1,
                cpu_ms_per_frame=1.3, open_ms=410.0, failure=None)


def rate_answer(**rows):
    """An answer of `check_quick_sync_rate` of an encoder that keeps up; `rows` replaces rows by key."""
    out = {"30": dict(RATE_ROW, late_frames=0), "60": dict(RATE_ROW, late_frames=0),
           "max": dict(RATE_ROW, frames_in=120, frames_out=120, fps=850.0)}
    return dict(failure=None, exit_code=None, open_error=None, rows={**out, **rows})


@pytest.fixture(autouse=True)
def fake_quick_sync_check(monkeypatch):
    encoder = importlib.import_module("skellycam.core.camera.capture.encoder")
    calls = []

    def check(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(**WORKS)

    monkeypatch.setattr(encoder, "check_quick_sync", check)  # a renamed or removed product call fails each test
    return calls


@pytest.fixture(autouse=True)
def fake_quick_sync_rate(monkeypatch):
    encoder = importlib.import_module("skellycam.core.camera.capture.encoder")
    calls = []

    def check(*args, **kwargs):
        calls.append(args)
        return rate_answer()

    monkeypatch.setattr(encoder, "check_quick_sync_rate", check)  # a renamed or removed product call fails each test
    return calls


@pytest.fixture(autouse=True)
def installed_with_no_build_file(monkeypatch, tmp_path_factory):
    """3.5.16 "The tests": no certify test reads git in the real work tree. Each test gets an installed package
    with no build file (no `.git` beside the package folder): `null` values and `build-file`. A test asks for git
    with its own `BUILD_INFO`. The fixture gives the real path."""
    run = importlib.import_module("skellycam.core.certify.run")
    real = run.BUILD_INFO
    monkeypatch.setattr(run, "BUILD_INFO", tmp_path_factory.mktemp("installed") / "skellycam" / "build_info.json")
    return real


@pytest.fixture(autouse=True)
def fake_camera_links(monkeypatch):
    notify = importlib.import_module("skellycam.core.device_detection.device_notifications")
    real = notify.interface_links
    monkeypatch.setattr(notify, "interface_links", lambda: [])  # T-CERT-185 replaces it
    return real  # T-CERT-185 calls it with a fake API
