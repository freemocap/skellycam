# V7TV — Decisions of the user on the name of the product branch, Q1094 to Q1097 and Q1134

**Status:** absorbed into [`.claude/skills/supervise-lanes/SKILL.md#branches`](../../.claude/skills/supervise-lanes/SKILL.md#branches), [`tools/tests/test_workflows.py`](../../tools/tests/test_workflows.py), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-02 (user, Q1094 to Q1097 and Q1134, relayed by the supervisor).)

## Decision

The user wrote: "The main skellycam folder will be the one freemocap imports and it will be the branch we PR into
upstream development. This branch must be called dom/native-jpeg". For Q1134: "Ok, I want the main branch we are
working on and will create a PR to upstream development to be named dom/native-jpeg. That will be the branch
freemocap pins". "Yes" accepts each recommendation. Q1134 replaces the timing of Q1094: now, not after the lanes.

1. The product branch is `dom/native-jpeg`. The main folder `skellycam` has it checked out. FreeMoCap pins it, and
   its PR goes to upstream `development`.
2. **Q1095.** "make `dom/native-jpeg` by merging `dom/integration` into the existing branch (no force-push); the
   two old FTC3 diagnostic commits stay in history; on conflict keep integration's version; first check that the
   old commits were redone in integration". What the merge did: item 4 of
   [ADR-Q36X](Q36X-choices-of-the-rename-to-dom-native-jpeg.md).
3. **Q1096.** The research checkout is in `../skellycam-research`, on `dom/research`.
4. **Q1097.** The name `dom/integration` is retired. The workflow triggers and the two test files name
   `dom/native-jpeg`. Delete the local `dom/integration`. The copy on the fork stays until the user says.
5. Pushed decision entries keep their old mentions of `dom/integration`.

## Reason

The decisions of the user of 2026-12-02.
