# SPZ0 — Choices of the camera-name order and plan total lane

**Status:** absorbed into [`specs/certify.md#0-how-to-read-this-spec`](../../specs/certify.md#0-how-to-read-this-spec), [`specs/certify.md#361-rules-of-the-rows`](../../specs/certify.md#361-rules-of-the-rows), [`specs/certify.md#94-privacy-and-camera-names-u-a`](../../specs/certify.md#94-privacy-and-camera-names-u-a), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-09 (user, Q1481 of [ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md); commit to dom/answers-q1475); was proposed, 2026-12-09 (agent; waits for the user)).

## Decision

The lane builds Q1428 and Q1429
([ADR-ZP56](ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)) in
[`specs/certify.md`](../../specs/certify.md) 3.6.1, 3.6.2, 3.7, 9.1, 9.4 and 10.8. The contract is
`report-format.md` at commit `c6a0518` of skellycertify. An agent made these choices. Each one waits for the user.

1. **The pin.** The pin moves from `2874c9c` to `c6a0518`. To `48b553a` the contract changes only the schema ids
   to 1.11.0 and the row of skellytracker in section 9. From `48b553a` to `c6a0518` it adds source 5 for an empty
   product text (item 6) and changes the rows of skellycam and the place of its list in section 9.
2. **A quick run with no camera to check.** The owner decided that it writes no row (Q1458,
   [ADR-ZP56](ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)).
   The lane chose how: the plan has `total` 0 and no check; `no-camera` stays in `evidence.reasons`.
3. **A failed detection keeps its rows.** When the detection fails or stops (`fail`, `cancelled`, `over-budget`),
   the run with no camera writes `detect` and the other rows of its level. That is an event, which the plan
   `total` does not count (C 2.6), and the row tells why no camera was found. The `total` of the progress messages
   of such a run is the count of its rows, so `done` ends at `total`, in quick and in full. A `detect` row
   `not-run` `not-built` (Linux and macOS, where the native detection is not built) is not an event: the quick run
   writes no row.
4. **`done`.** The progress no longer counts the end of the session child as one check. It does not count a
   `session:exit` row. Thus `done` equals `total` at the end, also after a hang at the exit.
5. **The word `Mac`.** The list of personal-device words gets `Mac`, an example word of rule 16. It gives
   `Mac built-in camera`. A text with `Mac` as a whole word (`Anna's Mac`) is never copied. Known limit: a text
   with the word `MAC` for another meaning also gets the class (`MAC Address Cam` gives `Mac built-in camera`).
   That is a wrong name, not a leak.
6. **A text that cannot be read or that the filter empties.** skellycam keeps `Camera vvvv:pppp`. This is now a
   rule of the contract, not a choice of the lane: source 5 of rule 16 at `c6a0518` (skellycertify ADR-W2TK,
   https://github.com/domisjustanumber/skellycertify/blob/c6a0518305bf5b6478a62fdac69b697edcb24fe2/decisions/entries/W2TK-camera-name-when-the-product-text-is-empty.md).
7. **The stricter rules of 9.4.** They stay, because each one gives less text and none contradicts rule 16: the
   possessive head, the serial, the refusals of steps 2, 8, 9 and 10, and the longer word list.
7a. **A direction control and the stricter rules.** The owner decided the rule: when a direction control changes
   what the filter steps see, the name is `Camera vvvv:pppp` (Q1463,
   [ADR-ZP56](ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)).
   The lane chose how. Filter step 2 has two forms of the text: each control a space (rule 16) and each control
   removed. The steps 3 to 6 run on both. The two results are compared with no spaces, before the cut of step 7,
   so the cut cannot hide a difference. When they are equal, the steps 7 to 11 run on both, a refusal of either
   refuses, and the name is the form of rule 16. Rule 2 tests both forms, before the filter. Two earlier builds
   failed review: the steps only on the form of rule 16 (`Anna' s Webcam` passed), and then the form with fewer
   letters (a control could move the cut of step 7, or make step 5 remove text in one form and step 6 in the
   other).
7b. **Known limits, the same as before this lane.** These are not fixed: U+00B4, U+2018, U+2032 and the grave
   accent used as an apostrophe (step 5 does not remove the possessive); a Unicode space that splits a possessive
   or a serial (step 5 or step 6 does not find it); a quick report on Linux or macOS that is empty with no reason
   when the detection is not built (item 3).
8. **The OpenCV block.** It still tests the name of its detection for a personal-device word (10.8, Q1076), now
   after the list. The native path still never reads the display name of the OS. Rule 16 names only the product
   text as the source of a personal-device word, so the native path needs no display name.
9. **The tests.** T-CERT-94, T-CERT-216, T-CERT-01, T-CERT-91, T-CERT-103 and the refused-run `done` test
   change with the rules. T-CERT-06, T-CERT-152 and T-CERT-185 change as far as Q1458 changes their rule. The new
   T-CERT-264 compares the plan with a clean run at both levels with 0, 1 and 4 fake cameras, and checks a failed
   detection in quick and in full. T-CERT-210 runs its budget part with one fake camera, because after Q1458 a
   quick run with no camera has no rows to compare.

## Reason

Item 3: a failure of the detection is a fact that a developer needs, and `done` must not end above `total`
(3.6.1). Item 7a: a privacy rule must not depend on a character that the reader cannot see. Items 5 to 8: each keeps or adds privacy, and none adds text to a report.

## Alternatives rejected

- `total` 1 or 3 for a quick run with no camera to check: the app would then ask the person to run a quick check
  that checks no camera.
- Test the display name in the native path for a personal-device word: rule 16 does not ask for it, and 9.4 does
  not read the display name there.
