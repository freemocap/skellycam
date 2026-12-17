# 2S74 — Choices of the flaky-tests lane: T-RING-15 and T-RING-42 in a child process, T-PLAY-41 waits for a drawn tile, T-RING-36 split, T-RING-12 not changed

**Status:** absorbed into [`specs/frame-ring.md#12-test-list`](../../specs/frame-ring.md#12-test-list), [`specs/player.md#123-test-list`](../../specs/player.md#123-test-list), [`skellycam/tests/frame_ring/test_write_read.py`](../../skellycam/tests/frame_ring/test_write_read.py), [`skellycam/tests/frame_ring/test_bgr_ring.py`](../../skellycam/tests/frame_ring/test_bgr_ring.py), [`skellycam/tests/frame_ring/test_concurrency.py`](../../skellycam/tests/frame_ring/test_concurrency.py), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **T-RING-15 and T-RING-42.** The 10 warm-up writes and the 1,000 traced writes run in a `spawn` child process
   (`ring_children.traced_writes`). The child gives the worst peak, the memory that stays and its count of
   threads. The test asserts the same two limits as before (peak under 1,024 bytes, under 1,000 × 1,024 bytes
   that stay). It also asserts that the child has one thread. T-RING-42 reads frame 1009 after the child ends,
   in place of frame 9 after the warm-up. Both reads check that a written BGR frame reads back.
2. **T-PLAY-41.** The poll waits for `{camera, position: 0, black: false}`. The quadrant checks of the matched
   reading do not change.
3. **T-RING-36.** The reader-kill case splits as T-RING-12
   ([ADR-TG83](TG83-decision-of-the-user-on-the-t-ring-36-writer-p99.md), Q960). The run is the helper
   `_bgr_reader_killed_run`. The lock guard (`test_a_killed_process_keeps_the_lock_of_a_shared_value`) reads the
   source of that helper. Each test runs its own reader-kill run, as T-RING-12 does (no `one_run`).
4. **T-RING-12.** No change. The failure ("writer p99 396.4 us before, 455.4 us after") came from a review run
   with no `-m "not pace"` on a loaded machine. A `pace` test is strict and meant for an idle machine (Q619). The
   selection was at fault, not the test.

## Reason

1. `tracemalloc` counts the blocks of each thread of its process. `zlib.crc32` of the write releases the GIL, so
   another thread can run inside the window of a write. Four `TestWorkerRegistry` tests of
   `skellycam/tests/camera_group/test_worker_lifecycle.py` do not shut down their `WorkerRegistry`, so 4
   `WorkerRegistry-Heartbeat` threads run for the rest of the session. A beat in the window of a write added its
   blocks to the peak. A child process has only its own thread, so the test measures the write, at the same limit.
2. `openPlayer` of the harness returns before the first draw. A tile that is not drawn is black. A black tile reads
   as camera 0, position 0: the barcode of the first camera of `rotations`. The poll matched at once, and the
   quadrants were black: "rotation 0 quadrant 0: 0,0,0", the text of the Linux CI failure.
3. Q960 of the user.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, Electron 45.3.4 harness, 2026-12-02. The probes and the run
scripts are local; they are not committed.

- T-RING-42 alone, peak of each of 1,000 writes: 836 to 868 bytes. With a test thread that allocates 1,100 bytes in
  a loop: 1,701 bytes at each write.
- Selection of the failure (camera_group, server, frame_ring and four capture files, `-m "not pace and not
  capture_local"`), with a probe plugin: T-RING-42 failed in 3 of 3 runs (1,200, 1,200, 1,080 bytes); T-RING-15 in
  1 of 3 (1,128 bytes). No gc run was inside a window of 900 bytes or more. In the third run the plugin compared
  the heartbeat values before and after each window: each window of 900 bytes or more had a beat (3 of 3 in the
  first run, 20 of 20 recorded in 40 reruns); 11 of 40 reruns failed.
- Bisection: the failure follows only the `TestWorkerRegistry` tests that leave a heartbeat thread
  (`test_create_thread_worker`, `test_create_process_worker`, `test_alive_workers`, `test_remove_dead`). The tests
  that call `shutdown_all` do not cause it.
- Forced condition (a thread that allocates 1,100 bytes in a loop in the test process): old T-RING-15 and
  T-RING-42 failed 3 of 3 (1,729 and 1,701 bytes); new tests passed 3 of 3.
- Reduced selection (camera_group, `test_write_read.py`, `test_bgr_ring.py`, `-m "not pace and not capture_local
  and not ring_slow"`), 30 runs each: old T-RING-42 failed 22 of 30 (old T-RING-15: 0 of 30); new T-RING-15 and T-RING-42: 0 of 30.
- Mutation of the writer, a `bytearray(1024)` in `write`: new T-RING-15 and T-RING-42 fail (1,981 and 1,949
  bytes). A `bytes()` copy of the payload: T-RING-42 fails (922,441 bytes); T-RING-15 passes, because `bytes()` of
  a `bytes` payload is the same object (not a copy).
- T-PLAY-41 with a decode slowed by 300 ms in the page (a probe): the old poll failed 6 of 6 with "rotation 0
  quadrant 0: 0,0,0"; the new poll passed 6 of 6. With no probe: the old test passed 20 of 20 and the new test 20 of
  20 (the failure is not seen on this machine with no probe). Mutation, the rotation of the tile ignored
  (`ctx.rotate(0)`): the new test fails (camera 0 read where camera 1 is expected). The Linux CI cause is [NV]: the
  probe makes the same failure text, but no Linux run was observed.
- T-RING-36 reader killed, before the split, alone: 30 of 30 passed. In the selection of the failure: 4 of 4
  passed. After the split, alone: both tests passed 10 of 10. The selection of the failure
  with the new tests, no probe: 3 of 3 passed (T-RING-15 and T-RING-42 included).

## Alternatives rejected

- Shut down the registries in `test_worker_lifecycle.py` only: it removes the source that was seen, but not the
  next thread that a test leaves running. It is open work.
- Fail T-RING-42 when another thread is alive: the test then fails in each mixed run.
- A wider limit or a retry: forbidden (Q912).

## Not repeated

- A profile function on any thread (`threading.setprofile_all_threads`) instruments all code in Python 3.12 and
  later. The write then allocates 1,116 to 1,304 bytes at each call. A probe must not use it.

## Open work

See [open-work.md](../open-work.md).
