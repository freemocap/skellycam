# EZA2 — Decisions of the user on the quick-set markers and four test fixes (Q1587, Q1588)

**Status:** absorbed into
[`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code),
[`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds),
[`specs/frame-ring.md#12-test-list`](../../specs/frame-ring.md#12-test-list),
[`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run),
[`skellycam/tests/server/test_health.py`](../../skellycam/tests/server/test_health.py), 2026-12-15 (commit to
dom/accept-entries; was accepted, 2026-12-15 (user, Q1633; commit to dom/accept-entries); was proposed, 2026-12-14
(agent)). The user answered Q1587 and Q1588 "yes" on 2026-12-14, and Q1594 "yes" on 2026-12-15. The user accepted
the "Choices of the lane" by Q1633. Q1633, word for word: "Q1587, Q1588 and Q1594 are yours. The lane chose six
things, which are built and green on CI: 1 which 18 certify tests got `certify_slow`, including 4 beyond the 13 you
named; a test under 10 s gets no marker; 2 which 8 capture tests got `capture_timing`; T-CAP-276 and T-UNX-101 get
none; 3 the server tests use the real app (thread registry, no lifespan); 4 the exact test file of the docs row; 5
how the retired rows of 16.1 and 16.2 are handled; 6 the missing marker is `pace`, with the `one_run` split and the
tolerances. Yes: accept items 1–6 and mark EZA2 accepted." The user answered "Q1628 to Q1636 yes" on 2026-12-15.

## Decision

### The answers of the user

The questions came from the test speed review of 2026-12-14. Rule Q912 holds: no other test is dropped, merged or
loosened, and no wait is shorter. The questions, word for word:

- Q1587: "May the about 13 certify tests over 10 s get `certify_slow`, and the 8 real-time capture tests get
  `capture_timing`, so the quick set skips them? The full run still runs them."
- Q1588: "May a lane do four fixes? Fix the two server tests so they test the real app. Make the docs row of "When
  to run" include the test of `specs/certify-checks.yaml`. Delete the dead test file of the retired spec rows
  T-CAP-92 to 98. Add the timing marker to T-RING-38 and T-RING-44."
- Q1594 (2026-12-15), about item 6: "Two frame-ring time limits only warn on CI ... Accept the CI effect. Keep
  both time limits as `pace` tests, the same as all the other timing limits." The answer: "yes". Thus on a hosted
  runner the bounds of T-RING-38 and T-RING-44 only warn, with the margin 3 (16.1 of `specs/windows-capture.md`).

### Choices of the lane

1. **`certify_slow`.** These certify tests ran longer than 10 s on the Windows development machine and had no
   marker. They get `certify_slow` (the rule of the marker in `pyproject.toml`). The list is in the test list
   notes of [`specs/certify.md`](../../specs/certify.md) section 17: 18 cases, 300 s in the measured run. A case
   under 10 s of a parametrized test keeps no marker (`pytest.param(..., marks=...)`). The review named 13 tests.
   The run found 4 more over 10 s (T-CERT-261, T-CERT-305 `[limit]`, review 3,
   `test_session_child_a_cancel_kills_the_session_tree`). T-CERT-218 (2.8 s) stays in the quick set.
2. **`capture_timing`.** These capture tests run camera processes or real time in the quick set. They get
   `capture_timing`, as the review named them: 8 cases, 86 s in the measured run. The list is in
   [`specs/windows-capture.md`](../../specs/windows-capture.md) 16.1. T-CAP-109 `[starting]` (2.2 s) stays in the
   quick set. T-CAP-276 (4.5 s each) and T-UNX-101 (4.1 s) also start camera processes; Q1587 did not name them, so
   they keep no marker.
3. **Server tests.** `test_root_redirects_to_docs` and `test_favicon_returns_200` of
   `skellycam/tests/server/test_health.py` use the app of `create_fastapi_app` with a real `WorkerRegistry` in
   THREAD mode, and no lifespan (a `TestClient` with no `with`). They assert the 307 to `/docs` and the 200 with the
   ICO file. The light `app` fixture of `conftest.py` has no `/` and no `/favicon.ico`.
4. **Docs row.** The first row of "When to run" in `AGENTS.md` and `DOCS` of `tools/select_tests.py` add
   `skellycam/tests/certify/test_certify_check_list.py`. No other product test reads `specs/`, `skellycam-docs/`
   or `decisions/` that the row does not hold.
5. **Dead file.** `skellycam/tests/capture/test_hardware_opencv.py` is deleted. Its rows stay in
   `specs/windows-capture.md` 16.2 as retired rows. 16.1 no longer says that the tests run, and the unplug switch
   names only T-CAP-58. The counts of 16.6 and 16.7 do not change: they already left out T-CAP-92 to T-CAP-98.
6. **T-RING-38 and T-RING-44.** Both already had `ring_slow`. The missing marker is `pace` (16.1 of
   `specs/windows-capture.md`: a `pace` test holds only its bounds of time). Each splits as T-CAP-40 does: one run
   (`one_run`), a blocking test with the frame, skip, thread and call checks, and a `pace` test with the bound.
   The tolerance grows by the margin: 10 % for the p99 of T-RING-38, as T-RING-36; 0.3 of the ratio 1.3 for
   T-RING-44. `skellycam/tests/test_pace_marker.py` lists the four tests.

## Reason

The quick set runs many times a day, beside other runs. A test of 10 s or more, or a test of real time, makes it
slow and load-sensitive. The full run before a push still runs each marked test. The four fixes remove a test that
checked the wrong app, a gap in the docs row, a file of retired rows and two time bounds in blocking tests.

## Evidence

- Measured: the full run on 789a7d8e3 with `--durations=50` (pytest 9.2.0, Windows development machine, one run,
  3456 passed in 3113 s), and a run of the quick part of `skellycam/tests/certify` and six capture files with
  `--durations=0` on this branch before the markers (one run). Single runs: no spread.
- The test speed review of 2026-12-14 is a local research note; it is not tracked.

## Alternatives rejected

- `pace` on the whole of T-RING-38 and T-RING-44: the frame, skip and thread checks would leave the blocking CI
  step.
- Two runs in place of `one_run` (as T-RING-36): it doubles the time of each test.
