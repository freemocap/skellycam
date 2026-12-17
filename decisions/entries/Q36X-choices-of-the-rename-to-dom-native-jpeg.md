# Q36X — Choices of the rename to dom/native-jpeg

**Status:** absorbed into [`.claude/skills/supervise-lanes/SKILL.md#branches`](../../.claude/skills/supervise-lanes/SKILL.md#branches), [`specs/player.md#126-ci-agent-35`](../../specs/player.md#126-ci-agent-35), [`specs/recorder.md#121-kinds-markers-workflow-and-parity`](../../specs/recorder.md#121-kinds-markers-workflow-and-parity), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The choices of the lane that applies [ADR-V7TV](V7TV-decisions-of-the-user-on-the-name-of-the-product-branch.md):

1. The push triggers of `player.yml` and `recorder.yml` no longer name `dom/player` and `dom/recorder`. The fork
   deleted these branches on 2026-12-02. Each workflow now has one push branch, `dom/native-jpeg`.
2. `player-macos` keeps the condition `github.event_name == 'workflow_dispatch' || github.ref !=
   'refs/heads/dom/native-jpeg'`. Thus it runs on a pull request and by hand, and not on a push.
3. Spec sentences that state a CI rule name `dom/native-jpeg`. Sentences that record history keep
   `dom/integration`. An older entry, or a history sentence in a spec, that names `dom/integration` means the
   same branch.
4. The merge of Q1095 (item 2 of ADR-V7TV) kept the whole tree of the product. Merge `24e9f757f` has exactly the
   tree of its first parent `580920d40`. The commits `9b5d74ebf` and `5cd1a7a88` of the old branch are ancestors
   only; their changes are not in the tree.

## Reason

1. A trigger for a deleted branch never runs.
2. The behaviour on the product branch does not change (ADR-N14T, ADR-C47T).
3. Item 5 of ADR-V7TV keeps the old mentions; this item says how to read them.
4. A study showed that a merge that keeps integration's side only on a conflict gave broken test code: two files
   merged cleanly and kept the side of the old branch. The two fixes of those commits were already redone in
   integration in another form ([ADR-F4N7](F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md),
   [ADR-7GC1](7GC1-choices-of-the-gate-on-the-test-clock-and-the-end-of-t-cap-05.md); T-REC-44 replaces
   T-CAP-85). What the merge dropped is temporary diagnostics.
