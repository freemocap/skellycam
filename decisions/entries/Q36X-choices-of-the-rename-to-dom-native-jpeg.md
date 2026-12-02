# Q36X — Choices of the rename to dom/native-jpeg

**Status:** proposed, 2026-12-02 (agent of the rename lane; the user did not decide these).

## Decision

The choices of the lane that applies [ADR-V7TV](V7TV-decisions-of-the-user-on-the-name-of-the-product-branch.md):

1. The push triggers of `player.yml` and `recorder.yml` no longer name `dom/player` and `dom/recorder`. The fork
   deleted these branches on 2026-12-02. Each workflow now has one push branch, `dom/native-jpeg`.
2. `player-macos` keeps the condition `github.event_name == 'workflow_dispatch' || github.ref !=
   'refs/heads/dom/native-jpeg'`. Thus it runs on a pull request and by hand, and not on a push.
3. Spec sentences that state a CI rule name `dom/native-jpeg`. Sentences that record history keep
   `dom/integration` (item 5 of ADR-V7TV).

## Reason

1. A trigger for a deleted branch never runs.
2. The behaviour on the product branch does not change (ADR-N14T, ADR-C47T).
