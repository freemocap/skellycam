"""T-CERT-185: the record-only check `system:camera-links` (specs/certify.md 3.6.2; windows-capture.md 7.6 item 18,
ADR-K9S3). A fake `interface_links` gives the interface links of the camera class; the backend is patched, so the
test runs on the three systems. No test lists the real interfaces or opens a camera."""

import ctypes

import pytest

from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo
from skellycam.core.certify import check_rows
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import IDENTITY, RUN, by_name, paths, product

NOTIFY = "skellycam.core.device_detection.device_notifications"
NAME = "system:camera-links"
LINK = r"\\?\usb#vid_046d&pid_085e&mi_00#7&1&0&0000#{e5323777-f976-4f5b-9b55-b94699c46e44}\global"


@pytest.fixture
def backend(monkeypatch):
    identity = product(IDENTITY)

    def set_backend(name):
        monkeypatch.setattr(identity, "system_backend", lambda: name)
    set_backend("media-foundation")
    return set_backend


def links(monkeypatch, answer):
    """Replace the interface list of the product with `answer` (a list, or an exception to raise)."""
    def fake():
        if isinstance(answer, Exception):
            raise answer
        return list(answer)
    monkeypatch.setattr(product(NOTIFY), "interface_links", fake)


def run(tmp_path, devices, level="quick"):
    (tmp_path / "recordings").mkdir(exist_ok=True)
    return product(RUN).run(level, devices=devices, **paths(tmp_path))


def device(path):
    return CameraDeviceInfo(index=0, name="Virtual", path=path, virtual=True)  # virtual: no camera block runs


@pytest.mark.parametrize("level", ["quick", "full"])
def test_t_cert_185_the_row_counts_the_links_that_match(monkeypatch, tmp_path, backend, level):
    """T-CERT-185: the row follows `system:quick-sync`, `record-only` with no reason and no `module`; it counts the
    interface links, the links of the detection and the links of the detection that are interface links, case aside.
    It holds no link (a link can hold a serial number). With only virtual cameras quick checks nothing: no row
    [U Q1458, 3.6.1]."""
    links(monkeypatch, [LINK, r"\\?\usb#other"])
    monkeypatch.setattr(product(RUN), "_quick_sync", lambda stops: (check_rows._row(
        "system:quick-sync", "record-only", None), None))
    report = run(tmp_path, [device(LINK.upper()), device(r"\\?\usb#third")], level)
    assert_valid(report)
    names = [check["name"] for check in report["checks"]]
    if level == "quick":
        assert names == [], names
        return
    assert names[:3] == ["detect", "system:quick-sync", NAME], names
    row = by_name(report)[NAME]
    assert (row["result"], row["reason"], row.get("module")) == ("record-only", None, None), row
    assert row["numbers"] == {"interfaces": 2, "devices": 2, "matched": 1}, row
    assert "usb#" not in str(row).lower(), "no link in the row"


def test_t_cert_185_a_failed_list_and_other_systems(monkeypatch, tmp_path, backend):
    """T-CERT-185: a list that raises gives `not-run` `crashed`; with no camera the row still runs in full (quick
    checks nothing, U Q1458); on Linux and macOS there is no row."""
    links(monkeypatch, OSError("CM_Get_Device_Interface_List_SizeW returned 3"))
    monkeypatch.setattr(product(RUN), "_quick_sync", lambda stops: (check_rows._row(
        "system:quick-sync", "record-only", None), None))
    row = by_name(run(tmp_path, [], "full"))[NAME]
    assert (row["result"], row["reason"]) == ("not-run", "crashed"), row
    for name in ("v4l2", "avfoundation"):
        backend(name)
        assert NAME not in by_name(run(tmp_path, [], "full")), name


def test_t_cert_185_the_interface_list_reads_only_the_list(fake_camera_links):
    """T-CERT-185: `interface_links` asks for the present interfaces of `KSCATEGORY_VIDEO_CAMERA` (flag 0) and splits
    the double-null list into lower-case links. The fake API has only the two list functions: nothing is opened."""
    notify = product(NOTIFY)
    text = LINK.upper() + "\0" + r"\\?\USB#B" + "\0\0"
    calls = []

    class Api:
        def CM_Get_Device_Interface_List_SizeW(self, size, guid, device_id, flags):  # noqa: N802 (the Windows name)
            calls.append(("size", flags, device_id))
            size._obj.value = len(text)
            return 0

        def CM_Get_Device_Interface_ListW(self, guid, device_id, buffer, length, flags):  # noqa: N802
            calls.append(("list", flags, length))
            g = guid._obj
            assert "{%08X-%04X-%04X-%s-%s}" % (g.Data1, g.Data2, g.Data3, bytes(g.Data4[:2]).hex().upper(),
                                               bytes(g.Data4[2:]).hex().upper()) == notify.KSCATEGORY_VIDEO_CAMERA
            buffer[:len(text)] = text
            return 0

    assert fake_camera_links(api=Api()) ==[LINK, r"\\?\usb#b"]
    assert calls == [("size", 0, None), ("list", 0, len(text))]
    assert ctypes.sizeof(ctypes.c_wchar) in (2, 4)
