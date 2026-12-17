# 5Q8B — Decision of the user: the full run before a push covers Q841, Q1217

**Status:** superseded by [P26C](P26C-the-tests-before-a-push-and-the-watch-of-the-push-ci.md), 2026-12-16 (commit to dom/absorb-entries-2; Q1666 of the user; was absorbed into [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-07 (user, Q1217 of 2026-12-07 and his correction of the same day; commit to
dom/native-jpeg))).

## Decision

Q1217, the question that the user saw, word for word:

> **Tests that no CI job runs**: An earlier rule of yours (Q841) says each merge runs the tests that no CI job
> runs. The new speed rules say there is one full run before a push, not one after each merge. Does the one full
> run before the push now satisfy Q841?

The recommendation with it, word for word: "Yes. The full run includes those tests, and every merge is covered by
it before anything is pushed."

The answer of the user, his word, 2026-12-07: "yes".

The correction of the user, his words, 2026-12-07: "Q1217 correction: the full run did not include capture_local
or pace. Add both to the full run and correct ADR-5Q8B."

The recommendation stated a fact that was false. The full run of the supervisor ran pytest with
`-m "not pace and not capture_local"`. It left out 46 tests. No CI job runs the `capture_local` tests, and CI runs
the `pace` tests only as a step that does not block.

The rules:

1. The one full run before a push
   ([ADR-S1RR](S1RR-decisions-of-the-user-on-the-speed-rules-q1213-to-q1216.md), rule 1) runs pytest with no
   marker filter. It includes the tests with the marker `pace` and the tests with the marker `capture_local`. On
   this machine the `pace` tests are strict.
2. With rule 1, the full run satisfies the last sentence of item 5 (Q841) of
   [ADR-GZS7](GZS7-decisions-of-the-user-on-the-capture-timings-build-and-the-merge-order.md): it runs the tests
   that no CI job runs on a push. A merge does not run those tests by itself. The other rules of ADR-GZS7 do not
   change.

## Reason

The user decided, and he found the fault in the recommendation. The housekeeping lane of 2026-12-07 found that
Q841 and the speed rules did not agree.

## Consequences

The full runs of 2026-12-04 and of 2026-12-07 for the push of commit e6d18341b did not run the 46 tests. The
full runs before 2026-12-04 were not examined.

## Open work

[open-work.md](../open-work.md)
