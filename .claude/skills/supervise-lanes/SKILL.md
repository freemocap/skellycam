---
name: supervise-lanes
description: Use this skill when you supervise lanes (agents that build, test or review on their own branches), and before you start a lane, run a test set, review a lane, merge a lane or push the product branch.
---

# Supervise lanes

This skill uses ASD-STE100 Simplified Technical English.
The rules of [`AGENTS.md`](../../../AGENTS.md) also apply.

These are the rules of the user for the supervision of lanes
([ADR-16ZV](../../../decisions/entries/16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md)
rule 1). Each rule cites the entry that decided it.
The kit skill [`lanes-and-worktrees`](../lanes-and-worktrees/SKILL.md) gives the general rules for lanes, reviews
and worktrees. This skill adds the rules of this repository.

## Lanes and questions

- A lane does not stop for a question. It builds on its recommended answer and records the answer as a
  `proposed` entry. A lane stops and asks first only for camera safety, data loss, or a change of behaviour that a
  user can see (Q1216,
  [ADR-S1RR](../../../decisions/entries/S1RR-decisions-of-the-user-on-the-speed-rules-q1213-to-q1216.md) rule 4).
- A UI-only lane has no camera code. One lane run does the spec change, the test list, the tests and the code. The
  lane runs the UI suites and `uv run pytest tools/tests`. It gets one independent review round and merges on
  green. A low finding goes on the follow-up list. The choices of the lane go in the commit body. Such a lane adds
  an entry only when it changes a rule of a spec (Q1215, ADR-S1RR rule 3).
- A branch of failing tests stays unmerged. Each code lane builds on its test branch. The tests and the code merge
  together when they pass (Q815,
  [ADR-GZS7](../../../decisions/entries/GZS7-decisions-of-the-user-on-the-capture-timings-build-and-the-merge-order.md)
  item 7).
- A Phase 2 test lane makes only these changes to a test: a change that keeps each check at the same
  strength or stronger, an item "In" of part 1 of [ADR-J0T5](../../../decisions/entries/J0T5-decisions-of-the-user-on-the-test-speed-review.md), or a ticked option of part 2 of ADR-J0T5. Each other
  shorter limit, window or bound needs the yes of the user first (Q912). Phase 3 of the test speed review follows
  part 3 of ADR-J0T5 ([ADR-SE6K](../../../decisions/entries/SE6K-when-to-run-table-in-agents-md.md)).

## Test runs

- A test run uses the smallest set of tests that covers the change. A Python run with no timed marker can run
  beside two other such runs. Both phases of the quick set, timed tests and the full run take the test lock of
  the machine alone (ADR-S1RR rule 5, ADR-QEB4). Thus timed tests run in one lane at a time (Q750,
  [ADR-N6X6](../../../decisions/entries/N6X6-decisions-of-the-user-on-the-build-lanes-of-2026-11-25.md) item 1).
- The supervisor tells the user before it runs performance tests. The words of the user in Q750 were: "Let me know
  when you want to run performance tests, as I am currently connected over sunshine" (ADR-N6X6 item 1; ADR-16ZV
  rule 5, Q1229).

## Reviews

- A reviewer does not run the suite again when the head commit is the commit of the run of the lane. The reviewer
  reads the run log of the lane and checks its commit hash. The reviewer runs only the tests for the code that it
  doubts (Q1214, ADR-S1RR rule 2).
- Mutation runs are only for a camera-safety lane: the open, the read or the close of a camera, the detection, the
  capture, the recording, the frame ring. A certify, docs, tools or UI lane has no mutation run (ADR-S1RR rule 2).
- A change to how certify ends the camera processes that its caller did not see gets a design review before the
  build. A test that fails without the fix comes before the fix (Q1218,
  [ADR-8V1N](../../../decisions/entries/8V1N-decisions-of-the-user-certify-ends-unseen-camera-processes-q1218-q1219.md)
  rule 2).

## Merge and push

- The supervisor merges each lane that a review calls "safe to merge", with its findings fixed. Each lane has run the
  tests of its change ("Before a push" of [`AGENTS.md`](../../../AGENTS.md#when-to-run)). A stage of the work ends
  with no test run on the merged product branch (Q1666,
  [ADR-P26C](../../../decisions/entries/P26C-the-tests-before-a-push-and-the-watch-of-the-push-ci.md); it replaces the
  full run of J83M rule 2). Then
  the supervisor pushes that branch to the fork, on the word of the user each time (Q1263,
  [ADR-J83M](../../../decisions/entries/J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md)
  rule 2). There is no PR. There is never a force-push. There is no full run after each merge.
- Two rules add to this rule while they apply. Rule 6 of
  [ADR-4RBJ](../../../decisions/entries/4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md):
  the supervisor does the tests before a push and the push only when items 1 and 2 of step 3c (focus and gain) are complete.
  This rule ends with that push. Rule 7 of
  [ADR-JHK0](../../../decisions/entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md): while
  the user is away, there is no push and no move into the main folder (Q1324). These tests can run when the lanes
  of step 3c and the 60 fps lane are merged (Q1325).
- J83M rule 2 replaces the push with no question of Q1213 (ADR-S1RR rule 1). That rule replaced the push after each
  yes of the user of item 15 (Q856) of
  [ADR-88HQ](../../../decisions/entries/88HQ-decisions-of-the-user-on-q842-to-q856.md) (Q1232,
  [ADR-4E1M](../../../decisions/entries/4E1M-decisions-of-the-user-on-the-push-rule-and-on-kit-changes-q1232-q1233.md) rule 1). It also replaced
  item 1 (Q929) of ADR-6PJ2.
- After a push, the next stage starts at once. The supervisor watches the CI run of the push to the end. A red CI run
  stops each later push until a fix is green (Q1666, ADR-P26C).
- The local set of `AGENTS.md` runs before a pull request into upstream or a release, not before each push. It has
  the tests with the marker `pace`, `capture_local` or `sample_data`, which no CI job runs on a push. A merge does not
  run them by itself. On the development machine of the user, the `pace` tests are strict
  ([ADR-JV30](../../../decisions/entries/JV30-ci-shards-and-no-full-local-run-before-a-push.md), ADR-P26C; P26C
  supersedes
  [ADR-5Q8B](../../../decisions/entries/5Q8B-decision-of-the-user-the-full-run-before-a-push-covers-q841-q1217.md)).
- The user opens the skellylogs PR himself. The supervisor pushes nothing to skellylogs (Q936, ADR-S1RR).

## Branches

- The product branch is `dom/native-jpeg`. The main folder `skellycam` has it checked out. FreeMoCap pins it, and
  its PR goes to upstream `development`
  ([ADR-V7TV](../../../decisions/entries/V7TV-decisions-of-the-user-on-the-name-of-the-product-branch.md) item 1).
- The research checkout is in `../skellycam-research`, on `dom/research` (Q1096, ADR-V7TV item 3).
- The name `dom/integration` is retired. The copy on the fork stays until the user says (Q1097, ADR-V7TV item 4).
- Pushed decision entries keep their old mentions of `dom/integration` (ADR-V7TV item 5).
- An older entry, or a history sentence in a spec, that names `dom/integration` means `dom/native-jpeg`. A spec
  sentence that states a CI rule names `dom/native-jpeg`. A sentence that records history keeps `dom/integration`
  ([ADR-Q36X](../../../decisions/entries/Q36X-choices-of-the-rename-to-dom-native-jpeg.md) item 3).
- No work, test run or app start happens in the main folder `skellycam`. A tested commit of another worktree goes
  into it by a merge. Each move needs the word of the user, at the end of a stage (Q1268, [ADR-J83M](../../../decisions/entries/J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md) rule 3).

## Kit text

- A change of kit text goes only through `uv run python tools/kit_sync.py propose`. The session of the kit
  repository reviews the result and commits it there. A skellycam agent makes no other change in the kit checkout
  (Q657, [ADR-0AMX](../../../decisions/entries/0AMX-propose-from-skellycam-and-review-in-the-kit.md)). No
  exemption from this rule is in force (Q1233, ADR-4E1M rule 2).
