"""The camera message: T-PRV-01, T-PRV-03 and T-PRV-70 (specs/preview.md, section 3).

Fake tests. The independent parser of `preview_helpers` reads each message at the offsets of
table 3.2.
"""

import struct

import pytest

from skellycam.tests.frame_ring.ring_spec import ring
from skellycam.tests.preview.preview_helpers import (
    HEADER_SIZE, MESSAGE_FIELDS, OVERSIZE_PAYLOAD_SIZE, SPEC_EXAMPLE, SPEC_EXAMPLE_FIRST_GROUP_FRAME, FakeConnection,
    FakeRing, frame_read, manager_with, parse_camera_message, preview, running_relay, wait_for)


@pytest.mark.parametrize("case", ["example", "flagged", "oversize", "layout"])
def test_t_prv_01_pack_camera_frame(case):
    """T-PRV-01, sections 3.2, 3.3 and 7: `pack_camera_frame` for the example of 3.2; a `FLAGGED` read
    with flags 0x04 and one with `OVERSIZE`; `CAMERA_FRAME_HEADER.size` and the offset of each field.

    The example gives the bytes of 3.2, byte for byte; the flagged messages are 56 bytes with
    `jpeg_len` 0 and the ring flags; size 56; offsets of table 3.2 (version 2, ADR-AV1N)."""
    pr = preview()
    fr = ring()
    if case == "example":
        read = frame_read(fr.ReadResult.OK, 258, arrival_ns=1_000_000_007, flags=0x30, rotation=90,
                          payload=b"\xff\xd8\xff\xd9", source_frame_number=516)
        message = pr.pack_camera_frame("a1b2", read, SPEC_EXAMPLE_FIRST_GROUP_FRAME)
        assert type(message) is bytes, "one bytes object for each message (7, agent 25)"
        assert message == SPEC_EXAMPLE
    elif case in ("flagged", "oversize"):
        result, flags = (fr.ReadResult.FLAGGED, 0x04) if case == "flagged" else (fr.ReadResult.OVERSIZE, 0x01)
        read = frame_read(result, 7, arrival_ns=5_000_000_000, flags=flags, rotation=180,
                          payload_len=OVERSIZE_PAYLOAD_SIZE if case == "oversize" else 0)
        message = pr.pack_camera_frame("a1b2", read, -1)
        assert len(message) == HEADER_SIZE
        parsed = parse_camera_message(message)
        assert parsed.jpeg_len == 0 and parsed.jpeg == b""
        assert parsed.flags == flags
        assert (parsed.version, parsed.frame_number, parsed.arrival_ns, parsed.rotation_cw_deg, parsed.camera_id,
                parsed.group_frame) == (2, 7, 5_000_000_000, 180, "a1b2", -1)
    else:
        assert pr.CAMERA_FRAME_VERSION == 2
        assert isinstance(pr.CAMERA_FRAME_HEADER, struct.Struct)
        assert pr.CAMERA_FRAME_HEADER.format == "<B3xIqqII16sq"
        assert pr.CAMERA_FRAME_HEADER.size == HEADER_SIZE
        values = {"version": 0xA1, "flags": 0xA2A3A4A5, "frame_number": 0x0B0C0D0E0F101112,
                  "arrival_ns": 0x2122232425262728, "rotation_cw_deg": 0xB1B2B3B4, "jpeg_len": 0xC1C2C3C4,
                  "camera_id_raw": b"0123456789abcdef", "group_frame": 0x3132333435363738}
        packed = pr.CAMERA_FRAME_HEADER.pack(*(values[name] for _, _, name in MESSAGE_FIELDS))
        assert packed[1:4] == b"\0\0\0", "reserved bytes 1 to 3"
        for offset, code, name in MESSAGE_FIELDS:
            assert struct.unpack_from("<" + code, packed, offset)[0] == values[name], f"offset of {name}"


FLAG_CASES = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x30, 0x14]


@pytest.mark.parametrize("flags", FLAG_CASES, ids=[f"0x{f:02x}" for f in FLAG_CASES])
async def test_t_prv_03_flags_and_header_only_messages(cleanup, flags):
    """T-PRV-03, sections 3.3 and 5.3: a frame with each flag bit 0x01 to 0x20, and with 0x30 and 0x14,
    through the sender. Each message has the 32 bits of the slot; 0x10, 0x20 and 0x30 carry the JPEG;
    each frame with a bit of 0x0F has `jpeg_len` 0 and no bytes after the header.

    The flags go to the ring writer as the capture check gives them. The writer sets no other bit
    here (constant rotation)."""
    fr = ring()
    a = FakeRing(cleanup, "a1b2")
    slot_reader = a.reader()
    connection = FakeConnection(answer=True)
    async with running_relay(manager_with({"a1b2": a.reader()}), connection):
        a.write(0, flags=flags)
        await wait_for(lambda: connection.camera("a1b2"), "one camera message")
    message = connection.camera("a1b2")[0]
    slot = slot_reader.read(0)
    assert message.frame_number == 0
    assert message.flags == slot.flags == flags
    if flags & 0x0F:
        assert slot.result in (fr.ReadResult.FLAGGED, fr.ReadResult.OVERSIZE)
        assert message.jpeg_len == 0 and message.jpeg == b"" and message.length == HEADER_SIZE
    else:
        assert slot.result is fr.ReadResult.OK
        assert message.jpeg_len == len(a.payload(0)) and message.jpeg == a.payload(0)


def test_t_prv_70_group_frame_of_pack_camera_frame():
    """T-PRV-70 (1), section 3.3: `group_frame` is `first_group_frame + frame_number`, or -1 while the ring has no
    value; `frame_number` stays the ring frame number (ADR-AV1N)."""
    pr = preview()
    fr = ring()
    read = frame_read(fr.ReadResult.OK, 7, arrival_ns=5_000_000_000, payload=b"\xff\xd8\xff\xd9")
    for first, group in ((0, 7), (1000, 1007), (-1, -1)):
        parsed = parse_camera_message(pr.pack_camera_frame("a1b2", read, first))
        assert (parsed.frame_number, parsed.group_frame) == (7, group), f"first_group_frame {first}"


async def test_t_prv_70_group_frame_through_the_sender(cleanup):
    """T-PRV-70 (2) and (3), sections 3.3, 4.3 and 4.4: two rings with different ring counts and
    `first_group_frame` values give the same `group_frame` for the same group frame; a ring with no value gives -1
    until its store; a new ring under the same camera id gives the group frame of the new ring."""
    a, b, c = FakeRing(cleanup, "a1b2", tag=1), FakeRing(cleanup, "b1b2", tag=2), FakeRing(cleanup, "c1c2", tag=3)
    a.writer.set_first_group_frame(500)
    b.writer.set_first_group_frame(497)
    a.write_range(0, 5)
    b.write_range(0, 8)
    c.write_range(0, 1)
    manager = manager_with({"a1b2": a.reader(), "b1b2": b.reader(), "c1c2": c.reader()})
    connection = FakeConnection(answer=True)
    async with running_relay(manager, connection):
        await wait_for(lambda: all(connection.camera(cid) for cid in ("a1b2", "b1b2", "c1c2")), "a message of each camera")
        first_a, first_b = connection.camera("a1b2")[0], connection.camera("b1b2")[0]
        assert (first_a.frame_number, first_a.group_frame) == (5, 505)
        assert (first_b.frame_number, first_b.group_frame) == (8, 505), "the same group frame as A, another ring count"
        assert [m.group_frame for m in connection.camera("c1c2")] == [-1], "no store yet: -1"

        c.writer.set_first_group_frame(40)
        c.write(2)
        await wait_for(lambda: 2 in [m.frame_number for m in connection.camera("c1c2")], "frame 2 of C")
        assert connection.camera("c1c2")[-1].group_frame == 42

        new_a = FakeRing(cleanup, "a1b2", tag=4)
        new_a.writer.set_first_group_frame(900)
        manager.replace_reader("a1b2", new_a.reader())
        new_a.write(0)
        await wait_for(lambda: any(m.jpeg[:2] == (4).to_bytes(2, "little") for m in connection.camera("a1b2")),
                       "a frame of the new ring of A")
        message = connection.camera("a1b2")[-1]
        assert (message.frame_number, message.group_frame) == (0, 900), "the group frame of the new ring"
    old_a = [m for m in connection.camera("a1b2") if m.jpeg[:2] == (1).to_bytes(2, "little")]
    assert old_a and all(m.group_frame == 500 + m.frame_number for m in old_a)
    assert all(m.group_frame == 497 + m.frame_number for m in connection.camera("b1b2"))
