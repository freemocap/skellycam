# ER2R — Choices of the ring head store lane (Q1008): T-RING-50 and 51, `field_view`, one store per counter

**Status:** absorbed into
[`specs/frame-ring.md#54-writer-steps-jpeg-frame-k-a20`](../../specs/frame-ring.md#54-writer-steps-jpeg-frame-k-a20),
[`specs/frame-ring.md#62-readk-steps-a27`](../../specs/frame-ring.md#62-readk-steps-a27),
[`specs/frame-ring.md#10-concurrency-and-platform-assumptions`](../../specs/frame-ring.md#10-concurrency-and-platform-assumptions),
[`specs/frame-ring.md#12-test-list`](../../specs/frame-ring.md#12-test-list),
[`specs/frame-ring.md#14-accepted-decisions`](../../specs/frame-ring.md#14-accepted-decisions), 2026-12-01 (commit to dom/absorb-3; was
accepted, 2026-12-01 (user, Q1011 of [ADR-C8DD](C8DD-decisions-of-the-user-on-the-test-layout-moves.md); commit to dom/test-layout-moves; was
proposed, 2026-11-30 (ring head store lane, from
[ADR-804D](804D-decision-of-the-user-on-q1008-one-copy-stores-in-the-frame-ring.md); commit to dom/ring-head-store))).

## Decision

The user decided the fix (ADR-804D). The lane chose these points. The user did not decide them.

1. **T-RING-50 is one test with three cases.** It loads `head`, the `frame_number` of slot 0 and
   `frames_committed` in a loop for 2 s, against an unthrottled writer process with 2 kB frames on a ring of 2
   slots. `head` and `frames_committed` must not go back. The `frame_number` of slot 0 must not be 0 after the
   writer passed frame 2, because 0 is what a zero-fill store shows. A test of the newest lookup at 60 frames/s
   (T-RING-14) is too rare to show the fault.
2. **T-RING-50 blocks.** It has the markers `ring_portable` and `ring_slow`, and not `pace`. Its rule has no
   tolerance: one wrong load fails it. It is not a time bound. `ring_portable` puts it in the arm64 job, where the
   store order is weaker. `ring_slow` marks its unthrottled writer, as for T-RING-08. CI runs it in the backend
   job (`not pace and not capture_local`).
3. **T-RING-51 parses the ring package.** Each `pack_into` call must write into `self._header` or a local
   `header`, the two private buffers. A second part opens a JPEG ring and a BGR ring, writes a frame, a flagged
   frame, a skip and the skip count, then closes the writer and the creator with no cleanup fixture. The fixture
   ignores errors, so it would hide the `BufferError` of a view that is not released.
4. **`field_view` in `layout.py`.** It gives a typed view of `count` items at an offset. `layout.py` raises
   `ImportError` at import on a big-endian CPU, because the views use the native byte order.
5. **One store for each counter that changes.** W7 stores `frames_committed`, then each flag counter whose flag is
   set, then `largest_payload_len` when it grows. A 64-byte slice copy of all eight is not used: a `memcpy` of 64
   bytes need not copy each field in one access.
6. **The creator uses the same rule before it gives out the name.** It packs the ring header in a private
   `bytearray` and copies it in one slice. It stores the -1 of each slot and `closed` through a view. No reader
   exists at creation, but one rule for the whole package keeps T-RING-51 simple.
7. **The test helper `RawRing`.** `mark_writing` and `set_head` use a typed view, because `commit()` models a
   correct writer. The creation of `RawRing` and its writes that break the rules on purpose do not change.
8. **The spec words.** 6.2 no longer names a torn `head`, and it states that `head` never goes back. The last
   bullet but one of section 10 replaces the sentence that the store size does not matter. W7 names one store
   for each counter. Item 69 holds the facts.

## Reason

Each item gives its reason.

## Evidence

The Windows 11 test machine, CPython 3.13.18, worktree `skellycam-ring14`, each run under `TIMED_LOCK`. Scripts: the throwaway scripts of the lane,
not tracked. Before = commit `df1b7628d` (tests only); after = commit `203bf3e91` (the fix).

- T-RING-50 before the fix: 25 runs, 75 of 75 cases failed (`head` and `frames_committed` went back to 0; slot 0
  read 0). Each case failed in its first second; the call took 0.47 s to 0.71 s with the spawn of the writer.
- T-RING-50 after the fix: 25 runs, 75 of 75 cases passed, 2.46 s to 2.66 s each.
- `read_newest` against an unthrottled writer with 2 kB frames, 90 s, 2 cores and 1 busy process: before,
  4,462,186 reads with 609 `NOT_YET_WRITTEN` and 371 `LAPPED`; after, 4,481,292 reads, all `OK`.
- Store primitive alone (a child stores 1, 2, 3, ... at offset 128; the parent loads), 15 s: `pack_into`,
  2,480,718 loads lower than the load before, each one 0, in 82.6 M loads; `memoryview.cast("q")`, 0 in 72.0 M.
  The earlier runs of the diagnosis: 2.88 M and 4.58 M against 0.
- Store cost in process (`timeit`, best of 5 x 10^6): `pack_into` of `head` 37.4 ns, view item 21.9 ns;
  `pack_into` of the 8 counters 126.3 ns, view item 20.9 ns for each counter that changes.
- Writer cost, `FrameRingWriter.write` in process, the old and the new class alternated in one process, median
  of 6 rounds (p50 / p99): 600 kB JPEG 330.4 / 928.7 us before, 330.8 / 834.6 us after; BGR 640x480 505.4 /
  1610.8 us before, 507.2 / 1472.3 us after; 2 kB JPEG 9.05 / 17.75 us before, 10.05 / 24.0 us after. A second
  run of 30 rounds of the 2 kB case: p50 4.80 us before, 5.40 us after. Best of `timeit` repeats of the same
  2 kB writes: 4.738 us before, 4.562 us after. The two methods do not agree for the 2 kB case; the large
  frames do not change. The machine was about 40 % slower after 14:30 than before.
- Writer-timing tests, the ring code before and after the fix alternated, 4 cycles: T-RING-12 (writer p99 after a
  reader kill, `pace`) failed 4 of 4 before and 4 of 4 after; T-RING-36 reader killed (`ring_slow`) failed 4 of 4
  before and 3 of 4 after. T-RING-23 (write p99 with four readers) passed in each of the 5 runs.
- Mutations, each undone after its run: `head` back to `pack_into` (T-RING-50 `head` and T-RING-51 fail); one
  counter back to `pack_into` (T-RING-50 `frames_committed` and T-RING-51 fail); views not released (both close
  cases of T-RING-51 fail with `BufferError`); W2 back to `pack_into` (T-RING-50 slot 0 and T-RING-51 fail);
  `closed` back to `pack_into` (T-RING-51 fails).
- T-RING-14, 100 runs after the fix: 0 failures.

## Alternatives rejected

- numpy `ndarray` views of the fields: a numpy scalar store is one copy too, but the `memoryview` is the standard
  library and its store is documented in `Objects/memoryobject.c` (`PACK_SINGLE`).
- A change of T-RING-14: the user kept it as it is (ADR-804D).
