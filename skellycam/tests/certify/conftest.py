"""The set-up of each certify test: no certify test starts the real Quick Sync check or the real Quick Sync rate check
(specs/certify.md 3.6.2, ADR-VTW3 item 15, ADR-E30T), and none lists the real camera interfaces (ADR-31CX item 3). The row `system:quick-sync` then has the values of a check that
works, and the rows `system:quick-sync-rate:...` of full the values of an encoder that keeps up; T-CERT-152 and
T-CERT-175 to T-CERT-178 replace the fakes. No certify test reads the firmware text of a real device (9.4 rule 4): the
firmware text of a fake is its detection name, as for the two Logitech cameras of 9.4; T-CERT-94 and T-CERT-216 give
other texts. The product text of a model is `null` (3.1); T-CERT-300 to T-CERT-304 give it. No certify test reads the login name or the host name of the machine (9.4 filter step 10): the default
terms are none, and a test that needs terms gives `private_terms` itself. No certify test waits the gap of 9.6 between two progress
messages, except T-CERT-17."""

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


@pytest.fixture(autouse=True)
def fake_firmware_text(monkeypatch):
    identity = importlib.import_module("skellycam.core.camera.identity")
    monkeypatch.setattr(identity, "firmware_text", lambda device: device.name)  # a renamed product call fails each test


@pytest.fixture(autouse=True)
def no_product_text_of_the_model(monkeypatch):
    """3.1 [skellyspecs ADR-ABF7]: the product text of a model is `null` in each test, so a label is
    `cam.<backend>.<vid>-<pid>.<n>` and the units of `same_model` are one model. T-CERT-300 to T-CERT-304 and T-CERT-320 to T-CERT-322
    give product texts."""
    identity = importlib.import_module("skellycam.core.camera.identity")
    monkeypatch.setattr(identity, "model_product", lambda device, private_terms=(): None)


@pytest.fixture(autouse=True)
def no_private_terms_of_the_machine(monkeypatch):
    run = importlib.import_module("skellycam.core.certify.run")
    monkeypatch.setattr(run, "_private_terms", lambda: ())  # a renamed product call fails each test


@pytest.fixture(autouse=True)
def no_progress_gap(monkeypatch):
    """9.6: no certify test waits the real gap between two progress messages (`PROGRESS_GAP_S`). T-CERT-17 sets the
    real value back. The fixture gives the real value."""
    run = importlib.import_module("skellycam.core.certify.run")
    real = run.PROGRESS_GAP_S
    monkeypatch.setattr(run, "PROGRESS_GAP_S", 0.0)
    return real


@pytest.fixture(autouse=True)
def fake_jpeg_encode_rate(monkeypatch):
    """The rows `system:jpeg-encode-rate:...` (3.6.2 [new checks Q6]) of a CPU encoder that keeps up. The answer has
    only the rows of `keys` (quick asks for "30" only)."""
    encoder = importlib.import_module("skellycam.core.camera.capture.encoder")
    calls = []

    def check(*args, keys=None, **kwargs):
        calls.append((args, keys))
        answer = rate_answer()
        answer["rows"] = {k: v for k, v in answer["rows"].items() if keys is None or k in keys}
        return answer

    monkeypatch.setattr(encoder, "check_jpeg_encode_rate", check)  # a renamed or removed product call fails each test
    return calls


@pytest.fixture(autouse=True)
def fake_disk_check(monkeypatch, request):
    """The row `system:disk` of full (3.6.11 [new checks Q2]) writes no test recording in a certify test: the fake
    gives a pass row of a fast SSD at once. `test_certify_disk.py` keeps the real call."""
    disk = importlib.import_module("skellycam.core.certify.disk")
    calls = []
    if request.module.__name__.endswith("test_certify_disk"):
        return calls

    def check(folder, loads, **kwargs):
        calls.append(list(loads))
        return (dict(name="system:disk", result="pass", reason=None,
                     numbers=dict(file_system=None, cameras=len(loads), need_mb_per_s=10.0, write_mb_per_s=400.0,
                                  fsync_ms_max=2.0, give_waits=0, give_wait_ms_max=0.0, queue_high_water_s=0.0,
                                  cameras_supported=2 * len(loads))),
                dict(kind="ssd", write_mib_s=380))

    monkeypatch.setattr(disk, "disk_row", check)
    monkeypatch.setattr(disk, "disk_kind", lambda folder: "ssd")
    return calls


@pytest.fixture(autouse=True)
def no_usb_place_of_the_machine(monkeypatch):
    """No certify test reads the USB tree of the machine: the place of each camera is unknown. A test gives places
    itself."""
    usb = importlib.import_module("skellycam.core.device_detection.usb_connection")
    monkeypatch.setattr(usb, "usb_place", lambda path: usb.UsbPlace())
    return usb


@pytest.fixture
def camapp(tmp_path, monkeypatch):
    """The fake second app "CamApp" of `camapp_values.py` (specs/certify.md 22.1 item 4), in this process and in each
    spawn child (`SKELLYCAM_CERTIFY_VALUES`). Its data folder is `tmp_path`. `replace(**changes)` changes a value in
    this process only."""
    import dataclasses
    from skellycam.certify_app import app as shared
    from skellycam.tests.certify import camapp_values
    cameras = {"detected": True}
    manager = camapp_values.stand_in_manager()
    monkeypatch.setenv("SKELLYCAM_CERTIFY_VALUES", camapp_values.__name__)
    monkeypatch.setenv("CAMAPP_DATA_FOLDER", str(tmp_path))
    # A relay address: with none, certify is off and nothing locks.
    monkeypatch.setenv("CAMAPP_CERTIFY_RELAY_URL", "https://relay.example.test/certify")
    monkeypatch.setattr(shared, "_app", camapp_values.certify_app(lambda: tmp_path, manager, cameras))
    return SimpleNamespace(values=shared._app, cameras=cameras, manager=manager, folder=tmp_path,
                           replace=lambda **changes: monkeypatch.setattr(shared, "_app",
                                                                         dataclasses.replace(shared._app, **changes)))
