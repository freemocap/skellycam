"""Step 3b: JPEG encode at capture for uncompressed modes (specs/windows-capture.md, sections 13 and
22; specs/frame-ring.md, section 8.7).

T-CAP-61 to T-CAP-67, T-CAP-70, T-CAP-71, T-CAP-89 and T-CAP-150 to T-CAP-155 (section 22.3). They run
on Windows, Linux and macOS, except T-CAP-151, which runs on Linux and macOS only. The tests come from
`dom/3bc-tests` (ADR-3WCA), ported to `dom/native-jpeg` with the choices of ADR-0Z2F.

The fake source gives synthetic YUY2 and NV12 frames (`uncompressed.synthetic_raw`). The session
tests run THREAD workers with a virtual clock (`capture_session`), and the detection result holds
the full mode list (`full_modes=True`, V1). `QuickSyncFake` replaces the Quick Sync check and
encoder of the product module `capture.encoder` (ADR-3WCA items 6 and 7). Since Q1140 live capture never
checks for Quick Sync or opens it (ADR-QT8V): T-CAP-63, T-CAP-67 and T-CAP-150 count its checks and its
encoders, which must stay 0. Thus no test needs an Intel GPU. No test measures time. The tests that Q1144
removed (T-CAP-64, T-CAP-156 to T-CAP-159, T-CAP-161) keep their rows in the spec.
"""

import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from skellycam.tests.capture.capture_session import (
    SOURCE_MODULE, CaptureApp, OpenCVFakeFactory, Spies, block_payloads, camera_key_of, capture_app, capture_logs,
    product, ready_app_steps)
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, VirtualClock
from skellycam.tests.capture.test_detection_and_modes import NATIVE_25
from skellycam.tests.capture.uncompressed import (
    Q90_TABLES, RAW_FORMATS, BgrImages, QuickSyncFake, full_range_to_bgr, is_quick_sync_jpeg, jpeg_chroma,
    jpeg_quant_tables, mean_difference, synthetic_raw, to_bgr)

W, H = 640, 480  # the size floor of 22.2 (Q887): the smallest size that a camera opens
CLOSE = "/skellycam/camera/group/close/all"
MODES_MODULE = "skellycam.core.camera.capture.modes"
CHROMA = {"YUY2": "4:2:2", "NV12": "4:2:0"}


def ring_flags():
    from skellycam.core.ipc.frame_ring import FrameFlag

    return FrameFlag


def raw_camera(fmt="YUY2", **script):
    """A fake with an MJPG and a raw type of one size and rate (the MJPG type first, so that the
    raw type is native)."""
    return FakeScript(modes=((W, H, 30, 1, "MJPG"), (W, H, 30, 1, fmt)), **script)


def detail(response):
    return json.dumps(response.json().get("detail"))


def opens(app, camera_id):
    return app.factory.logs[camera_id].opens.value


def jpeg_encoder(app, camera_id):
    """The status field `jpeg_encoder` of V3 (8.4): "quick_sync", "cv2" or None."""
    status = app.status(camera_id)
    assert "jpeg_encoder" in status, "the status has no field jpeg_encoder (V3, 8.4)"
    return status["jpeg_encoder"]


def decode(jpeg):
    image = cv2.imdecode(np.frombuffer(bytes(jpeg), np.uint8), cv2.IMREAD_COLOR)
    assert image is not None, "the payload is not a JPEG"
    return image


def record_frames(app, spies, directory, name, camera_id, frames):
    """Record until the camera writer of the take got `frames` more frames of the camera, then stop."""
    before = len(spies.of("record", camera_id))
    response = app.record_start(directory, name)
    assert response.status_code == 200, response.text
    app.wait(lambda: len(spies.of("record", camera_id)) >= before + frames, f"{frames} recorded frames")
    response = app.record_stop()
    assert response.status_code == 200, response.text


RANGE_LINE = re.compile(r"input range\W+(limited|full)\b", re.IGNORECASE)


def range_values(logs, camera_id):
    """The range decisions that the log lines of a camera give (13.3; recorder.md 6.7: the log only):
    "input range", then "limited" or "full" (ADR-0Z2F item 4)."""
    return [match.group(1).lower() for m in logs.messages()
            if camera_id in m and (match := RANGE_LINE.search(m))]


# ---------------------------------------------------------------------------
# T-CAP-61: the choice of a raw type (13.1, V2)
# ---------------------------------------------------------------------------

NATIVE_61 = (
    (1280, 720, 30, 1, "NV12"),  # synthesized: immediately before the MJPG type of the same size and rate
    (1280, 720, 30, 1, "MJPG"),
    (1280, 720, 30, 1, "YUY2"),
    (640, 480, 30, 1, "MJPG"),
    (640, 480, 30, 1, "NV12"),  # native: it comes after the MJPG type
    (1920, 1080, 30, 1, "NV12"),  # native: the MJPG type after it has another rate
    (1920, 1080, 60, 1, "MJPG"),
    # for the auto rate of V2: each size also has MJPG at 30
    (960, 540, 30, 1, "MJPG"), (960, 540, 60, 1, "YUY2"), (960, 540, 30, 1, "YUY2"),
    (800, 600, 30, 1, "MJPG"), (800, 600, 60, 1, "YUY2"), (800, 600, 30000, 1001, "YUY2"),
    (1024, 768, 30, 1, "MJPG"), (1024, 768, 24, 1, "YUY2"), (1024, 768, 60, 1, "YUY2"),
    (1600, 900, 30, 1, "MJPG"), (1600, 900, 10, 1, "YUY2"),
)


def _open_format(fmt, width, height, framerate=30.0):
    source_module = product(SOURCE_MODULE)
    fake = FakeSource(FakeScript(modes=NATIVE_61), clock=VirtualClock())
    request = source_module.CaptureRequest(camera_id="0", width=width, height=height, framerate=framerate,
                                           capture_fourcc=fmt)
    return fake, request


def test_t_cap_61_native_raw_types_are_chosen():
    """T-CAP-61, sections 13.1, 7.4 and 7.5 [D19, agent 19, V2]: request YUY2 and NV12 where the fake
    lists native and synthesized types. Native types are chosen; a synthesized NV12 is never chosen; a
    missing format fails at `set mode`. An auto rate (-1 and 0) looks at the modes of the requested
    format: 30 if it has 30, else 29.97, else its highest rate at the floor or above; with none,
    `set mode` with "no mode at 30 fps or more"."""
    source_module = product(SOURCE_MODULE)
    for fmt, width, height in (("YUY2", 1280, 720), ("NV12", 640, 480), ("NV12", 1920, 1080)):
        fake, request = _open_format(fmt, width, height)
        opened = fake.open(request)
        assert (opened.width, opened.height, opened.fps_num, opened.fps_den, opened.format) == (width, height, 30, 1, fmt)
    for fmt, width, height in (("NV12", 1280, 720), ("YUY2", 1920, 1080), ("YUY2", 640, 480)):
        fake, request = _open_format(fmt, width, height)
        with pytest.raises(source_module.CaptureFailure) as failure:
            fake.open(request)
        assert failure.value.stage == "set mode", f"{fmt} {width}x{height}"
        assert "read_sample" not in fake.log.names(), f"a stream was started for {fmt} {width}x{height}"
    for auto in (-1.0, 0.0):
        for width, height, rate in ((960, 540, (30, 1)), (800, 600, (30000, 1001)), (1024, 768, (60, 1))):
            fake, request = _open_format("YUY2", width, height, auto)
            opened = fake.open(request)
            assert (opened.format, (opened.fps_num, opened.fps_den)) == ("YUY2", rate), f"auto at {width}x{height}"
        fake, request = _open_format("YUY2", 1600, 900, auto)
        with pytest.raises(source_module.CaptureFailure) as failure:
            fake.open(request)
        assert (failure.value.stage, failure.value.reason) == ("set mode", "no mode at 30 fps or more")


# ---------------------------------------------------------------------------
# T-CAP-62: cv2.imencode, quality 90, the chroma of the source (13.2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fmt", RAW_FORMATS)
def test_t_cap_62_cv2_jpeg_has_quality_90_and_the_chroma_of_the_source(monkeypatch, fmt):
    """T-CAP-62, section 13.2 [D2, notes: Encoder settings]: YUY2 and NV12 fakes with `cv2.imencode`. The
    ring gets a q90 JPEG with the chroma of the source (4:2:2 from YUY2, 4:2:0 from NV12).

    "q90": the quantization tables equal those of a `cv2.imencode` JPEG at quality 90."""
    with capture_app(monkeypatch, [raw_camera(fmt)], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc=fmt)])
        assert app.status(camera_id)["mode"]["format"] == fmt
        app.wait(lambda: len(spies.of("jpeg", camera_id)) >= 30, "30 ring frames")
        app.client.delete(CLOSE)
    for event in spies.of("jpeg", camera_id)[:30]:
        jpeg = event["payload"]
        assert isinstance(jpeg, bytes) and jpeg[:2] == b"\xff\xd8", "the ring frame is not a JPEG"
        assert jpeg_chroma(jpeg) == CHROMA[fmt]
        assert jpeg_quant_tables(jpeg) == Q90_TABLES, "not a quality 90 JPEG"
        assert decode(jpeg).shape == (H, W, 3)


# ---------------------------------------------------------------------------
# T-CAP-63: no Quick Sync check (13.2, Q1144)
# ---------------------------------------------------------------------------

def test_t_cap_63_no_quick_sync_check_and_cv2_for_each_raw_camera(monkeypatch):
    """T-CAP-63, section 13.2 [D2, V3, U Q1140, Q1143, Q1144]: sessions with and without an uncompressed camera; count
    the Quick Sync checks. No check runs, and each uncompressed camera shows `jpeg_encoder` "cv2" (the case with no
    Quick Sync of before 2026-12-02, which had one check per app run; its Quick Sync case is removed).

    One `CaptureApp` is one app run (ADR-3WCA item 6). Three sessions: MJPG only; one YUY2 camera; two YUY2
    cameras."""
    with capture_app(monkeypatch, [raw_camera(), raw_camera()], full_modes=True) as app:
        quick_sync = QuickSyncFake(monkeypatch, available=False)
        a, b = app.factory.camera_ids
        ready_app_steps(app, [app.config(a), app.config(b)])
        assert jpeg_encoder(app, a) is None and jpeg_encoder(app, b) is None
        app.client.delete(CLOSE)
        ready_app_steps(app, [app.config(a, capture_fourcc="YUY2"), app.config(b)])
        assert (jpeg_encoder(app, a), jpeg_encoder(app, b)) == ("cv2", None)
        app.client.delete(CLOSE)
        ready_app_steps(app, [app.config(a, capture_fourcc="YUY2"), app.config(b, capture_fourcc="YUY2")])
        assert (jpeg_encoder(app, a), jpeg_encoder(app, b)) == ("cv2", "cv2")
        assert quick_sync.checks == 0, "a Quick Sync check ran"
        assert not quick_sync.encoders


# ---------------------------------------------------------------------------
# T-CAP-65: the range rule (13.3)
# ---------------------------------------------------------------------------

CHANGE_AT = 400  # the source frame from which the share outside 16 to 235 changes


@pytest.mark.parametrize(("share", "later", "expected"), [(0.005, 0.02, "limited"), (0.02, 0.0, "full")],
                         ids=["0.5 %", "2 %"])
def test_t_cap_65_range_rule(monkeypatch, tmp_path, share, later, expected):
    """T-CAP-65, section 13.3 [D21, notes: Input range]: warm-up frames with 0.5 % and 2 % of Y values
    outside 16 to 235, with the OS flag "limited". 0.5 %: limited; 2 %: full; the decision does not
    change later in the session; the log holds it (note of 2026-11-20, recorder.md 6.7).

    "Later": from source frame 400 the share changes (0.5 % to 2 %, 2 % to 0 %). The second take
    starts after that frame. "The log holds it" (ADR-0Z2F item 4): at least one line of the camera
    gives a range decision, and each one gives the expected value."""
    script = raw_camera(os_range="limited", y_outside=((0, share), (CHANGE_AT, later)))
    with capture_logs() as logs, capture_app(monkeypatch, [script], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2")])
        record_frames(app, spies, tmp_path, "take1", camera_id, 30)
        app.wait(lambda: app.factory.logs[camera_id].taken[-1] > CHANGE_AT + 30, "the change of the share")
        record_frames(app, spies, tmp_path, "take2", camera_id, 30)
    values = range_values(logs, camera_id)
    assert values, f"no log line with the input range of camera {camera_id}"
    assert all(value == expected for value in values), values


# ---------------------------------------------------------------------------
# T-CAP-66: a raw frame of the wrong length (13.2)
# ---------------------------------------------------------------------------

def test_t_cap_66_short_raw_frame_is_flagged_not_encoded(monkeypatch):
    """T-CAP-66, section 13.2 [agent 36]: a YUY2 frame that is 100 bytes short. Not encoded; slot flagged
    `CAPTURE_ERROR`. The frames after it are encoded and not flagged. With `cv2.imencode` (its Quick Sync case is
    removed, Q1144)."""
    flag = ring_flags()
    with capture_app(monkeypatch, [raw_camera()], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2")])
        app.wait(lambda: len(spies.of("jpeg", camera_id)) >= 10, "10 ring frames")
        source = app.factory.sources[camera_id]
        source.short_next()
        app.wait(lambda: source.short, "the short frame")
        short = source.short[0]
        app.wait(lambda: any(e["sfn"] > short + 10 for e in spies.of("jpeg", camera_id)), "10 frames after it")
        app.client.delete(CLOSE)
    writes = [e for e in spies.of("jpeg", camera_id) if e["sfn"] == short]
    assert len(writes) == 1 and writes[0]["flags"] & flag.CAPTURE_ERROR, writes
    after = [e for e in spies.of("jpeg", camera_id) if e["sfn"] > short]
    assert after and not any(e["flags"] & flag.CAPTURE_ERROR for e in after)
    assert all(decode(e["payload"]).shape == (H, W, 3) for e in after), "a frame after the short one is no JPEG"


def test_a_short_raw_frame_goes_to_the_decode_stage_raw(monkeypatch):
    """Section 13.2 (ADR-8ZPD item 7): with the BGR ring on, the short YUY2 frame of T-CAP-66 goes to the decode stage
    as it came (no BGR image exists), with its format and the input range of the open (here "full", from the config)."""
    from skellycam.tests.capture.capture_session import digest

    with capture_app(monkeypatch, [raw_camera()], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2", bgr_ring=True, input_range="full")])
        app.wait(lambda: len(spies.of("bgr_put")) >= 10, "10 decode inputs")
        source = app.factory.sources[camera_id]
        source.short_next()
        app.wait(lambda: source.short, "the short frame")
        short = source.short[0]
        app.wait(lambda: any(e["sfn"] > short for e in spies.of("bgr_put")), "a decode input after it")
        app.client.delete(CLOSE)
    puts = {e["sfn"]: e for e in spies.of("bgr_put")}
    assert (puts[short]["source"], puts[short]["full_range"]) == ("YUY2", True), puts[short]
    assert puts[short]["hash"] == digest(synthetic_raw("YUY2", W, H).reshape(-1)[:-100])
    assert puts[min(sfn for sfn in puts if sfn > short)]["source"] == "BGR"


# ---------------------------------------------------------------------------
# T-CAP-67: the recorder gets the encoded JPEG (13.2)
# ---------------------------------------------------------------------------

def test_t_cap_67_recorder_gets_the_encoded_jpeg(monkeypatch, tmp_path):
    """T-CAP-67, section 13.2 [V3, ring 5.3, note of 2026-11-20, U Q1143, Q1144]: record in YUY2 with the BGR ring
    off. The recorder gets the encoded JPEG: the `cv2` JPEG (the Quick Sync JPEG before 2026-12-02).

    "The encoded JPEG" (ADR-0Z2F item 5): each frame that the camera writer of the take gets is a q90 JPEG with the
    chroma of the source, with the same bytes as the ring frame of the same source frame (ring 5.3); the recorded
    frame numbers have no gap; and each block of the camera file of the take is one of these JPEGs: the take is
    JPEG-MKV (Q689). The Quick Sync fake reports "available", and no frame is its JPEG."""
    with capture_app(monkeypatch, [raw_camera()], full_modes=True) as app:
        quick_sync = QuickSyncFake(monkeypatch, available=True)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2", bgr_ring=False)])
        assert jpeg_encoder(app, camera_id) == "cv2"
        record_frames(app, spies, tmp_path, "take", camera_id, 60)
        app.client.delete(CLOSE)
    assert not quick_sync.encoders, "a Quick Sync encoder opened"
    records = spies.of("record", camera_id)
    numbers = [event["frame_number"] for event in records]
    assert len(records) >= 60 and numbers == list(range(numbers[0], numbers[0] + len(numbers)))
    assert not any(is_quick_sync_jpeg(event["payload"]) for event in records), "a recorded frame is a Quick Sync JPEG"
    assert all(jpeg_chroma(e["payload"]) == "4:2:2" and jpeg_quant_tables(e["payload"]) == Q90_TABLES
               for e in records), "a recorded frame is not the q90 cv2 JPEG"
    ring = {event["sfn"]: event["hash"] for event in spies.of("jpeg", camera_id)}
    assert all(ring.get(event["sfn"]) == event["hash"] for event in records), "the recorder and the ring differ"
    blocks = block_payloads(tmp_path, camera_id)
    assert [bytes(block) for block in blocks] == [bytes(event["payload"]) for event in records], \
        "a block of the take file is not the encoded JPEG"
    assert not spies.of("bgr", camera_id), "a BGR ring was written with the BGR ring off"


# ---------------------------------------------------------------------------
# T-CAP-70, T-CAP-89: the group rules with a raw format (7.5, 13.1)
# ---------------------------------------------------------------------------

def test_t_cap_70_one_rate_rule_with_a_raw_format(monkeypatch):
    """T-CAP-70, sections 7.5 and 13.1 [D18, D19, U7]: a group with one fake in YUY2 at a mode rate of 30
    and one in MJPG at 60. The apply fails and opens no camera.

    "Fails" for the reason of the one-rate rule (`group_rate_problem` of 7.5), not because the YUY2
    request is refused (ADR-0Z2F item 6)."""
    scripts = [FakeScript(modes=((W, H, 30, 1, "MJPG"), (W, H, 30, 1, "YUY2"))),
               FakeScript(modes=((W, H, 30, 1, "MJPG"), (W, H, 60, 1, "MJPG")))]
    with capture_app(monkeypatch, scripts, full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        app.detect()
        raw, mjpg = app.factory.camera_ids
        response = app.apply([app.config(raw, capture_fourcc="YUY2", framerate=30.0),
                              app.config(mjpg, framerate=60.0)])
        assert response.status_code == 422, response.text
        assert "must have one frame rate" in detail(response) and "no YUY2 mode" not in detail(response), \
            detail(response)
        assert opens(app, raw) == opens(app, mjpg) == 0 and not app.manager.camera_groups


def test_t_cap_89_floor_of_30_fps_for_a_raw_format(monkeypatch):
    """T-CAP-89, sections 7.5 and 13.1 [U11, agent 58, V1]: a YUY2 request at 1280x720 for a fake with
    YUY2 only at 10 fps there; then at 640x480 where it has 30. The first gets 422 with "no mode at 30
    fps or more"; the second opens.

    The fake has MJPG at 30 fps at 1280x720, so the check must use the YUY2 types of `capture_modes`."""
    script = FakeScript(modes=((1280, 720, 30, 1, "MJPG"), (1280, 720, 10, 1, "YUY2"),
                               (640, 480, 30, 1, "MJPG"), (640, 480, 30, 1, "YUY2")))
    with capture_app(monkeypatch, [script], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        app.detect()
        camera_id = app.factory.camera_ids[0]
        refused = app.apply([app.config(camera_id, capture_fourcc="YUY2", framerate=30.0)])
        assert refused.status_code == 422, refused.text
        assert "no mode at 30 fps or more" in detail(refused)
        assert opens(app, camera_id) == 0 and not app.manager.camera_groups
        response = app.apply([app.config(camera_id, capture_fourcc="YUY2", framerate=30.0, width=640, height=480)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        mode = app.status(camera_id)["mode"]
        assert (mode["width"], mode["height"], mode["format"], mode["fps_num"]) == (640, 480, "YUY2", 30)


# ---------------------------------------------------------------------------
# T-CAP-71: capture_modes (7.4, V1)
# ---------------------------------------------------------------------------

# The native types of T-CAP-25, and two more: the criterion names RAW, and 7.4 lists native NV12.
NATIVE_71 = NATIVE_25 + ((800, 600, 30, 1, "NV12"), (640, 480, 30, 1, "RAW"))


def _mode(width, height, fps_num, fps_den, fmt, framerate, reason=None):
    uncompressed = fmt in ("YUY2", "NV12", "RAW")
    return {"width": width, "height": height, "fps_num": fps_num, "fps_den": fps_den, "framerate": framerate,
            "format": fmt, "uncompressed": uncompressed, "selectable": reason is None, "reason": reason}


LOW, NEVER = "below 30 fps", "never opened"
EXPECTED_71 = [
    _mode(1920, 1080, 24, 1, "MJPG", 24.0, LOW),
    _mode(1920, 1080, 10000000, 333333, "MJPG", 30.0),
    _mode(1920, 1080, 30, 1, "H264", 30.0, NEVER),
    _mode(1280, 720, 10, 1, "YUY2", 10.0, LOW),
    _mode(1280, 720, 30, 1, "MJPG", 30.0),
    _mode(1280, 720, 60, 1, "MJPG", 60.0),
    _mode(960, 960, 30, 1, "MJPG", 30.0),
    _mode(1024, 576, 15, 2, "MJPG", 7.5, LOW),
    _mode(1024, 576, 24, 1, "MJPG", 24.0, LOW),
    _mode(960, 540, 30, 1, "H264", 30.0, NEVER),
    _mode(800, 600, 30, 1, "YUY2", 30.0),
    _mode(800, 600, 30, 1, "NV12", 30.0),
    _mode(640, 480, 15, 2, "MJPG", 7.5, LOW),
    _mode(640, 480, 30000, 1001, "MJPG", 29.97),
    _mode(640, 480, 30, 1, "MJPG", 30.0),
    _mode(640, 480, 30, 1, "YUY2", 30.0),
    _mode(640, 480, 30, 1, "RAW", 30.0, NEVER),
]


def test_t_cap_71_capture_modes_json():
    """T-CAP-71, section 7.4, step 3b [V1, D4, D14, U8, U11, agent 19, agent 53]: build `capture_modes`
    from the native types of T-CAP-25. The JSON of 7.4: MJPG and YUY2 both listed, MJPG first; H.264
    and RAW `selectable: false` with "never opened"; modes below 29.97 fps `selectable: false` with
    "below 30 fps"; synthesized NV12 left out.

    Two types are added to those of T-CAP-25: a RAW type (the criterion names RAW) and a native NV12
    type. Where 7.4 does not fix the list, it follows ADR-3WCA item 2: an exact duplicate is listed one
    time; for one size, the rounded rates ascend; for one size and rounded rate, MJPG comes first, then
    the other formats in the order of the native list."""
    modes = product(MODES_MODULE)
    assert hasattr(modes, "capture_modes"), "no modes.capture_modes (V1, ADR-3WCA item 10)"
    result = modes.capture_modes([modes.NativeMode(*m) for m in NATIVE_71])
    dumped = [mode.model_dump() for mode in result]
    assert dumped == EXPECTED_71
    assert json.dumps(dumped) == json.dumps(EXPECTED_71)


# ---------------------------------------------------------------------------
# T-CAP-150, T-CAP-151: a raw request with the OpenCV and the native source, and the OpenCV detection (14.1, V4, V5)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fmt", RAW_FORMATS)
def test_t_cap_150_opencv_source_with_a_raw_request(monkeypatch, tmp_path, fmt):
    """T-CAP-150 (T-CAP-105 of `dom/3bc-tests`), sections 14.1 and 13 [V4]: the OpenCV fake with
    `capture_fourcc` YUY2 and NV12; record. No Quick Sync check runs; `jpeg_encoder` is "cv2"; each ring
    JPEG is the q90 `cv2.imencode` JPEG of an OpenCV image; no input range (ADR-0Z2F item 4: no range
    line in the log).

    "The q90 JPEG of an OpenCV image": byte-equal to `cv2.imencode` at quality 90 of an image that the
    fake gave, as T-CAP-44. The OpenCV fake runs on the virtual clock of `OpenCVFakeFactory`."""
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        with capture_logs() as logs:
            quick_sync = QuickSyncFake(monkeypatch, available=True) if _has_encoder_module() else None
            spies = Spies(monkeypatch, app)
            camera_id = factory.camera_ids[0]
            ready_app_steps(app, [app.config(camera_id, capture_fourcc=fmt)])
            assert jpeg_encoder(app, camera_id) == "cv2"
            record_frames(app, spies, tmp_path, "take", camera_id, 30)
        capture = factory.captures[camera_id]
        writes = spies.of("jpeg", camera_id)
        assert writes and all(e["hash"] in capture.jpeg_hashes for e in writes), \
            "a ring JPEG is not the q90 JPEG of an OpenCV image"
        if quick_sync is not None:
            assert quick_sync.checks == 0 and not quick_sync.encoders, "a Quick Sync check ran for the OpenCV source"
        assert not range_values(logs, camera_id), "an input range for a camera of the OpenCV source"
    finally:
        app.close()


class OwnFrameSpy:
    """Each call of `FrameEncoder.feed`: the source frame number given, and the source frame numbers that came back."""

    def __init__(self, monkeypatch):
        from skellycam.core.camera.capture.encoder import FrameEncoder

        self.calls, feed = [], FrameEncoder.feed

        def spy_feed(encoder, frame):
            out = feed(encoder, frame)
            self.calls.append((frame.source_frame_number, [item.source_frame_number for item, _, _ in out]))
            return out

        monkeypatch.setattr(FrameEncoder, "feed", spy_feed)


@pytest.mark.parametrize("fmt", RAW_FORMATS)
def test_t_cap_150_a_native_raw_camera_never_checks_or_opens_quick_sync(monkeypatch, fmt):
    """T-CAP-150, sections 13.2 and 22.2 [U Q1140, Q1143, Q1144, Q1145]: the native fake source with a YUY2 and with
    an NV12 camera, and the Quick Sync fake that reports "available". `jpeg_encoder` is "cv2"; no Quick Sync check
    runs and no Quick Sync encoder opens; each call of `feed` gives back the frame of that call (no frame held), so
    each ring frame has the source frame number of the frame read in its own pass; each ring JPEG is a q90 JPEG
    with the chroma of the source and no Quick Sync mark."""
    with capture_app(monkeypatch, [raw_camera(fmt)], full_modes=True) as app:
        quick_sync = QuickSyncFake(monkeypatch, available=True)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        feeds = OwnFrameSpy(monkeypatch)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc=fmt)])
        assert app.status(camera_id)["mode"]["format"] == fmt
        assert jpeg_encoder(app, camera_id) == "cv2"
        app.wait(lambda: len(spies.of("jpeg", camera_id)) >= 30, "30 ring frames")
        app.client.delete(CLOSE)
    assert quick_sync.checks == 0, "live capture checked for Quick Sync"
    assert not quick_sync.encoders, "live capture opened a Quick Sync encoder"
    held = [call for call in feeds.calls if call[1] != [call[0]]]
    assert feeds.calls and not held, f"a call of feed gave back another frame: {held[:5]}"
    writes = spies.of("jpeg", camera_id)
    assert [event["sfn"] for event in writes] == [given for given, _ in feeds.calls][:len(writes)]
    for event in writes[:30]:
        assert not is_quick_sync_jpeg(event["payload"])
        assert jpeg_chroma(event["payload"]) == CHROMA[fmt] and jpeg_quant_tables(event["payload"]) == Q90_TABLES


def _has_encoder_module():
    """T-CAP-150 checks that no Quick Sync check runs: without the module, none can run."""
    import importlib.util

    from skellycam.tests.capture.uncompressed import ENCODER_MODULE

    return importlib.util.find_spec(ENCODER_MODULE) is not None


@pytest.mark.skipif(sys.platform == "win32", reason="detection on Windows is Media Foundation (7.1, D11)")
def test_t_cap_151_opencv_detection_has_no_mode_list(monkeypatch):
    """T-CAP-151 (T-CAP-106 of `dom/3bc-tests`), sections 7.3, 7.4 and 14.1 [V5, agent 78]: OpenCV
    detection with a fake `cv2_enumerate_cameras`. `capture_modes` is `[]` and `supported_modes` is `[]`
    for each camera."""
    from cv2_enumerate_cameras.camera_info import CameraInfo

    import skellycam.core.device_detection.detect_cameras_devices as detection

    found = [CameraInfo(index=k, name=f"Fake camera {k}", path=f"/dev/video{2 * k}", vid=0xFEED, pid=k,
                        backend=cv2.CAP_ANY) for k in range(2)]
    monkeypatch.setattr(detection, "enumerate_cameras", lambda *args, **kwargs: list(found))
    cameras = detection.detect_available_cameras()
    assert len(cameras) == 2
    for camera in cameras:
        dumped = camera.model_dump()
        assert "capture_modes" in dumped, "the detection result has no capture_modes (V1)"
        assert dumped["capture_modes"] == [] and dumped["supported_modes"] == [], dumped


# ---------------------------------------------------------------------------
# T-CAP-152, T-CAP-153: the range of the JPEG and of the BGR ring (13.3, ring 8.7, V6)
# ---------------------------------------------------------------------------

RANGE_CASES = {"limited": (0.0, dict(os_range="limited")),
               "full": (0.02, dict(os_range="limited", y_outside=((0, 0.02),)))}
LIMIT_LEVELS = 3.0  # the largest mean absolute difference, in levels (ADR-3WCA item 12)
RANGE_PARAMS = [(fmt, available, case) for fmt in RAW_FORMATS for available in (False,) for case in RANGE_CASES]
RANGE_IDS = [f"{fmt}-{'Quick Sync' if available else 'cv2'}-{case}" for fmt, available, case in RANGE_PARAMS]


def _range_session(monkeypatch, fmt, available, case, bgr_ring):
    """One camera in `fmt` with the input of `case`; returns (spies, BGR images, camera_id, the
    full-range BGR of the source frame). A limited-range frame has its full-range BGR from the default
    conversion."""
    share, script = RANGE_CASES[case]
    with capture_app(monkeypatch, [raw_camera(fmt, **script)], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=available)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        images = BgrImages(monkeypatch)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc=fmt, bgr_ring=bgr_ring)])
        app.wait(lambda: len(spies.of("jpeg", camera_id)) >= 10 and (not bgr_ring or len(images.images) >= 10),
                 "10 ring frames")
        app.client.delete(CLOSE)
    raw = synthetic_raw(fmt, W, H, share)
    reference = to_bgr(raw, fmt) if case == "limited" else full_range_to_bgr(raw, fmt)
    return spies, images, camera_id, reference


@pytest.mark.parametrize(("fmt", "available", "case"), RANGE_PARAMS, ids=RANGE_IDS)
def test_t_cap_152_the_jpeg_is_full_range(monkeypatch, fmt, available, case):
    """T-CAP-152 (T-CAP-109 of `dom/3bc-tests`), sections 13.2 and 13.3 [V6, notes: Input range]: YUY2
    and NV12 fakes with the fake Quick Sync encoder and with `cv2.imencode`: (1) limited-range frames;
    (2) full-range frames (2 % of Y outside 16 to 235). The decoded ring JPEG equals the full-range BGR
    of the source within a mean absolute difference of 3 levels: (1) the limited-range conversion (the
    OpenCV default); (2) the full-range conversion.

    The fake Quick Sync encoder takes its input as full range, as Quick Sync does: a limited-range
    frame must get the range-expanding table first."""
    spies, _, camera_id, reference = _range_session(monkeypatch, fmt, available, case, bgr_ring=False)
    for event in spies.of("jpeg", camera_id)[:10]:
        difference = mean_difference(decode(event["payload"]), reference)
        assert difference <= LIMIT_LEVELS, f"frame {event['sfn']}: {difference:.2f} levels from the full-range BGR"


@pytest.mark.parametrize(("fmt", "available", "case"), RANGE_PARAMS, ids=RANGE_IDS)
def test_t_cap_153_bgr_ring_matches_the_jpeg(monkeypatch, fmt, available, case):
    """T-CAP-153 (T-CAP-110 of `dom/3bc-tests`), ring 8.7 and section 13.3 [V6]: as T-CAP-152, with the
    BGR ring on. The BGR ring image of each frame equals the decoded ring JPEG of the same frame within
    a mean absolute difference of 3 levels.

    With T-CAP-152, this test decides the conversion of the BGR ring: the decided range (ring 8.7) or
    the default conversion (ADR-467Z item 4); see section 22.4 of the spec."""
    spies, images, camera_id, _ = _range_session(monkeypatch, fmt, available, case, bgr_ring=True)
    jpegs = {event["sfn"]: event["payload"] for event in spies.of("jpeg", camera_id)}
    pairs = [(sfn, image) for sfn, image in images.images.items() if sfn in jpegs][:10]
    assert len(pairs) == 10, "fewer than 10 BGR ring frames with their JPEG"
    for sfn, image in pairs:
        assert image.shape == (H, W, 3)
        difference = mean_difference(image, decode(jpegs[sfn]))
        assert difference <= LIMIT_LEVELS, f"frame {sfn}: {difference:.2f} levels from its JPEG"


# ---------------------------------------------------------------------------
# T-CAP-154, T-CAP-155: a camera with no MJPG mode, and the format of a raw take (22.2, Q807, Q808)
# ---------------------------------------------------------------------------

FALLBACK_LINE = re.compile(r"no MJPG mode\b.*?\b(YUY2|NV12)\b", re.IGNORECASE)


def fallback_formats(logs, camera_id):
    """The formats that the log lines of the raw-mode open of a camera give (22.2, Q807): "no MJPG
    mode", then the opened format (ADR-N72V item 2)."""
    return [match.group(1).upper() for m in logs.messages()
            if camera_id in m and (match := FALLBACK_LINE.search(m))]


def take_capture_format(directory, camera_id, name="take"):
    """`requested.capture_format` of the camera in the capture info of a take (recorder.md 6.7)."""
    (info,) = (Path(directory) / name).glob("*_info.json")
    configs = json.loads(info.read_text(encoding="utf-8"))["camera_configs"]
    return configs[camera_key_of(directory, camera_id, name)]["requested"]["capture_format"]


# Each case: the native types at W x H (each script also has MJPG at 30 at 1280x720), the format that
# opens, and the capture format of the take; None: not checked (NV12 waits for SFF-800, Q808).
CASES_154 = {
    "MJPG below 30 and YUY2": (((W, H, 15, 1, "MJPG"), (W, H, 30, 1, "YUY2")), "YUY2", "YUYV"),
    "NV12 only": (((W, H, 30, 1, "NV12"),), "NV12", None),
    "YUY2 and NV12": (((W, H, 30, 1, "NV12"), (W, H, 30, 1, "YUY2")), "YUY2", "YUYV"),
    "MJPG at 30 kept": (((W, H, 30, 1, "MJPG"), (W, H, 30, 1, "YUY2")), "MJPG", "MJPG"),
}


@pytest.mark.parametrize("case", list(CASES_154))
def test_t_cap_154_a_camera_with_no_mjpg_mode_opens_its_raw_mode(monkeypatch, tmp_path, case):
    """T-CAP-154, section 22.2 [Q807, ADR-B95N, ADR-N72V]: an MJPG request (the default) at W x H at
    30 fps for a fake with no MJPG mode at 30 fps or more at that size, but a YUY2 or NV12 mode there. The camera
    opens the raw mode (YUY2 before NV12, ADR-N72V item 1) and reaches `ready`; one log line of the
    camera gives "no MJPG mode" and the format; each ring frame is a JPEG with the chroma of the
    source; `jpeg_encoder` is "cv2"; the take records the format of 22.2 (Q808). A camera with MJPG at
    30 there opens MJPG and logs no such line."""
    native, opened, recorded = CASES_154[case]
    script = FakeScript(modes=native + ((1280, 720, 30, 1, "MJPG"),))
    with capture_logs() as logs, capture_app(monkeypatch, [script], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, width=W, height=H, framerate=30.0, capture_fourcc="MJPG")])
        assert app.status(camera_id)["mode"]["format"] == opened
        assert jpeg_encoder(app, camera_id) == (None if opened == "MJPG" else "cv2")
        record_frames(app, spies, tmp_path, "take", camera_id, 30)
        app.client.delete(CLOSE)
    assert fallback_formats(logs, camera_id) == ([] if opened == "MJPG" else [opened])
    writes = spies.of("jpeg", camera_id)[:30]
    assert writes and all(decode(event["payload"]).shape == (H, W, 3) for event in writes)
    if opened != "MJPG":
        assert all(jpeg_chroma(event["payload"]) == CHROMA[opened] for event in writes)
    if recorded is not None:
        assert take_capture_format(tmp_path, camera_id) == recorded


def test_t_cap_155_a_yuy2_take_records_yuyv(monkeypatch, tmp_path):
    """T-CAP-155, section 22.2 [Q808]: a YUY2 request (`capture_fourcc`) records a take. Its capture
    info has `requested.capture_format` "YUYV" (SFF-800), and each block of its camera file is a
    4:2:2 JPEG."""
    with capture_app(monkeypatch, [raw_camera("YUY2")], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2")])
        record_frames(app, spies, tmp_path, "take", camera_id, 30)
        app.client.delete(CLOSE)
    assert take_capture_format(tmp_path, camera_id) == "YUYV"
    blocks = block_payloads(tmp_path, camera_id)
    assert blocks and all(jpeg_chroma(block) == "4:2:2" for block in blocks)


# ---------------------------------------------------------------------------
# T-CAP-160: the range setting and the OS flag (13.3)
# ---------------------------------------------------------------------------

RANGE_SETTINGS = {
    "setting full": (dict(input_range="full"), dict(os_range="limited"), "full"),
    "setting limited": (dict(input_range="limited"), dict(os_range="limited", y_outside=((0, 0.02),)), "limited"),
    "OS flag full": ({}, dict(os_range="full"), "full"),
}


@pytest.mark.parametrize("case", list(RANGE_SETTINGS))
def test_t_cap_160_the_range_setting_and_the_os_flag(monkeypatch, case):
    """T-CAP-160, section 13.3 [ZEK6 4]: the config `input_range` "full" or "limited" wins over the share of the
    warm-up; with "auto", the OS flag "full" and no Y value outside 16 to 235 give full range. The log line gives the
    range, and the ring JPEG is the full-range BGR of the source with that range (3 levels)."""
    config, script, expected = RANGE_SETTINGS[case]
    with capture_logs() as logs, capture_app(monkeypatch, [raw_camera(**script)], full_modes=True) as app:
        QuickSyncFake(monkeypatch, available=False)
        spies = Spies(monkeypatch, app, keep_payloads=True)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, capture_fourcc="YUY2", **config)])
        app.wait(lambda: len(spies.of("jpeg", camera_id)) >= 5, "5 ring frames")
        app.client.delete(CLOSE)
    assert range_values(logs, camera_id) == [expected]
    raw = synthetic_raw("YUY2", W, H, dict(script.get("y_outside", ((0, 0.0),)))[0])
    reference = full_range_to_bgr(raw, "YUY2") if expected == "full" else to_bgr(raw, "YUY2")
    for event in spies.of("jpeg", camera_id)[:5]:
        assert mean_difference(decode(event["payload"]), reference) <= LIMIT_LEVELS


# ---------------------------------------------------------------------------
# T-CAP-162 to T-CAP-164: the size floor of 640x480 (22.2, Q887)
# ---------------------------------------------------------------------------

NO_SIZE_MODE = "no mode of 640x360 or more"
SMALL_SIZES = ((320, 240), (424, 240), (480, 360), (600, 480), (639, 480), (640, 359))
FLOOR_MODES = (tuple((w, h, 30, 1, "MJPG") for w, h in SMALL_SIZES)
               + ((640, 480, 30, 1, "MJPG"), (640, 360, 30, 1, "MJPG"), (320, 240, 30, 1, "YUY2")))


def test_t_cap_162_modes_below_the_size_floor_are_ignored():
    """T-CAP-162, section 22.2 [U Q887, Q888, YQN1 1 to 3]: modes below 640 wide or 360 high (320x240, 424x240,
    480x360, 600x480, 639x480, 640x359) are left out of `supported_modes`, listed in `capture_modes` with the reason
    "below 640x360" (also a mode below both floors), and refused by the mode choice with "no mode of 640x360 or
    more", code `below-floor`. 640x480 and 640x360 pass. The raw-mode open of Q807 never opens a size below the
    floor."""
    modes = product(MODES_MODULE)
    source_module = product(SOURCE_MODULE)
    native = [modes.NativeMode(*m) for m in FLOOR_MODES]
    assert [m.model_dump() for m in modes.supported_modes(native)] == [
        {"width": 640, "height": 480, "framerates": [30.0]}, {"width": 640, "height": 360, "framerates": [30.0]}]
    listed = {(e.width, e.height, e.format): (e.selectable, e.reason) for e in modes.capture_modes(native)}
    assert listed[(640, 480, "MJPG")] == listed[(640, 360, "MJPG")] == (True, None)
    for width, height in SMALL_SIZES:
        assert listed[(width, height, "MJPG")] == (False, "below 640x360"), (width, height)
    assert listed[(320, 240, "YUY2")] == (False, "below 640x360")
    (both,) = modes.capture_modes([modes.NativeMode(320, 240, 15, 1, "MJPG")])
    assert (both.selectable, both.reason) == (False, "below 640x360")
    fake = FakeSource(FakeScript(modes=FLOOR_MODES), clock=VirtualClock())
    opened = fake.open(source_module.CaptureRequest(camera_id="0", width=640, height=360, framerate=30.0))
    assert (opened.width, opened.height) == (640, 360)
    for width, height in SMALL_SIZES:
        for fmt, framerate in (("MJPG", 30.0), ("MJPG", -1.0), ("YUY2", 30.0)):
            fake = FakeSource(FakeScript(modes=FLOOR_MODES), clock=VirtualClock())
            request = source_module.CaptureRequest(camera_id="0", width=width, height=height, framerate=framerate,
                                                   capture_fourcc=fmt)
            with pytest.raises(source_module.CaptureFailure) as failure:
                fake.open(request)
            assert (failure.value.stage, failure.value.reason, failure.value.code) == (
                "set mode", NO_SIZE_MODE, "below-floor"), (width, height, fmt, framerate)
            assert "read_sample" not in fake.log.names()


SMALL_REQUEST = "the requested size 320x240 is below the smallest size 640x360"


def test_t_cap_163_a_request_below_the_size_floor_gets_422(monkeypatch):
    """T-CAP-163, section 22.2 [U Q887, Q889, YQN1 3, YQN1 9]: a request for 320x240, to a fake with a mode there, gets
    HTTP 422 that says the requested size is below the floor, once, and opens no camera; also with the OpenCV
    detection data (no mode list). A camera whose modes are each below a floor (320x240 at 30 fps in MJPG and YUY2,
    640x480 at 15 fps) is not usable: a request at 640x480 gets 422 that names the size floor, with no empty mode list."""
    script = FakeScript(modes=((640, 480, 30, 1, "MJPG"), (320, 240, 30, 1, "MJPG")))
    with capture_app(monkeypatch, [script], full_modes=True) as app:
        app.detect()
        camera_id = app.factory.camera_ids[0]
        refused = app.apply([app.config(camera_id, width=320, height=240)])
        assert refused.status_code == 422 and detail(refused).count(SMALL_REQUEST) == 1, refused.text
        assert opens(app, camera_id) == 0 and not app.manager.camera_groups
    small_only = FakeScript(modes=((320, 240, 30, 1, "MJPG"), (320, 240, 30, 1, "YUY2"), (640, 480, 15, 1, "MJPG")))
    with capture_app(monkeypatch, [small_only], full_modes=True) as app:
        app.detect()
        camera_id = app.factory.camera_ids[0]
        refused = app.apply([app.config(camera_id, width=640, height=480, framerate=30.0)])
        assert refused.status_code == 422, refused.text
        assert f"camera {camera_id} has no mode of 640x360 or more at 30 fps" in detail(refused), refused.text
        assert "[]" not in detail(refused) and "no mode at 30 fps" not in detail(refused), refused.text
        assert opens(app, camera_id) == 0
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        app.detect()
        camera_id = factory.camera_ids[0]
        refused = app.apply([app.config(camera_id, width=320, height=240)])
        assert refused.status_code == 422 and SMALL_REQUEST in detail(refused), refused.text
        assert factory.opens[camera_id] == 0
    finally:
        app.close()


def test_t_cap_164_an_opencv_camera_that_reports_a_small_size_fails(monkeypatch):
    """T-CAP-164, section 14.1 [U Q887, Q889, YQN1 4]: the OpenCV fake opens and reports 320x240 for a request of
    640x480. The camera fails, stage `set mode`, code `below-floor`, reason "no mode of 640x360 or more"."""
    factory = OpenCVFakeFactory(monkeypatch)
    fake_class = factory._fake_class

    class SmallFake(fake_class):
        def __init__(self, width, height, **kwargs):
            super().__init__(320, 240, **kwargs)

        def set(self, prop_id, value):
            if prop_id in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT):
                return False  # the camera keeps its size
            return super().set(prop_id, value)

    factory._fake_class = SmallFake
    app = CaptureApp(monkeypatch, factory)
    try:
        app.detect()
        camera_id = factory.camera_ids[0]
        response = app.apply([app.config(camera_id)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "failed")
        failure = app.status(camera_id)["failure"]
        assert (failure["stage"], failure["code"], failure["reason"]) == ("set mode", "below-floor", NO_SIZE_MODE)
    finally:
        app.close()
