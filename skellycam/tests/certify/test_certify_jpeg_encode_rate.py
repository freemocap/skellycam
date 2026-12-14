"""The CPU JPEG encode rate of certify (specs/certify.md 3.6.2, the rows `system:jpeg-encode-rate:<format>:<w>x<h>@30`,
`@60` and `:max`): the encoder `CpuJpegEncoder` and the bounded product call `check_jpeg_encode_rate`.

The tests that start a child are `capture_timing`, as the Quick Sync rate child tests are: a child start is slow under
load. They use small frames, so that each child ends in about 1 s. No test opens a camera or writes a file. The tests
keep the real `check_jpeg_encode_rate` from the import of this file, so that a fake of a certify fixture does not
replace it.
"""

import cv2
import numpy as np
import pytest

from skellycam.tests.certify.test_certify import product

ENCODER = "skellycam.core.camera.capture.encoder"
REAL_CHECK = product(ENCODER).check_jpeg_encode_rate  # before each fixture: a fake of the call cannot replace it
ROW_KEYS = {"frames_in", "frames_out", "held_max", "encode_ms_p50", "encode_ms_p99", "encode_ms_max",
            "cpu_ms_per_frame", "failure", "open_ms"}


@pytest.mark.parametrize("fmt", ["YUY2", "NV12"])
def test_the_cpu_encoder_gives_one_valid_jpeg_for_each_frame(fmt):
    """`CpuJpegEncoder` encodes a synthetic frame of the shape of 13.2 into one JPEG in the same call. The JPEG starts
    with FFD8 and ends with FFD9, and OpenCV decodes it to the frame size. `flush` gives no JPEG. A frame of the
    wrong shape raises `ValueError`."""
    encoder = product(ENCODER)
    width, height = 64, 48
    cpu = encoder.CpuJpegEncoder(fmt, width, height)
    frame = encoder._rate_frames(fmt, width, height)[0]
    assert frame.shape == encoder.raw_shape(fmt, width, height)
    jpegs = cpu.encode(frame)
    assert len(jpegs) == 1, jpegs
    assert jpegs[0][:2] == b"\xff\xd8" and jpegs[0][-2:] == b"\xff\xd9"
    image = cv2.imdecode(np.frombuffer(jpegs[0], np.uint8), cv2.IMREAD_COLOR)
    assert image is not None and image.shape == (height, width, 3)
    assert cpu.flush() == []
    with pytest.raises(ValueError):
        cpu.encode(np.zeros((height, width), np.uint8) if fmt == "YUY2" else np.zeros((height, width, 2), np.uint8))
    cpu.close()


def test_the_cpu_encoder_refuses_an_unknown_format():
    """`CpuJpegEncoder` encodes YUY2 and NV12 only: another format raises `ValueError` at the start."""
    with pytest.raises(ValueError):
        product(ENCODER).CpuJpegEncoder("RGB", 64, 48)


@pytest.mark.capture_timing  # a spawned child: slow under load
def test_check_jpeg_encode_rate_gives_the_three_rows():
    """`check_jpeg_encode_rate("YUY2", 640, 480)` gives no failure, `open_error` None and the rows "30", "60" and
    "max". Each row has all frames out, no failure and the numbers of `measure_rate` with `open_ms`. The paced rows
    give `late_frames`; the row "max" gives `fps`. The test does not check the number of late frames: that depends
    on the pace of the machine."""
    result = REAL_CHECK("YUY2", 640, 480)
    assert set(result) == {"failure", "exit_code", "open_error", "rows"}, result
    assert (result["failure"], result["exit_code"], result["open_error"]) == (None, None, None), result
    assert set(result["rows"]) == {"30", "60", "max"}, result
    counts = {key: count for key, _, count in product(ENCODER).RATE_ROWS}
    for key, row in result["rows"].items():
        assert row["failure"] is None and row["frames_out"] == row["frames_in"] == counts[key], row
        assert row["held_max"] == 0, row
        if key == "max":
            assert set(row) == ROW_KEYS | {"fps"} and row["fps"] > 0, row
        else:
            assert set(row) == ROW_KEYS | {"late_frames"} and isinstance(row["late_frames"], int), row


@pytest.mark.capture_timing  # a spawned child: slow under load
def test_check_jpeg_encode_rate_with_a_child_that_raises_or_hangs():
    """A child that raises (the format "RGB": the encoder refuses it in the child) gives `failure` `ValueError`, no
    rows and `open_error` None; the call raises nothing. A limit of 1 ms gives `failure` `timed-out`: the child cannot
    answer in that time."""
    result = REAL_CHECK("RGB", 64, 48)
    assert result == dict(failure="ValueError", exit_code=None, open_error=None, rows={}), result
    result = REAL_CHECK("NV12", 64, 48, limit_s=0.001)
    assert (result["failure"], result["open_error"], result["rows"]) == ("timed-out", None, {}), result


def test_check_jpeg_encode_rate_when_the_child_does_not_start(monkeypatch):
    """A bounded call that raises an `Exception` (the child did not start) gives `failure` as its class name; the
    call raises nothing. No child starts."""
    encoder = product(ENCODER)

    def no_start(*args, **kwargs):
        raise OSError("a fake start error")
    monkeypatch.setattr(encoder.capture_bounded, "in_child", no_start)
    assert REAL_CHECK("YUY2", 64, 48) == dict(failure="OSError", exit_code=None, open_error=None, rows={})


@pytest.mark.capture_timing  # a spawned child: slow under load
def test_check_jpeg_encode_rate_with_keys_measures_only_those_rows():
    """Quick measures only the row "30" (the two 1080p rows of quick take about 3 s): `keys=("30",)` gives only the
    row "30"."""
    result = REAL_CHECK("NV12", 640, 480, keys=("30",))
    assert result["failure"] is None and set(result["rows"]) == {"30"}, result
