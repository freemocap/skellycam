# 4H48 — Pace the mock camera by an absolute deadline

**Status:** accepted, 2026-12-15 (user, Q1646; commit to dom/fake-rate-study; was proposed, 2026-12-15 (agent)). The
study is the answer of the user to Q1632. The question, word for word: "Q1646 (corrected) - Make the mock camera keep
its rate under load: The ring tests' mock camera (`skellycam/tests/mocks/camera_mock.py:38-46`) sleeps from the end of
its last read, so every late wake makes it slower. On this machine, with CPU load like CI on 4 CPUs, it gave 27.0 fps at
a set 30 fps, and every start-up check failed. With a deadline per frame it gave 30.00 fps at every load. The fix
changes about 6 lines: the schedule starts at the first read, and frame 1 is due one interval after it; each later frame
is due one interval after the one before; a late read doesn't sleep. `test_blocking_behavior` keeps both its bounds. No
limit, window or check changes. The `alone` markers stay, and T-CERT-256 keeps its `alone` marker. It needs a new
branch, `dom/mock-deadline`. Yes: make `dom/mock-deadline` from the integration head, change the mock with a red-first
test, run the quick set, do one review round, then merge and push under Q1624." The answer of the user, word for word:
"Q1646 yes". The user decided item 1, and items 2 to 4 as the question states them. The measurement method and the
options table of the evidence stay choices of the agent. It stays accepted: no absorb document states item 1 (a code
comment in `camera_mock.py` is not an absorb document), and the change is not built yet.

## Decision

On 2026-12-15 the user answered "Q1628 to Q1636 yes". Q1632, word for word: "Study whether the fake cameras keep their
rate under load: This is the second part of Q1625. On CI, a fake camera that is set to 30 fps delivered only 22–29 fps
under 4 workers. Two tests then failed on timing, not on a fault. The study measures the real fake rate under 1, 2 and
4 workers and asks whether a fake should pace itself by the clock. It gives a report and a proposed entry, with no
change to product code or limits. The timed runs take the test lock alone, and only outside 23:00–04:00. ➡️ Yes: make
branch `dom/fake-rate-study`, start it now, and bring back the report as a question."

The decision (option a of the [evidence](../evidence/4H48-fake-rate-under-load.md#4-options)):

1. `MockVideoCapture.read` (`skellycam/tests/mocks/camera_mock.py`) paces by an absolute deadline. The schedule starts
   at the first read: that read is due one interval later (`_due = now + 1/fps`). After each read, `_due += 1/fps`. A
   read before its due time sleeps to it. A late read does not sleep, and the next due time does not move. The
   schedule does not start at `__init__`: the product makes the mock at the open (`ring_session.py:63-65`) and grabs
   later (`camera_loop.py:409-413`), so a schedule from `__init__` would give a burst of early frames, and with an
   open-to-first-grab gap above about 0.28 s at 30 fps the window 6 to 90 would read above 30.9 fps (`rate-high`,
   `rate_check.py:18`). The first read waits one interval, so `test_blocking_behavior` keeps its two bounds.
2. No product code, limit, window or bound changes. `FakeSource` and `PullFakeSource` do not change.
3. The `alone` markers of Q1620 and Q1625 stay. They are already on the base, in `test_bgr_camera.py` and
   `test_lifecycle.py`: the Q1625 markers from the lane `dom/alone-at-risk`, the Q1620 markers from the lane
   `dom/ci-alone-marks`. A later lane can remove the markers of the `fake_session` tests when CI
   runs show them green in phase 1. That removal needs its own answer of the user.
4. T-CERT-256 keeps its `alone` marker. Its loss comes from a late reader, not from the pacing.

## Reason

- The mock sleeps from the end of the last read, so each late wake adds to its period and it never gets the time
  back. On this machine at the load nearest to CI (the test and 3 other workers on 4 CPUs), each start-up window at
  30 fps failed the 3 % limit (mean 27.02 fps). The same mock with an absolute deadline held 29.89 to 30.05 fps there, and 29.96 to 30.04 fps
  in a second run of the design of item 1.
- The push fake (`FakeSource`) already uses an absolute schedule, and its start-up check stays exact under each load.
  Option a gives the mock the same rule.
- Option a makes no check looser, so it needs no Q912 answer for a limit. It changes a shared test helper, so it needs
  the yes of the user.

## Evidence

The code reading, the CI failures, the numbers, the load and the options are in
[4H48-fake-rate-under-load.md](../evidence/4H48-fake-rate-under-load.md). The script is
[measure_fake_rate_under_load.py](../scripts/measure_fake_rate_under_load.py): Windows 11, Python 3.13.18, OpenCV
5.1.0, 3 runs for each kind and load, under the exclusive test lock. The numbers are facts about this machine only.
For Linux, macOS and the CI runners they are not verified [NV].

## Alternatives rejected

- (b) Keep the mock as it is, with only the `alone` markers: the mock stays 0.8 % slow at 30 fps and 2.3 % slow at
  60 fps with no load, so a busy machine can still fail a test in phase 2.
- (c) Judge each test against the delivered rate: the start-up check then tests nothing. That is a looser check
  (Q912).
- Pace `PullFakeSource` differently: it already keeps its schedule. Its frames are lost when the reader is late, as in
  the driver, on purpose.
