"""T-RING-50 and T-RING-51 (specs/frame-ring.md, 5.4, 6.2, 10 and item 69; ADR-804D, Q1008).

A store into the block is one copy of the value. `struct.pack_into` into the block is not one store: CPython first
writes zeros over the field (`s_pack_internal`, `Modules/_struct.c`), so a reader in another process can load 0. A
load of `head == 0` made T-RING-14 fail on CI run 46458920023 with `NOT_YET_WRITTEN`.
"""
import ast
import struct
import time
from pathlib import Path

import numpy as np
import pytest

from skellycam.tests.frame_ring import ring_children
from skellycam.tests.frame_ring.ring_spec import (
    RING_MODULE,
    TABLE_OFFSET,
    WAIT_TIMEOUT_S,
    open_raw,
    parse_ring_header,
    raw_head,
    ring,
    synthetic_payload,
    write_kwargs,
)

STORE_SECONDS = 2.0
# field: (offset, struct code). Slot 0 of a ring of 2 slots gets a W2 store at every second frame.
FIELDS = {"head": (128, "<q"), "slot 0 frame_number": (TABLE_OFFSET, "<q"), "frames_committed": (192, "<Q")}
RING_PACKAGE = Path(__file__).resolve().parents[2].joinpath(*RING_MODULE.split(".")[1:])
PRIVATE_BUFFERS = {"self._header", "header"}  # the only targets of `pack_into` in the ring package


@pytest.mark.ring_portable
@pytest.mark.ring_slow
@pytest.mark.parametrize("field", list(FIELDS))
def test_t_ring_50_one_store_for_each_field(cleanup, spawn, procs, field):
    """T-RING-50: an unthrottled writer process with 2 kB frames on a ring of 2 slots; the reader loads one field in
    a loop for STORE_SECONDS. `head` and `frames_committed` never go back; the `frame_number` of slot 0 is never 0
    after the writer passed frame 2 (0 is what a zero-fill store shows)."""
    fr = ring()
    creator = cleanup.own(fr.FrameRingCreator.create(
        camera_id="store", camera_index=0, pixel_format=fr.PixelFormat.JPEG, width=640, height=480,
        fps_num=60, fps_den=1, history_s=0.01))
    shm = cleanup.handle(open_raw(creator.name))
    assert parse_ring_header(shm.buf)["slot_count"] == 2
    offset, code = FIELDS[field]
    load = struct.Struct(code).unpack_from
    monotonic = field != "slot 0 frame_number"
    stop, ready = spawn.Event(), spawn.Event()
    process = spawn.Process(target=ring_children.lap_writer, args=(creator.name, 2000, stop, ready), daemon=True)
    procs.append(process)
    process.start()
    assert ready.wait(WAIT_TIMEOUT_S), "timed out: writer ready"
    deadline = time.monotonic() + WAIT_TIMEOUT_S
    while raw_head(shm) < 2:
        assert time.monotonic() < deadline, "the writer did not pass frame 2"
        time.sleep(0.001)
    buf = shm.buf
    last = load(buf, offset)[0]
    end = time.monotonic() + STORE_SECONDS
    try:
        while time.monotonic() < end:
            for _ in range(10_000):
                value = load(buf, offset)[0]
                if monotonic:
                    assert value >= last, f"{field} went back from {last} to {value}"
                else:
                    assert value != 0, f"{field} read 0 after frame {last}"
                last = value
    finally:
        stop.set()
    assert raw_head(shm) > 100, "the writer did not run"


@pytest.mark.ring_portable
def test_t_ring_51_no_zero_fill_store_into_the_block():
    """T-RING-51, first part: no `pack_into` in the ring package writes into the block. A field is stored through a
    typed `memoryview`; a slot or ring header is packed in a private buffer and copied with one slice assignment."""
    paths = sorted(RING_PACKAGE.glob("*.py"))
    assert len(paths) >= 5, RING_PACKAGE
    offenders = []
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "pack_into":
                is_module_call = isinstance(node.func.value, ast.Name) and node.func.value.id == "struct"
                target = ast.unparse(node.args[1 if is_module_call else 0])
                if target not in PRIVATE_BUFFERS:
                    offenders.append(f"{path.name}:{node.lineno} pack_into({target}, ...)")
    assert not offenders, offenders


@pytest.mark.ring_portable
@pytest.mark.parametrize("bgr", [False, True], ids=["JPEG", "BGR"])
def test_t_ring_51_close_releases_each_view(bgr):
    """T-RING-51, second part: after writes of each kind (a frame, a flagged frame, a skip, the skip count), `close()`
    of the writer and `close_and_unlink()` of the creator raise nothing. A view that is not released makes the
    close of the block raise `BufferError`. No cleanup fixture here: it would hide that error."""
    fr = ring()
    creator = fr.FrameRingCreator.create(
        camera_id="views", camera_index=0, pixel_format=fr.PixelFormat.BGR24 if bgr else fr.PixelFormat.JPEG,
        width=64, height=48, fps_num=30, fps_den=1, history_s=0.1)
    writer = fr.FrameRingWriter.attach(creator.name)
    reader = fr.FrameRingReader.attach(creator.name)
    try:
        payload = np.zeros(writer.shape, np.uint8) if bgr else synthetic_payload(0, 500)
        writer.write(payload, **write_kwargs(0))
        writer.write(None if bgr else payload, **write_kwargs(1, flags=fr.FrameFlag.CAPTURE_ERROR))
        writer.write(payload, **write_kwargs(2), newer_frame_waiting=True)
        writer.set_skipped_count(3)
        assert reader.read(0).result == fr.ReadResult.OK
        assert reader.read(1).result == fr.ReadResult.FLAGGED
        assert reader.skipped_count == 3
        head = open_raw(creator.name)
        try:
            assert raw_head(head) == 1
        finally:
            head.close()
    finally:
        reader.close()
    writer.close()
    creator.close_and_unlink()
