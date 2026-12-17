# 8QBW — Choices of the T-UNX-71 lane: the harness reads the close dict, the OpenCV source keeps the failure dict, a forced-order test

**Status:** absorbed into [`skellycam/tests/capture/test_diagnostics.py`](../../skellycam/tests/capture/test_diagnostics.py), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **The close dict.** `final_dict` of
   [`test_diagnostics.py`](../../skellycam/tests/capture/test_diagnostics.py) waits for the first dict with
   `fail_code` `stalled` and `t_close_ms` set. The fake source sets `t_close_ms` only in its close. The check of
   T-UNX-71 ([unix-capture.md](../../specs/unix-capture.md)) stays an exact equality: `decoded_by_skellycam`
   equals the count of the `cv2.imdecode` spy.
2. **The OpenCV source.** It sets no `t_close_ms`, so its call passes `close_marked=False`. `final_dict` then
   returns the first `stalled` dict, as before.
3. **The forced-order test.** `test_t_unx_71_the_failure_dict_can_miss_a_decode_and_final_dict_does_not` holds the
   decode stage after it takes a frame. The loop builds the failure dict. The close of the source then releases
   the stage and waits until it is idle. The test asserts that the failure dict is behind the spy and that the
   dict of `final_dict` equals the spy. It passes on the current product.
4. **No product change.** This lane changes no file outside `skellycam/tests/`.

## Reason

1. The BGR half of T-UNX-71 failed one time on fork CI: windows-2025, a run on 5d7a056ef, `assert 6 == 7`. The old
   `final_dict` took the first `stalled` dict. That can be the failure dict. The loop builds it in `_fail` while
   the decode stage still runs. The stage can decode one more frame after that dict, and the spy counts that
   decode. The main process keeps only the newest dict, and it reads the queue each 0.1 s. When a read falls
   between the failure dict and the close dict, the test gets the failure dict.
2. The OpenCV source counts each frame on the loop thread before the stall. Its failure dict holds the final
   count. It has no field that marks its close dict.
3. The forced order makes the race occur in each run. A test that only waits for it fails rarely.

## Consequences

- The loop builds the close dict in `CameraLoop._end` (`camera_loop.py`, about line 1119) before
  `_close_rings` stops the decode stage (about line 1136). A decode after the close dict is possible. Then the
  close dict is one behind the spy, and T-UNX-71 can still fail, rarely. This was found by reading the code. It
  was not seen in a run that was not forced.
- **Q1176, answered 2026-12-04:** must `CameraLoop._end` stop the decode stage before it builds the close dict,
  so that the last dict always holds the final decode count? Recommendation of the lane: yes. Build it test-first,
  with a design review before the build. The user agreed
  ([ADR-0TSX](0TSX-decision-of-the-user-on-the-order-of-the-close-dict-q1176.md)). The close dict now holds each
  decode (T-UNX-111), so the first item of this list no longer applies.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04. The scratch test of the old helper is local; it is not
committed.

- The old `final_dict`, word for word, under the forced order of item 3: 20 of 20 runs failed. The dict had N and
  the spy had N+2 (8 against 10 in 12 runs). The second extra decode is the frame that waited behind the held
  frame.
- The fixed helper: the two T-UNX-71 tests and the new test, 20 runs each in a shell loop: 20 of 20 passed. The
  whole `test_diagnostics.py`: 10 passed.
- The reviewer of the lane ran a forced-order test through the gap of the close dict (the decode released after
  the close dict) with the fixed helper: 10 of 10 failed, close dict N and spy N+1.
- The CI run was not repeated. That CI read the failure dict is inferred from the values 6 and 7 and from the
  code.

## Alternatives rejected

- A wider check, for example `>=` or a tolerance of one decode: it hides a lost count. Forbidden (Q912).
- Wait for `t_close_ms` in the OpenCV call too: that source never sets it, so the call times out.
- Fix the order in `CameraLoop._end` in this lane: a product change needs the answer of the owner (Q1176).
