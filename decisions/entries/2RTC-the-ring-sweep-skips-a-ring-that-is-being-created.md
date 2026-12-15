# 2RTC — The ring sweep skips a ring that is being created

**Status:** proposed, 2026-12-15 (agent). The user approved the fix of the fault on 2026-12-15 (Q1612). The items
below are choices of the agent.

## Decision

1. `sweep_stale_rings` skips a name whose attach raises `ValueError`. It does not unlink it, and it goes on to the
   next name ([`specs/frame-ring.md` 7.7](../../specs/frame-ring.md#77-cleanup-after-a-crash)).
2. T-RING-58 tests the rule: on Linux with an empty `/dev/shm/skc*` file, and on each OS with an attach that raises
   `ValueError` in a stand-in folder.
3. The readers and the writer attach a ring through `attach_ring` (`layout.py`). They keep their behaviour. They get
   a name only after `FrameRingCreator.create` has written the header, so the race of the sweep does not apply to
   them.

## Reason

- A creator calls `shm_open` and then `ftruncate`. Between the two calls, the file in `/dev/shm` has size 0. The
  attach of the sweep then raises `ValueError: cannot mmap an empty file` (CPython `SharedMemory.__init__` calls
  `mmap.mmap` with the size of the file). The sweep caught only `FileNotFoundError`, so `CameraGroup.start` failed
  and the apply request returned 500.
- A ring that is being created has a live creator, so it is never stale. The sweep already skips a ring with no
  `magic` yet, the next step of the same creation.
- The race occurs when two processes on one Linux machine create rings: two pytest-xdist workers, two SkellyCam
  servers, or SkellyCam and FreeMoCap.

## Evidence

A CI trial run with 4 pytest-xdist workers on ubuntu-24.04:
`test_opencv_source.py::test_t_cap_100_one_rate_rule_on_requested_rates` failed with
`{"detail":"cannot mmap an empty file"}`. The traceback ends in the attach of `sweep_stale_rings` (`lifecycle.py`).
CPython 3.13 `multiprocessing/shared_memory.py` catches only `OSError` around the `mmap.mmap` call, so the
`ValueError` reaches the caller and the attach does not unlink the file.

## Alternatives rejected

- Wait and attach again. The sweep runs at the start of each session; a wait slows each start and gains nothing,
  because a live creator never leaves a stale ring.
- Skip each file of size 0 with `os.stat` before the attach. The size can change between the `stat` and the attach,
  so the attach still needs the `except`.
- Catch each exception. A fault that is not this race must still fail the start.
