# 59M0 — Choices of the certify test speed lane

**Status:** absorbed into [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

This entry records the choices of the lane that makes the certify tests faster
(`skellycam/tests/certify/`). The owner decisions are in
[ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md). The lane rules are in
[ADR-SE6K](SE6K-when-to-run-table-in-agents-md.md). The field `FakeScript.hang_s` is in
[ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md). No product file changes.

1. The autouse fixture `no_progress_gap` of `skellycam/tests/certify/conftest.py` sets `run.PROGRESS_GAP_S` to 0.
   It gives the real value. T-CERT-17 (`test_t_cert_03_07_17_26_...`) sets the real value back and keeps its gap
   check. The new unit test `test_t_cert_17_the_progress_waits_the_gap` sends 3 messages through `_Progress` with
   the real value: each gap is 0.095 s or more, and a progress with no callable does not wait. The owner accepted
   this patch ([ADR-J0T5, part Q1282](J0T5-decisions-of-the-user-on-the-test-speed-review.md)).
2. `_std_caller` (T-CERT-01) is a spawn child, so the autouse fakes do not reach it. The old T-CERT-01 thus started
   the real Quick Sync checks, against item 15 of
   [ADR-VTW3](VTW3-choices-of-the-quick-sync-check-in-a-child-process.md) ("no certify test starts a real check"). It puts the same fakes in place
   itself: `check_quick_sync`, `check_quick_sync_rate`, `interface_links`, `firmware_text`, `_private_terms`, and
   `PROGRESS_GAP_S` 0. The real `encoder` module is still imported, so a module-level `comtypes` import is still
   found. On Windows, a new assert checks that the row `system:quick-sync` has the `check_ms` of the fake.
   T-CAP-171 runs the real encode of the Quick Sync check, and T-CAP-244 the real rate check
   (`skellycam/tests/capture/test_quick_sync_child.py`).
3. `GRACE_S` is 0.5 in review2 N4 and T-CERT-218. No assert of these tests needs the camera process to end by
   itself. On Windows, T-CERT-218 becomes stronger: only the lookup can end the camera process before the return.
   `test_review_9` keeps the real grace of 12 s. The owner accepted this patch ([ADR-J0T5, part Q1282](J0T5-decisions-of-the-user-on-the-test-speed-review.md)).
4. T-CERT-15 keeps the real heartbeat limit of 10 s in its camera processes. The owner refused a shorter limit
   through `ChildFault` in his answer to Q1282 ([ADR-J0T5, part Q1282](J0T5-decisions-of-the-user-on-the-test-speed-review.md)).
5. T-CERT-12 and T-CERT-92 use `hang_s=1.0` ("Shorter fake hangs"). The hung camera then fails during the start-up
   of the other camera. Neither test asserts the order of the two cameras: T-CERT-12 asserts the own rows of the
   hung camera, and `assert_not_reached` reads rows and counts only.
6. T-CERT-164 (`test_t_cert_164_a_camera_wedged_in_the_session_is_not_opened`) uses a stand-in session, as
   T-CERT-172 does ("T-CERT-164 stand-in"). The stand-in gives the hung camera `opens` `fail` `hung` and the fact
   `release` `camera-wedged`. The test has no `capture_timing` marker and no Windows skip. It also asserts that the
   block creates the other camera (a `good()` script with no 1280x720 mode, so its probe ends at once), and that each block row of the hung camera is `not-run` `prior-failure`.
   T-CERT-165 does not change.
7. Event starts in place of fixed timers:
   - review2 N2: the cancel comes when the fake hang starts (`hang_started_ns`), in the hang of 5 s. A new assert
     checks that the hang started.
   - review2 N3: the cancel comes 0.2 s after the fake close starts (`closes`). The 0.2 s lets the caller read the
     `closing` fact first. `close_delay_s` stays 2.0.
   - `test_review_9`: at the first step after the result of `<label>:opens`, the clock of `run.py` (`JumpingClock`)
     jumps past the session limit. The real compare of the limit in `_drive` and the `timed-out` stop of `full` still
     run, while a step of the open camera runs.
     A new assert checks that a row has the reason `timed-out`.
   - `test_review_5_and_6` and the join of `test_review_6` do not change.
8. review2 N6 is merged into N3 ("Merge review2 N6 into N3"). Each assert of the two tests stays.
9. `test_session_child_runs_the_product_path` has only the `full` case (part 1 item 3 of ADR-J0T5).
10. Item C of the review is not built: `session.py` keeps `asyncio.to_thread(time.sleep, 1.1)` in the settings step.

## Reason

- Items 1 to 3 and 7 keep each check at the same strength or make it stronger. Items 5, 6, 8 and 9 are owner
  answers of ADR-J0T5.
- Item 10: the review said that `install_control_clock` puts the 1 s control read on the virtual clock. The code
  does not agree. `ClockQueue.get` (`capture_session.py`) calls `idle_if`, then the real `Queue.get` with the real
  timeout `CONTROL_READ_INTERVAL_S` (1.0 s, `camera_loop.py`, `_ControlThread._run`). A virtual 1.1 s passes in less
  than 1 s of real time. The value `later` of `settings-stick:holds` then comes before the next control read, and
  the thread tests no longer check that a later read keeps the value. This shortens a check without an owner answer
  (rule Q912).

## Questions for the owner

These changes shorten a check, a limit or a wait. They are not built. They wait for the answer of the owner
(rule Q912).

1. Item C: `asyncio.to_thread(self.sleep, 1.1)` at `session.py` 554. The thread tests lose the check of the
   `later` value of `settings-stick:holds` (item 10). It saves about 1 s in each thread-session test.
2. `EXIT_LIMIT_S` 5.0 to 1.0 in T-CERT-15 `no-exit` only. It saves about 4 s.
3. `close_delay_s` 2.0 to 1.0 in review2 N3. It saves about 1 s.

## Evidence

The times per file before and after are in the report of the lane to the supervisor. The baseline is the junit file
of the review at 575e31f8f.

## Alternatives rejected

- review_9 with a patched `_Stops.cause` that gives `timed-out`: the mapping of the end of the `full` limit to
  `timed-out` (a grace stop) is then not tested.
