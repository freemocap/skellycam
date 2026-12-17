# PAV9 — Choices of the session exit lane: the T-CERT-103 child case, the place of the fix, the spec text

**Status:** absorbed into [`specs/certify.md#21-processes-a`](../../specs/certify.md#21-processes-a), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **The test.** T-CERT-103 gets a third case, `child`: quick with a real session child (`run.run` with
   `source_factory=FakeSourceFactory([good()])` and no `manager`). It asserts no `session:exit` row and that the last
   `done` equals `total`. The case catches each cause that keeps the child alive after its result, not only the log
   queue. The lane did not add the same assertion to `test_session_child_runs_the_product_path` (T-CERT-32 in
   part): one case is enough to fail, and the other test keeps its own subject.
2. **The fix.** `_session_child` of [`run.py`](../../skellycam/core/certify/run.py) calls
   `create_websocket_log_queue().cancel_join_thread()` right after `configure_logging`, with the comment that cites
   `recorder.md` 9.1 item 1, as `entry_point()` of `skellycam/__main__.py` does. `create_websocket_log_queue()`
   gives the one queue of the process (a module global of `skellylogs`). The records in that queue are lost at the
   exit; nothing reads them. The console handler still writes each record.
3. **The spec.** [`certify.md`](../../specs/certify.md) 2.1 states the rule as a bullet of the processes; the row
   T-CERT-103 names the child case.
4. **The commits.** The failing test and its spec row are one commit; the fix, the 2.1 bullet and the entries are
   the next commit. The branch is merged only with both.

## Reason

1. The diagnosis proposed T-CERT-103 ("with a clean exit no `session:exit` row") for the clean case. Its thread
   session can never hang at the exit, so only a real child tests the row.
2. The same fix is in two places of the product already, with the same reason.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04, fake cameras only. A scratch pytest plugin outside the
repository recorded the `session:exit` row of each report.

- Before the fix (commit 4dbb792ed), `skellycam/tests/certify -m "not pace and not capture_local"`: 1 failed, 205
  passed, 1 xfailed, 676 s. The failure: `test_t_cert_103_the_plan_total_counts_session_exit[child-False]`,
  "the session child did not end after its result: {'name': 'session:exit', 'result': 'record-only', 'reason':
  'hung-at-exit'}".
- Before the fix, five other tests got the row `record-only` `hung-at-exit` and did not assert on it:
  `test_session_child_runs_the_product_path[quick]` and `[full]`, `test_t_cert_93_b1_...`, `test_t_cert_133_...` and
  `test_review2_n6_...`. Two cases get the row on purpose: T-CERT-15 `no-exit` and T-CERT-103 `thread-True`.
- After the fix, the same command: 206 passed, 1 xfailed, 629 s; `tools/tests`: 692 passed. Only T-CERT-15
  `no-exit` and T-CERT-103 `thread-True` got the row. Each test with a clean session child took 4 to 6 s less, for
  example `test_session_child_runs_the_product_path[quick]` 18.9 s to 13.9 s and the T-CERT-103 `child` case
  20.1 s to 16.1 s.
- The diagnosis: a scratch run with two fake cameras and a stack sampler in the child. The main thread waited in
  `Queue._finalize_join`; the feeder thread waited in `PipeConnection._send_bytes`. With the fix, `finish()` took
  0.06 s against 5.03 s.

Not verified:

- Linux and macOS [NV]: the pipe buffer is larger there (about 64 KiB against 8 KiB), so a short fake run can end
  without the fix. No run exists on these systems.
- A real camera run with the fix was not made; the lane opens no camera.

## Alternatives rejected

- The assertion only in `test_session_child_runs_the_product_path`: it does not test the `done` count of T-CERT-103.
- A unit test with a spawn child that logs more than 64 KiB: the T-CERT-103 case already fails today, and the unit
  test would test only the log queue.
- `use_file_handler`, a reader thread or no `ws_queue` in the child: each one changes more than the one line, and
  the camera processes send their records into the same queue.
