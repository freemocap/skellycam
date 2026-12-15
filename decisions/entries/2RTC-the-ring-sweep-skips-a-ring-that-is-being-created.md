# 2RTC — The ring sweep skips a ring that is being created

**Status:** proposed, 2026-12-15 (agent). The user approved the fix of the fault on 2026-12-15 (Q1612). The items
below are choices of the agent and of the review of the lane.

## Decision

1. `sweep_stale_rings` skips each name that it must not judge. It does not unlink it, and it goes on to the next
   name ([`specs/frame-ring.md` 7.7](../../specs/frame-ring.md#77-cleanup-after-a-crash)):
   - the attach raises `ValueError`: an empty file, as between the `shm_open` and the `ftruncate` of a creator;
   - the header has `magic` and `creator_pid` 0: a header torn in the middle of its copy;
   - the attach raises `PermissionError`: the 0600 ring of another user;
   - `unlink` raises `FileNotFoundError`: another sweep unlinked the stale ring first. The sweep does not return
     that name.
2. A creator that is killed between `shm_open` and the header copy leaves an empty or a zero-filled file. The sweep
   never removes it, and it stays until reboot. This lane does not fix that case.
3. T-RING-58 tests the first two skips: on Linux with an empty `/dev/shm/skc*` file, and on each OS in a stand-in
   folder. T-RING-59 tests the third and T-RING-60 the fourth, on each OS in a stand-in folder. Each stand-in test
   gives the same attach to both names, so its check that the sweep tries each name does not depend on the order of
   `os.listdir`.
4. T-RING-28 gets the marker `alone`. In a run with workers, the sweep of another worker can unlink the stale ring
   during the 1 s wait of the test. A check of "the file is gone" only would lose two checks: that the group kill
   left the segment (the tracker is dead), and that this sweep returns the name. The text of the marker `alone` in
   `pyproject.toml` gets this reason.
5. The readers and the writer attach a ring through `attach_ring` (`layout.py`). They keep their behaviour. They get
   a name only after `FrameRingCreator.create` has written the header, so these races do not apply to them.

## Reason

- A creator calls `shm_open` and then `ftruncate`. Between the two calls, the file in `/dev/shm` has size 0. The
  attach of the sweep then raises `ValueError: cannot mmap an empty file` (CPython `SharedMemory.__init__` calls
  `mmap.mmap` with the size of the file). The sweep caught only `FileNotFoundError`, so `CameraGroup.start` failed
  and the apply request returned 500.
- Two processes that sweep at one time can both find one stale ring. The second `unlink` raised
  `FileNotFoundError`, and its start failed in the same way.
- On a Linux machine with two users, the attach of the ring of the other user raises `PermissionError`, and each
  start failed. That ring is not ours to sweep. `_pid_alive` already reads `PermissionError` as alive.
- A `creator_pid` of 0 was safe only by chance: `os.kill(0, 0)` tests the process group of the caller, which is alive.
  An explicit skip does not depend on that.
- A ring that is being created normally has a live creator. A creator that dies before its header copy leaves a file
  that the sweep cannot judge. Such a file uses almost no memory, because tmpfs gives no pages to a file that nobody
  wrote.
- These races occur when two processes on one Linux machine create or sweep rings: two pytest-xdist workers, two
  SkellyCam servers, or SkellyCam and FreeMoCap.

## Evidence

A CI trial run with 4 pytest-xdist workers on ubuntu-24.04:
`test_opencv_source.py::test_t_cap_100_one_rate_rule_on_requested_rates` failed with
`{"detail":"cannot mmap an empty file"}`. The traceback ends in the attach of `sweep_stale_rings` (`lifecycle.py`).
CPython 3.13 `multiprocessing/shared_memory.py` calls `shm_open` before its `try`, and catches only `OSError` around
the `mmap.mmap` call. Thus a `ValueError` or a `PermissionError` reaches the caller, and the failed attach does not
unlink the file.

## Alternatives rejected

- Wait and attach again. The sweep runs at the start of each session; a wait slows each start, and a creator that
  died before its header copy never completes the file.
- Skip each file of size 0 with `os.stat` before the attach. The size can change between the `stat` and the attach,
  so the attach still needs the `except`.
- Catch each exception. A fault that is not one of these races must still fail the start.
- Only check that the file is gone in T-RING-28 (see item 4).
