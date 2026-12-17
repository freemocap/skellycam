# 6NQA — Choices of the build of the certify auto focus step

**Status:** absorbed into [`specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p`](../../specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p), [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-14 (commit to dom/log-q1503; was accepted, 2026-12-10 (user, Q1503 of [ADR-M778](M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md); commit to dom/log-q1503; was proposed, 2026-12-09 (agent; build lane of [ADR-C8GP](C8GP-choices-of-the-certify-auto-focus-check-spec.md)))).

## Decision

The build of [`specs/certify.md`](../../specs/certify.md) 5.4.1 follows ADR-C8GP and
[ADR-YTK3](YTK3-decisions-of-the-user-on-the-certify-auto-focus-check-q1468-to-q1471.md). These items are the places
where 5.4.1 could not be built as written. 5.4.1 marks item n as [6NQA n]. ADR-C8GP is at its size limit, so these
items are in this entry.

1. `_drive` adds 120 s (`FOCUS_STEP_S`) to its deadline at each answer `True` to `begin("<label>:auto-off:af")`.
   `_run` adds nothing for the planned rows.
2. T-CERT-293 uses no cancel: step 5 gets no answer, so the label stays in `windows` and the OpenCV block runs.
3. A camera that leaves in its own step: its B1 row is on a focus check, and its `live-at-close` is `not-run`
   `prior-failure` or `prior-check-failed`, with no progress message.
4. A camera that is not in the group (no status) gets `not-run` `prior-check-failed`. T-CERT-279 gives a camera the
   state `too_slow` with a patch of the test.
5. The fake source gets the knob `set_log`. The tests that read the close dict use PROCESS workers.
6. The step writes no row for a camera that is wedged, that left, or that is not `ready` or `too_slow` (the first two
   rows of the table of 5.4.1), and none after a camera leaves in its own step. `_fill` gives these checks the reason
   of the camera (`prior-failure` or `prior-check-failed`), and `_not_reached` puts them in the `not-reached` row of
   the camera [ADR-0Z6Q item 11].
7. An unexpected error in steps 3 or 4 does not skip step 5: the step catches it, runs step 5, and then raises it
   again. A wedged camera, a camera that left, and an apply that did not end still get no step 5.
8. `handle` of `_drive` compares the deadline at each `begin`, also with no open window: a deadline that passed
   before `begin("<label>:auto-off:af")` refuses it, so no window opens and no write comes. `FOCUS_STEP_S` is added
   one time for each label, and only for a name in the rows.
9. Before step 5 after an error, one more scan must find the camera live; when that scan raises, no step 5 comes.
   An error in that step 5 is raised `from` the first error, and the label stays in `windows`. A
   `begin("<label>:auto-off:af")` that a stop refuses in its progress call puts `current` back, so `_blame` does not
   blame it. Another check keeps `current` there.

## Reason

- Item 1: a static addition in `_run` moves the deadline of each full run with a planned row. The existing tests
  `test_review_9` (`test_certify_review.py`) and T-CERT-164 (`test_certify_opencv_rate.py`) then fail: they stop a
  full run at its deadline before the step. The camera safety stays: the time is added before the write.
- Item 2: `_run` starts the OpenCV block only when the run has no stop (10.8), so a cancel never reaches it.
- Item 3: the close step gave `pass` to `live-at-close` of a camera that left in the step. B1 gives one `fail` row,
  and the later checks of the camera are `not-run`.
- Item 4: `take_step` takes each camera that is not `ready` out of the group, and nothing later starts a rate check,
  so no camera is `too_slow` at the step today. The status read raised `KeyError` for a camera out of the group.
- Item 5: the lists of `FakeLog` are not visible across processes. With THREAD workers the last dict of a camera can
  miss its close dict (seen in about 1 run of 3 in the tests). The probable cause, read in the code by the review
  and not reproduced [NV]: `camera_loop.py` calls `cancel_join_thread()` on the diagnostics queue, and
  `CameraGroup.close` drains the queue one last time right after the joins. The feeder thread can write the close
  dict after that drain; with PROCESS workers this is possible but less frequent. The effect is a false
  `camera-focus-off` (the safe side). T-CERT-273a and T-CERT-275b can fail at random for this reason.
- Item 6: own `not-run` rows with no progress message broke the existing tests T-CERT-93 (B1) and `test_review_1`.
  They require one `not-reached` row for all the later checks of a failed camera. The reasons do not change.
- Items 7 to 9: the code reviews of the build found them. Item 9 for each check broke `test_review_9`: a time-out in
  the progress call of a check of the open camera must give a `timed-out` row. So it is for `auto-off:af` only.
  Before item 8, a time-out just before the `begin` was lost:
  the caller opened the window and added 120 s. Outside the focus step, a `begin` after the deadline now does not
  start its check; the time-out applies at once, as it does in the next pass of the loop.

## Consequences

- No product change in `skellycam/core/camera/` or `skellycam/core/camera_group/`.

## Alternatives rejected

- Item 1: a change of the two existing tests (rule Q912).
- Item 4: a product rate check after a focus write, only to make a `too_slow` camera.

## Open work

[open-work.md](../open-work.md)
