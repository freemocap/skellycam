# 804D — Decision of the user on Q1008: one-copy stores in the frame ring, fixed in its own lane

**Status:** absorbed into [`specs/frame-ring.md#54-writer-steps-jpeg-frame-k-a20`](../../specs/frame-ring.md#54-writer-steps-jpeg-frame-k-a20),
[`specs/frame-ring.md#62-readk-steps-a27`](../../specs/frame-ring.md#62-readk-steps-a27),
[`specs/frame-ring.md#10-concurrency-and-platform-assumptions`](../../specs/frame-ring.md#10-concurrency-and-platform-assumptions),
[`specs/frame-ring.md#12-test-list`](../../specs/frame-ring.md#12-test-list),
[`specs/frame-ring.md#14-accepted-decisions`](../../specs/frame-ring.md#14-accepted-decisions), 2026-11-30 (commit to
dom/ring-head-store; was accepted, 2026-11-30 (user, Q1008, relayed by the supervisor; commit to dom/ring-head-store)).

## Decision

The user wrote on 2026-11-30: "Agree to Q1006-Q1008". A "yes" accepts the question as the supervisor put it:
"Fix this now in its own lane (failing test first, then the store change in the ring writer, then an independent
review)? Recommend yes." The fix as described to him: the writer stores `head`, the slot numbers and the counters
through typed memory views (one copy, no zeroing step). T-RING-14 stays as it is.

1. A store into the frame ring block is one copy of the value. `struct.pack_into` into the block is not one store,
   because CPython first writes zeros over the field.
2. The writer stores `head` (W6), the `frame_number` of a slot (W2) and each counter (W7) through a typed
   `memoryview`. The layout does not change.
3. T-RING-14 does not change.
4. The order of the work: failing tests, then the change in the writer, then an independent review.

## Reason

The words of the user, above. The diagnosis of the T-RING-14 failure on CI run 46458920023 (commit `54b9f879e`,
Windows): `read_newest` loaded `head` as 35, then `read(35)` loaded `head` as 0 and gave `NOT_YET_WRITTEN`. The
0 is the zero-fill of `struct.pack_into` (CPython 3.13 `Modules/_struct.c`, `s_pack_internal`). Item 69 of
[`specs/frame-ring.md`](../../specs/frame-ring.md#14-accepted-decisions) has the facts.
