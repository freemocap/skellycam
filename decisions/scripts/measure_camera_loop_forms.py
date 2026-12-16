"""Evidence of ADR-8ZPD: the cost of the code forms of the camera loop that the lane compared.

Per frame or per bracket, with the beartype wrap of the product (one `@beartype` on each class and function, as
`beartype_this_package` gives):
  A. a timing bracket when the switch is off: the `if on:` pair of the loop, and a `StepSet.bracket` context manager
     that returns a shared no-op;
  B. one object per frame: none (locals), a tuple, a frozen dataclass `JpegFrame`, a slotted class;
  C. one call to a collaborator per frame (the hash check of D-11) against the inline test;
  D. one more attribute hop per frame (`self.take.writer` for `self.take_writer`).
Run: `uv run python -B decisions/scripts/measure_camera_loop_forms.py`.
"""
import sys
import time
import timeit
from dataclasses import dataclass

import beartype
from beartype import beartype as bt

import skellycam.core.capture_timings as ct  # the product module, with the product's claw active

N = 200_000
REPEAT = 9


def best_ns(stmt, globs, number=N):
    times = timeit.repeat(stmt, globals=globs, number=number, repeat=REPEAT)
    ordered = sorted(t / number * 1e9 for t in times)
    return ordered[0], ordered[len(ordered) // 2]


# ---- A. brackets ----
control = ct.TimingControl(time.perf_counter_ns)
control.on = False
steps = ct.StepSet(control, ("ring_write", "take_end"))


class _Noop:
    __slots__ = ()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


NOOP = _Noop()


@bt
class _Bracket:
    __slots__ = ("steps", "key", "t0")

    def __init__(self, steps, key: str):
        self.steps, self.key = steps, key

    def __enter__(self):
        self.t0 = self.steps.control.clock()
        return self

    def __exit__(self, *exc):
        self.steps.add(self.key, self.steps.control.clock() - self.t0)
        return False


@bt
def bracket(step_set, key: str):
    return _Bracket(step_set, key) if step_set.control.on else NOOP


class Loop:
    def __init__(self):
        self.timing, self.loop_steps = control, steps


loop = Loop()


def today_off():
    timing = loop.timing
    on = timing.on
    if on:
        t0 = timing.clock()
    x = 1
    if on:
        loop.loop_steps.add("take_end", timing.clock() - t0)
    return x


def with_bracket_off():
    with bracket(loop.loop_steps, "take_end"):
        x = 1
    return x


def nothing():
    x = 1
    return x


# ---- B. one object per frame ----
@bt
@dataclass(frozen=True)
class JpegFrame:
    payload: bytes
    delivered_len: int
    decode_payload: object
    decode_source: str


@bt
@dataclass(frozen=True, slots=True)
class JpegFrameSlots:
    payload: bytes
    delivered_len: int
    decode_payload: object
    decode_source: str


class Plain:
    __slots__ = ("payload", "delivered_len", "decode_payload", "decode_source")

    def __init__(self, payload, delivered_len, decode_payload, decode_source):
        self.payload, self.delivered_len = payload, delivered_len
        self.decode_payload, self.decode_source = decode_payload, decode_source


PAYLOAD = bytes(200_000)


def per_frame_locals():
    payload, delivered_len, decode_payload, decode_source = PAYLOAD, len(PAYLOAD), None, "JPEG"
    return payload, delivered_len


def per_frame_tuple():
    item = (PAYLOAD, len(PAYLOAD), None, "JPEG")
    payload, delivered_len, decode_payload, decode_source = item
    return payload, delivered_len


def per_frame_dataclass():
    item = JpegFrame(PAYLOAD, len(PAYLOAD), None, "JPEG")
    return item.payload, item.delivered_len, item.decode_payload, item.decode_source


def per_frame_dataclass_slots():
    item = JpegFrameSlots(PAYLOAD, len(PAYLOAD), None, "JPEG")
    return item.payload, item.delivered_len, item.decode_payload, item.decode_source


def per_frame_plain():
    item = Plain(PAYLOAD, len(PAYLOAD), None, "JPEG")
    return item.payload, item.delivered_len, item.decode_payload, item.decode_source


# ---- C. one collaborator call per frame (the hash check of D-11, 30 hashes taken: the common case) ----
@bt
class Hashes:
    def __init__(self):
        self.hashes, self.trigger = [None] * 30, "ready"

    def wanted(self, should_record: bool) -> bool:
        return len(self.hashes) < 30 and (self.trigger == "ready" or (self.trigger and should_record))


class LoopC:
    def __init__(self):
        self.hashes, self.hash_trigger, self.diag = [None] * 30, "ready", Hashes()


loop_c = LoopC()


def inline_check():
    return len(loop_c.hashes) < 30 and (loop_c.hash_trigger == "ready" or (loop_c.hash_trigger and True))


def collaborator_check():
    return loop_c.diag.wanted(True)


# ---- D. one more attribute hop per frame (TakeSink: `self.take.writer` for `self.take_writer`) ----
class Take:
    def __init__(self):
        self.writer = None


class LoopD:
    def __init__(self):
        self.take_writer, self.take = None, Take()


loop_d = LoopD()


def attr_direct():
    return loop_d.take_writer is None


def attr_hop():
    return loop_d.take.writer is None


def main():
    globs = globals()
    rows = []
    for name in ("nothing", "today_off", "with_bracket_off", "per_frame_locals", "per_frame_tuple",
                 "per_frame_dataclass", "per_frame_dataclass_slots", "per_frame_plain", "inline_check",
                 "collaborator_check", "attr_direct", "attr_hop"):
        best, median = best_ns(f"{name}()", globs)
        rows.append((name, best, median))
    print(f"python {sys.version.split()[0]}, beartype {beartype.__version__}, "
          f"N={N}, repeat={REPEAT}; ns per call: best, median of the repeats")
    for name, best, median in rows:
        print(f"{name:28s} {best:8.1f} {median:8.1f}")
    # the beartype wrap is in place: a wrong type raises
    try:
        JpegFrame("not bytes", 0, None, "JPEG")
        print("beartype check of JpegFrame: NOT active")
    except Exception as error:  # noqa: BLE001
        print(f"beartype check of JpegFrame: active ({type(error).__name__})")


if __name__ == "__main__":
    main()
