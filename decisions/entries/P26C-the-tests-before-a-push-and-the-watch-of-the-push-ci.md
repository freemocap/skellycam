# P26C — The tests before a push and the watch of the push CI (Q1661, Q1666)

**Status:** absorbed into [`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run), [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), 2026-12-16 (commit to dom/absorb-entries-2; was accepted, 2026-12-16 (user, Q1666; commit to dom/absorb-entries-2).)

## Decision

### The words of the user

Q1661 asked whether to add a pre-push guard that refuses a push with no green record of the selected tests (the
note of the supervisor). The answer of the user, word for word,
2026-12-16: "Q1661 no, let CI do the full runs and keep an eye on them. Running them all here first
slows down something that is already extremely slow even more. Make a note to re-visit this rule later".

Q1666 is that revisit, word for word: "Keep the Q1661 practice as the rule: a lane runs its own selected tests, the
merged head gets no extra local run, the push CI is watched to the end, and a red CI stops all pushes until a fix is
green. Record it as a decision entry, and correct the AGENTS.md 'When to run' text and the supervise-lanes skill to
match. If the text is kit text, the change goes through kit_sync.py propose." The answer of the user, word for word,
2026-12-16: "Q1664, Q1666 yes".

### The rules

1. Before a push, each lane has run the tests of its change ("When to run" of `AGENTS.md`). The supervisor makes no
   extra test run on the merged head.
2. After a push, the supervisor watches the CI run of the push to the end. The work goes on during the run.
3. A red CI run stops each later push until a fix is green.
4. The tests that no CI job runs on a push run in the local set before a pull request into upstream or a release, as
   change (1) of [ADR-JV30](JV30-ci-shards-and-no-full-local-run-before-a-push.md) gives them (a table of what runs
   where). The user said yes to that change on 2026-12-15; JV30 stays `proposed`. A merge does not run them by itself.
   This changes the last sentence of item 5 (Q841) of
   [ADR-GZS7](GZS7-decisions-of-the-user-on-the-capture-timings-build-and-the-merge-order.md) again, after rule 2 of
   5Q8B. On the development machine of the user, the `pace` tests are strict.

### The entries that this entry changes

- [ADR-5Q8B](5Q8B-decision-of-the-user-the-full-run-before-a-push-covers-q841-q1217.md) is superseded. Rules 1 and
  4 replace its rule 1 (one full run with no marker filter before a push). Rule 4 replaces its rule 2 (that run
  covers Q841 of ADR-GZS7). One part of its rule 1 stays: on the development machine of the user, the `pace` tests are
  strict. Rule 4 restates it, and the heading
  [`supervise-lanes` "Merge and push"](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push) states it.
- [ADR-J83M](J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md) rule 2
  (Q1263: each stage ends with one full run and one push, on the word of the user each time): rule 1 replaces only
  the full run. J83M is not superseded: its other 14 rules and the push part of rule 2 do not change. The skill
  `supervise-lanes` cites this entry next to the changed rule.
- [ADR-SE6K](SE6K-when-to-run-table-in-agents-md.md) rule 2 (the full run before a push): rule 1 replaces it. SE6K is
  not superseded: its rows, its quick set and its other items do not change.
- ADR-JV30 and [ADR-FM2D](FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md) are `proposed`, so no
  entry can supersede them. This entry replaces their rows "Before a push", and the words "Nobody waits for it" of
  the row "After a push" of JV30. Their other rows wait for the decision of the user.
- Rule 1 of [ADR-S1RR](S1RR-decisions-of-the-user-on-the-speed-rules-q1213-to-q1216.md) was replaced before by J83M
  rule 2. [ADR-QEB4](QEB4-two-phase-test-runs-with-pytest-xdist.md) and
  [ADR-766Q](766Q-two-phase-test-steps-in-ci.md) do not change.

## Reason

These are the words of the user. The trial day, as the supervisor reported it (this entry did not verify it): on
2026-12-16 the supervisor pushed 9 times to the fork with this practice. 8 push CI runs were green. 1 was red:
T-CERT-287 on the Linux leg `certify-focus`, after the merge of step 4. The supervisor saw it about 30 minutes after
the push. The fix was pushed within about 1.5 hours, and it was green in 3 of 3 runs of that leg.

## Consequences

- A fault that only the merged head shows, for example two lanes that each pass alone, reaches the fork. The push CI
  finds it. The stop of pushes keeps it to one push.
- The kit skill `lanes-and-worktrees` says "Before a push, run the full test set once on the final merged head".
  Three more of its lines assume a test run on the merged head: "runs the tests on the merged head" (the
  supervisor), "Only merges and the test runs on the merged head happen in it" (the integration worktree) and "the
  merged head is green" (the removal of a worktree). `AGENTS.md` states how these lines apply here. The kit checkout holds the request of item 4 of
  [ADR-9NRJ](9NRJ-time-limits-of-the-quick-tests-and-the-ci-jobs.md), not committed there. Its text still asks for
  the tests of the change on the final merged head. Thus this lane did not run `tools/kit_sync.py propose`: the
  skill `kit-or-local` forbids a write into a kit checkout that holds a change of another session. The text for the
  kit, a reword: "Before a push, each lane has run the tests that its change needs. CI runs the full test set after
  the push. Watch that run to the end, and push nothing more while a run is red, until a fix is green. When CI does
  not run the full test set, run that set once on the final merged head before the push." The three other lines need
  the same reword: the supervisor and the integration worktree run tests on the merged head only when `AGENTS.md`
  asks for a run there, and at the removal "green" means that the tests of the lane passed and its review is clean.

## Alternatives rejected

- A full local run on the merged head before each push (5Q8B): the words of Q1661.
- The commands of `tools/select_tests.py` on the merged head before a push (JV30): Q1666 makes no extra run there.

## Open work

[open-work.md](../open-work.md)
