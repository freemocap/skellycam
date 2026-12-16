# 9NRJ — Time limits of the quick tests and the CI jobs

**Status:** proposed, 2026-12-15 (agent). The user accepted the two limits on 2026-12-15. The values are choices of
the agent.

## Decision

The agent proposed a limit of about twice the time of the slowest shard for each CI job, "probably 25 min", a limit
of 20 s for each quick test with no slow marker, and a change of the push rule of the kit. The answer of the user,
word for word: "yes, add both time limits and write the kit proposal".

1. **Each test job** of `test.yml` has a time limit of 25 minutes, not 60. When a shard comes near it, split the shard.
2. **A quick test** that takes longer than 30 s fails the CI run. `test.yml` sets `SKELLYCAM_QUICK_LIMIT_S`, and
   `skellycam/tests/conftest.py` applies it to the set-up, the call and the tear-down of each test. A test with a
   marker that the quick set leaves out has no limit. No local run has the limit.
3. **The value is 30 s, not 20 s.** T-RING-36 (`test_t_ring_36_newest_under_load`) took 17.3 s on a Windows runner.
   A limit of 20 s would fail good runs (Q619: "A red workflow should mean a real fault").
4. **The kit.** The rule "run the full test set once" of the skill `lanes-and-worktrees` gets a new text through
   `tools/kit_sync.py propose`, with a request line. The kit session decides.

## Reason

No check kept the test time short. The local full run and the CI run grew to about an hour together.

## Evidence

Run 49681976127 of `test.yml` at `f76925e4f`, the first sharded push: 667 s in total. Job times:

| Shard | Windows | Linux |
|---|---|---|
| `certify-focus` | 658 s | 629 s |
| `capture` | 494 s | 437 s |
| `certify` | 353 s | 350 s |
| `rest` | 350 s | 270 s (one test failed) |

- The times of single tests are the differences of the log time stamps, in this run and in run 49664427044. The
  slowest quick test that passed took 17.3 s.
- No macOS job ran [NV]. A macOS job has 3 workers and also the pace step, so it can take longer.
