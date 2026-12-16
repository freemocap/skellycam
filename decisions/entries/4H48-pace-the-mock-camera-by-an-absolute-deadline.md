# 4H48 — Pace the mock camera by an absolute deadline

**Status:** proposed, 2026-12-15 (agent). The study is the answer of the user to Q1632. The recommendation is a choice
of the agent.

## Decision

On 2026-12-15 the user answered "Q1628 to Q1636 yes". Q1632, word for word: "Study whether the fake cameras keep their
rate under load: This is the second part of Q1625. On CI, a fake camera that is set to 30 fps delivered only 22–29 fps
under 4 workers. Two tests then failed on timing, not on a fault. The study measures the real fake rate under 1, 2 and
4 workers and asks whether a fake should pace itself by the clock. It gives a report and a proposed entry, with no
change to product code or limits. The timed runs take the test lock alone, and only outside 23:00–04:00. ➡️ Yes: make
branch `dom/fake-rate-study`, start it now, and bring back the report as a question."

Proposed (option a of the [evidence](../evidence/4H48-fake-rate-under-load.md#4-options)):

1. `MockVideoCapture.read` (`skellycam/tests/mocks/camera_mock.py`) paces by an absolute deadline: frame k is due at
   the time of `__init__` plus k intervals. A read before its due time sleeps to it. A late read does not sleep, and the
   due time of the next frame does not move. The first read still waits one interval, so `test_blocking_behavior` keeps
   its two bounds.
2. No product code, limit, window or bound changes. `FakeSource` and `PullFakeSource` do not change.
3. The `alone` markers of Q1620 and Q1625 stay in that lane. A later lane can remove the markers of the `fake_session`
   tests when CI runs show them green in phase 1. That removal needs its own answer of the user.
4. T-CERT-256 keeps its `alone` marker. Its loss comes from a late reader, not from the pacing.

## Reason

- The mock sleeps from the end of the last read, so each late wake adds to its period and it never gets the time
  back. On this machine at the load nearest to CI (the test and 3 other workers on 4 CPUs), each start-up window at
  30 fps failed the 3 % limit (mean 27.02 fps). The same mock with an absolute deadline held 29.89 to 30.05 fps.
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
