# HS5Q — Speed settings of the fake: `hang_s` and `warm_up_frames`

**Status:** accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md); commit to dom/answers-q1462; was proposed, 2026-12-08 (lane L4 of the test speed work)). It stays accepted: only code comments state the type `float | int | None` of item 1, the import of `opencv_rate` before the patch (item 6) and the session and recheck children of item 7. Q1290 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) answered item 10.

## Decision

This entry applies the answers "Shorter fake hangs" and "20-frame warm-up" of
[ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) to the test helpers. Only
`skellycam/tests/capture/fake_source.py` and `skellycam/tests/capture/capture_session.py` change. The call sites
are in other lanes.

1. `FakeScript.hang_s: float | int | None = None` (beartype refuses an int for a float). The hang of the fake raises its hung failure after `hang_s` seconds.
   `None` keeps the product value `BOUNDED_CALL_LIMIT_S` (5.0). `hang_s` must be above 0. The product limits do
   not change.
2. A test with a 1 s gap bound (T-CAP-40, T-CAP-82) uses `hang_s` of 1.5 s or more. A camera that the hang holds
   then stops for 1.5 s or more, and the gap bound still catches it. At 1.0 s the gap is on the bound.
3. These tests keep the 5 s hang:
   - T-CERT-151: the good camera must wait in `waiting` for the hung camera. With the 90-frame warm-up, a hang of
     about 4 s or less loses the case.
   - T-CERT-133: the hang at the close must outlast the 3.0 s join of the group close, so that the product ends
     the process. A short hang takes the `hard_end` path.
   - T-CERT-159: the 2.0 s silence limit of the probe child must end the hang.
   - review2 N2: its cancel 1.5 s after the hang must come while the hang runs.
   - T-REQ-63 and the self-test of the 5 s hang in `test_helpers.py`: they run on the virtual clock.
   - T-CAP-80: it tests the first-frame limit, not a hang.
4. `FakeSourceFactory.warm_up_frames: int | None = None`. It must be above `rate_check.WINDOW_FIRST` (6). `None`
   keeps 90. The default of `capture_app` stays 90. A test asks for the short warm-up.
5. The factory call sets `rate_check.WARM_UP_FRAMES` only in a child process
   (`multiprocessing.parent_process() is not None`), that is in a camera process. In the test process the value
   would stay for the whole session.
6. `capture_app` sets the value for THREAD workers with its monkeypatch. Before the patch, it imports
   `skellycam.core.certify.opencv_rate`, because that module copies `WARM_UP_FRAMES` at import.
7. A factory that goes to `product(RUN).run` (the certify session child) can use `warm_up_frames`. The session
   child clears its parent mark (`run.py`, `_session_child`) and does not call the factory: it gives the factory to
   `CameraGroupManager` with PROCESS workers. Each camera process calls the factory and sets the value for itself.
   The recheck child (`run.py`, `_recheck_child`) also calls the factory, but it runs no camera loop.
8. These do not get the short warm-up: a script that shapes the start (`intervals_ms`, `rate_windows`, `rate=`,
   `burst`, `drop_before_frames`, `slow_period`); a script with a fault at a frame number or a clock time that can
   fall in frames 21 to 90 or the first 3 s (`stop_after_frame`, `removed_after_frame`, `cut_off_frames`,
   `discontinuity_frames`, `exit_at="frame:N"`, `stop_at_s`, `align_ms`); a YUY2 or NV12 mode; the tests of rule
   9.2 and of the rate check.
9. For the owner: with `hang_s` of 1.0 s, T-CERT-12 and T-CERT-92 change the order of events. The hung camera
   fails during the start-up of the good camera, not after it. Neither test asserts that order.
10. For the owner: the option text "Shorter fake hangs" that the owner answered named T-CERT-151 as a test with
    a shorter hang. [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) records the answer with a
    shorter text that names no test. This entry keeps the 5 s hang for T-CERT-151 (item 3 gives the reason). The
    owner must confirm this.

## Reason

- `hang_s` is a field of the camera that hangs. The scripts already go to the camera process in the pickled
  factory, so the field needs no other path. `types=` stays for the stand-in names of the self-tests.
- The fake arrival times come from a schedule (`FakeSource._arrival`), so the start-up rate of a constant-rate
  script is exact over 14 intervals as over 84. A script that shapes the start changes the average, so item 8 keeps
  those scripts at 90.
- The camera loop reads `rate_check.WARM_UP_FRAMES` at call time (`camera_loop.py`, `_start_up`), after
  `_new_source` calls the factory in the same process.

## Evidence

- `skellycam/tests/capture/test_fake_speed_helpers.py`: 7 tests. Before the change, 6 fail with `TypeError` (no
  field `hang_s`, no field `warm_up_frames`).
- Code facts at 5ba3de7e2: the only reader of `types.BOUNDED_CALL_LIMIT_S` is `FakeSource._maybe_hang`. The
  product reads its own module constant (`bounded.py`, `camera_loop.py`, `camera_manager.py`, `encoder.py`,
  `media_foundation/`). `opencv_rate.py` copies `WARM_UP_FRAMES` at import.

## Alternatives rejected

- `short_hang_types(hang_s)`, a copy of `product_types()` with another `BOUNDED_CALL_LIMIT_S` through `types=`: it
  works, but the name of the product limit then holds a value of the fake, and it is set for each camera of the
  factory.
- The factory call sets the warm-up in each process: a THREAD test would keep 20 for the rest of the session.
