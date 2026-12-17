# S1RR — Decisions of the user on the speed rules, Q1213 to Q1216

**Status:** absorbed into [`.claude/skills/supervise-lanes/SKILL.md#lanes-and-questions`](../../.claude/skills/supervise-lanes/SKILL.md#lanes-and-questions), [`.claude/skills/supervise-lanes/SKILL.md#test-runs`](../../.claude/skills/supervise-lanes/SKILL.md#test-runs), [`.claude/skills/supervise-lanes/SKILL.md#reviews`](../../.claude/skills/supervise-lanes/SKILL.md#reviews), [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), [`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds), [`specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879`](../../specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879), [`specs/recorder.md#91-the-end-of-the-server-process`](../../specs/recorder.md#91-the-end-of-the-server-process), [`specs/certify.md#certify-specification-what-a-certify-run-of-skellycam-measures-draft-3`](../../specs/certify.md#certify-specification-what-a-certify-run-of-skellycam-measures-draft-3), [`specs/certify.md#361-rules-of-the-rows`](../../specs/certify.md#361-rules-of-the-rows), [`skellycam/tests/certify/test_certify_review.py`](../../skellycam/tests/certify/test_certify_review.py), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-07 (user, Q1213 to Q1216; commit to dom/speed-rules).)

## Decision

The user agreed four questions of a speed review in another session (Q1 to Q4 there). This log numbers them Q1213
to Q1216. The supervisor session did not see the words of the four questions. The user wrote to the supervisor on
2026-12-07:

> Speed rules agreed 2026-12-07 (Q1–Q4 of the speed review in another session). [...] follow it from now on: one
> full run before a push instead of one after each merge; reviewers check the lane's run log instead of re-running
> the suite; mutation runs only for camera-safety lanes; UI-only lanes do spec, tests and code in one run and use
> the UI tier; lanes build on their recommended answer as a proposed entry. Use with_lock2.sh for new runs. Record
> this in a decision entry that supersedes the Q929 practice (entry 6PJ2), with your next Q numbers.

The rules. They replace item 1 (Q929) of 6PJ2:

1. **Q1213, merge and push.** The supervisor merges each lane that a review calls "safe to merge", with its
   findings fixed. Then it makes one full run (all of pytest, all UI suites, both type checks) on the merged
   product branch. Then it pushes that branch to the fork with no question each time: no PR, never a force-push.
   There is no full run after each merge. The rule holds also while the user is away, until he says otherwise.
2. **Q1214, reviews.** A reviewer does not run the suite again when the head commit is the commit of the run of
   the lane. The reviewer reads the run log of the lane and checks its commit hash. The reviewer runs only the
   tests for the code that it doubts. Mutation runs are only for a camera-safety lane: the open, the read or the
   close of a camera, the detection, the capture, the recording, the frame ring. A certify, docs, tools or UI lane
   has no mutation run.
3. **Q1215, UI-only lanes** (no camera code). One lane run does the spec change, the test list, the tests and the
   code. The lane runs the UI suites and `uv run pytest tools/tests`. It gets one independent review round and
   merges on green. A low finding goes on the follow-up list. The choices of the lane go in the commit body. Such
   a lane adds an entry only when it changes a rule of a spec.
4. **Q1216, questions.** A lane does not stop for a question. It builds on its recommended answer and records the
   answer as a `proposed` entry. A lane stops and asks first only for camera safety, data loss, or a change of
   behaviour that a user can see.
5. A test run uses the smallest set of tests that covers the change. The quick Python set (no timed marker) can
   run beside two other such runs. Timed tests and the full run take the test lock of the machine alone.

The rules of 6PJ2 that stay, with no change:

- **Q930** was not decided there. **Q931:** the check "no camera ended" of the `[thread]` case is a `pace` test;
  `[process]` stays blocking. **Q932:** `_same` of `test_certify_review.py` allows the boot time in whole seconds.
- **Q933:** [ADR-4W3H](4W3H-choices-of-the-q928-build.md) is accepted, also its rule that a disk call that hangs
  inside a take start or stop holds the exit with no time limit.
- **Q934:** a second Ctrl-C means "abort now". Each process must end, and each hold and lock must be released.
  The end of the take is welcome, not required.
- **Q935:** one later lane, test first: tests of the requests that the 5 s limit cuts; a record start during the
  background close of `/shutdown` gets 409, not 500.
- **Q936:** the user opens the skellylogs PR himself. The supervisor pushes nothing to skellylogs.
- **Q937, Q939:** [ADR-VTW3](VTW3-choices-of-the-quick-sync-check-in-a-child-process.md) and
  [ADR-KXQ9](KXQ9-choices-of-the-quick-run-without-the-six-full-checks.md) are accepted.
- **Q938:** a Quick Sync check child that answers "works" and then does not end counts as "does not work", with
  one WARNING line.
- **Q940:** on the three conflicts of [ADR-8CP7](8CP7-certify-spec-draft-3-choices-of-the-agent.md) the later
  spec text wins.
- **Q941:** a later lane removes the wait of a quick run for the hash set of the first `ready`, after it measures
  that wait. Low priority.

## Reason

The user decided. On 2026-12-04 the lanes waited about 23 lane-hours for the test lock and worked about 13
lane-hours (the count of the speed review, not measured again here). One full run takes about 35 minutes.

## Consequences

A fault that one lane brings in shows only in the full run of the merged branch, not after its own merge. The
supervisor then finds the lane from the failing test.

## Open work

[open-work.md](../open-work.md)
