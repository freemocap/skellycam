# 3CRK — Decision of the user on the intermittent failure of test_review_6, Q1175

**Status:** absorbed into [`skellycam/tests/certify/test_certify_review.py`](../../skellycam/tests/certify/test_certify_review.py), 2026-12-04 (commit to dom/review6-timeline; was accepted, 2026-12-04 (user, Q1175; relayed by the supervisor)).

## Decision

On 2026-12-04 the user wrote "Q1173-1177 agree". The question and the recommendation, word for word, as he saw
them:

1. **Q1175.** "Intermittent `test_review_6`: the one failure ran exactly as long as the fake 5 s detection, so
   certify's wait loop missed its 0.5 s deadline; heavy CPU load did not reproduce it and no cause was found. Keep
   the test strict and add a failure timeline with live thread stacks?" Recommendation: "Yes; it may be a product
   fault (certify overrunning its budget), so it should not be relaxed." Agreed.

So `test_review_6_the_detection_is_inside_the_budget` keeps its bound of 1.5 s, its fake, its span and its
assertions, with no marker. A failure of it shows a timeline with the stacks of the live threads. The lane choices
of the timeline are in [ADR-86M0](86M0-choices-of-the-review-6-timeline-lane.md).

## Reason

The user decided. The one failure gave no data about the threads of the test process. A relaxed bound or a marker
would hide a possible product fault: certify that runs past its budget by up to the detection limit of 20 s.

## Evidence

The diagnosis of 2026-12-03, on the Windows machine of the owner, Python 3.13.18, pytest of `uv.lock`. Its script
was local. It is not committed.

- The failed assert of one full run: `assert (300492.990181 - 300487.9892049) < 1.5`, that is 5.001 s. The fake
  detection sleeps 5 s. The wait loop of `_detect` (`skellycam/core/certify/run.py`) did not stop at its 0.5 s
  deadline. It ended about 1 ms after the fake thread ended.
- Idle: the bare call took 0.505 s to 0.510 s; the pytest "call" time was 0.54 s to 0.55 s.
- 56 busy Python processes (2 for each of 28 cores) and 8 CPU-bound threads in the test process: the replay took
  0.511 s to 0.763 s. Under the 56 processes, 3 pytest runs passed with a call time of 0.89 s to 0.95 s. No run came
  near 1.5 s. No run lasted until the end of the fake. CPU load does not reproduce the failure.

Not verified: the cause of the hold; the threads that were alive in the failed run; the other load on the machine
at that time; Linux and macOS [NV].
