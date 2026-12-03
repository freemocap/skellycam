"""T-RING-52 to T-RING-57 (specs/frame-ring.md 3.3, 3.9 and 7.9; specs/host-api.md 4 and 5; ADR-7YBD Q1130,
design ADR-241P items 1, 3, 16 and 17).

Each ring publishes the group frame of its first frame in the ring header field `first_group_frame` (-1: not yet
known). The writer stores it one time (`FrameRingWriter.set_first_group_frame`); the reader loads it at each call of
its property `first_group_frame`. `layout_version` is 2.
"""
import dataclasses
import struct
import threading
import time
import tracemalloc

import cv2
import numpy as np
import pytest

from skellycam.tests.frame_ring import ring_children
from skellycam.tests.frame_ring.ring_spec import (
    MAGIC,
    WAIT_TIMEOUT_S,
    decode_input,
    new_ring,
    open_raw,
    parse_ring_header,
    ring,
    start_stage,
    synthetic_payload,
    write_kwargs,
)

FIELD_OFFSET = 120  # table 3.3
V = 2 ** 32 + 7  # its two halves differ: a value made of two 4-byte stores is visible


def load_field(name):
    shm = open_raw(name)
    try:
        return struct.unpack_from("<q", shm.buf, FIELD_OFFSET)[0]
    finally:
        shm.close()


@pytest.mark.ring_portable
@pytest.mark.parametrize("bgr", [False, True], ids=["JPEG", "BGR"])
def test_t_ring_52_layout_version_2_and_the_field_at_120(cleanup, bgr):
    """T-RING-52, 3.3 and 3.9: `layout_version` is 2; `first_group_frame` is an i64 at offset 120 that holds -1 at
    creation; bytes 116 to 119 are zero; `head` stays at 128."""
    fr, creator, _, _ = new_ring(cleanup, bgr=bgr)
    assert fr.LAYOUT_VERSION == 2
    assert fr.RING_HEADER_DTYPE.fields["first_group_frame"][1] == FIELD_OFFSET
    assert fr.RING_HEADER_DTYPE.fields["head"][1] == 128
    shm = cleanup.handle(open_raw(creator.name))
    header = parse_ring_header(shm.buf)
    assert header["layout_version"] == 2
    assert header["first_group_frame"] == -1
    assert bytes(shm.buf[116:120]) == bytes(4)


@pytest.mark.ring_portable
def test_t_ring_53_the_reader_refuses_a_ring_of_version_1(cleanup):
    """T-RING-53, 3.9: the new reader refuses a block whose header says version 1, with an error that names the
    magic and both versions."""
    fr, creator, _, _ = new_ring(cleanup)
    shm = cleanup.handle(open_raw(creator.name))
    struct.pack_into("<I", shm.buf, 4, 1)  # the test edits the header of a ring that no one writes
    try:
        reader = fr.FrameRingReader.attach(creator.name)
    except ValueError as error:
        text = str(error)
    else:
        reader.close()
        pytest.fail("the reader attached a ring of version 1")
    assert repr(MAGIC) in text and "1" in text and "2" in text, text


@pytest.mark.ring_portable
def test_t_ring_54_one_store_one_time(cleanup):
    """T-RING-54, 7.9: -1 is ignored, the first value of 0 or more wins, a later value is ignored; a reader attached
    before the store sees the value (it keeps no copy); a stand-in ring sets 0; `close()` releases the new view."""
    fr = ring()
    creator = fr.FrameRingCreator.create(camera_id="fgf", camera_index=7, pixel_format=fr.PixelFormat.JPEG,
                                         width=64, height=48, fps_num=30, fps_den=1, history_s=0.1)
    stand_in = fr.FrameRingCreator.create(camera_id="stand-in", camera_index=8, pixel_format=fr.PixelFormat.JPEG,
                                          width=64, height=48, fps_num=30, fps_den=1, history_s=0.1)
    writer = fr.FrameRingWriter.attach(creator.name)
    stand_in_writer = fr.FrameRingWriter.attach(stand_in.name)
    reader = fr.FrameRingReader.attach(creator.name)
    try:
        try:
            assert reader.first_group_frame == -1
            writer.set_first_group_frame(-1)
            assert reader.first_group_frame == -1
            writer.set_first_group_frame(V)
            assert reader.first_group_frame == V
            writer.set_first_group_frame(V + 1)
            writer.write(synthetic_payload(0, 300), **write_kwargs(0))
            assert reader.first_group_frame == V and load_field(creator.name) == V
            stand_in_writer.set_first_group_frame(0)
            assert load_field(stand_in.name) == 0
        finally:
            reader.close()
        writer.close()  # no cleanup fixture: a view that is not released raises BufferError here
        stand_in_writer.close()
    finally:
        creator.close_and_unlink()
        stand_in.close_and_unlink()


def test_t_ring_55_the_bgr_ring_gets_the_value_from_the_decode_thread(cleanup, stages, monkeypatch):
    """T-RING-55, 7.9 and 8.6: the BGR ring gives -1 until the decode thread writes its first frame, then the value
    of the items; BGR frame k and JPEG frame k give the same group frame; each store into the BGR ring is on the
    decode thread."""
    fr, _, jpeg_writer, jpeg_reader = new_ring(cleanup, width=64, height=48)
    _, _, bgr_writer, bgr_reader = new_ring(cleanup, width=64, height=48, camera_index=1, bgr=True)
    threads = []
    store = fr.FrameRingWriter.set_first_group_frame

    def spy(writer, value):
        if writer is bgr_writer:
            threads.append(threading.current_thread().name)
        return store(writer, value)

    monkeypatch.setattr(fr.FrameRingWriter, "set_first_group_frame", spy)
    jpeg = cv2.imencode(".jpg", np.full((48, 64, 3), 90, np.uint8))[1].tobytes()
    jpeg_writer.set_first_group_frame(V)
    assert bgr_reader.first_group_frame == -1
    stage = start_stage(stages, bgr_writer)
    for k in range(3):
        payload, flags = fr.check_jpeg(jpeg, delivered_len=len(jpeg), driver_error=False)
        jpeg_writer.write(payload, **write_kwargs(k, flags))
        item = decode_input(payload, "JPEG", k, flags)
        stage.waiting_place.put(dataclasses.replace(item, first_group_frame=V))
    deadline = time.monotonic() + WAIT_TIMEOUT_S
    while bgr_reader.read_newest().result is not fr.ReadResult.OK:
        assert time.monotonic() < deadline, "no decoded frame"
        time.sleep(0.005)
    newest = bgr_reader.read_newest()
    assert bgr_reader.first_group_frame == V
    assert bgr_reader.first_group_frame + newest.frame_number == jpeg_reader.first_group_frame + newest.frame_number
    assert threads and all(name != threading.current_thread().name for name in threads), threads


def test_t_ring_55_before_its_first_frame_the_bgr_ring_is_minus_1(cleanup):
    """T-RING-55, 7.9: a BGR ring whose decode thread wrote no frame yet still gives -1, while its JPEG ring has the
    value: a host uses the value of the JPEG ring."""
    _, _, jpeg_writer, jpeg_reader = new_ring(cleanup, width=64, height=48)
    _, _, _, bgr_reader = new_ring(cleanup, width=64, height=48, camera_index=1, bgr=True)
    jpeg_writer.set_first_group_frame(5)
    assert (jpeg_reader.first_group_frame, bgr_reader.first_group_frame) == (5, -1)


@pytest.mark.ring_portable
@pytest.mark.ring_slow
def test_t_ring_56_no_torn_value(cleanup, spawn, procs):
    """T-RING-56, 7.9 and item 69: a writer process stores -1 and V in turn through `field_view`, unthrottled; the
    reader loads the field through the property for 2 s. Each load is -1 or V: a `struct.pack_into` store would
    show its zeros (the valid value 0), and two 4-byte stores would show a mix of the halves."""
    fr, creator, _, reader = new_ring(cleanup)
    stop, ready = spawn.Event(), spawn.Event()
    process = spawn.Process(target=ring_children.group_frame_toggler, args=(creator.name, V, stop, ready),
                            daemon=True)
    procs.append(process)
    process.start()
    assert ready.wait(WAIT_TIMEOUT_S), "timed out: toggler ready"
    seen = {-1: 0, V: 0}
    end = time.monotonic() + 2.0
    try:
        while time.monotonic() < end:
            for _ in range(10_000):
                value = reader.first_group_frame
                assert value in seen, f"a torn or zero-filled value: {value}"
                seen[value] += 1
    finally:
        stop.set()
    assert seen[-1] and seen[V], f"the writer did not toggle: {seen}"


@pytest.mark.ring_portable
def test_t_ring_57_the_probe_pattern(cleanup):
    """T-RING-57, host-api.md 4: the probe pattern copies nothing when no frame is new, finds the newest frame after a
    write and after a lap, and stops on `CLOSED`."""
    fr, creator, writer, reader = new_ring(cleanup, history_s=0.1, fps_num=60)  # 6 slots
    size = 20_000
    for k in range(10):
        writer.write(synthetic_payload(k, size), **write_kwargs(k))

    def probe(last):
        check = reader.read(last + 2)
        if check.result is fr.ReadResult.CLOSED:
            return check
        if check.result is fr.ReadResult.NOT_YET_WRITTEN:
            return reader.read(last + 1)
        return reader.read_newest()

    tracemalloc.start()
    try:
        before = tracemalloc.take_snapshot()
        read = probe(9)
        after = tracemalloc.take_snapshot()
    finally:
        tracemalloc.stop()
    grown = [stat for stat in after.compare_to(before, "lineno") if stat.size_diff >= 1024]
    assert read.result is fr.ReadResult.NOT_YET_WRITTEN and read.payload is None
    assert not grown, grown
    writer.write(synthetic_payload(10, size), **write_kwargs(10))
    read = probe(9)
    assert (read.result, read.frame_number) == (fr.ReadResult.OK, 10)
    for k in range(11, 30):
        writer.write(synthetic_payload(k, size), **write_kwargs(k))
    read = probe(10)
    assert (read.result, read.frame_number) == (fr.ReadResult.OK, 29)
    creator.set_closed()
    read = probe(29)
    assert read.result is fr.ReadResult.CLOSED and read.payload is None
