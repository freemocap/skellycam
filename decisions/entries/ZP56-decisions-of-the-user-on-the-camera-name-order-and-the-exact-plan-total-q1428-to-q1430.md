# ZP56 — Decisions of the user on the camera-name order and the exact plan total (Q1428 to Q1430, Q1458, Q1463)

**Status:** absorbed into
[`specs/certify.md#361-rules-of-the-rows`](../../specs/certify.md#361-rules-of-the-rows),
[`specs/certify.md#362-the-check-catalogue-for-each-level`](../../specs/certify.md#362-the-check-catalogue-for-each-level),
[`specs/certify.md#37-format-1110-u-q1413-p`](../../specs/certify.md#37-format-1110-u-q1413-p),
[`specs/certify.md#91-certify_planlevel-a`](../../specs/certify.md#91-certify_planlevel-a),
[`specs/certify.md#94-privacy-and-camera-names-u-a`](../../specs/certify.md#94-privacy-and-camera-names-u-a),
2026-12-09 (commit to dom/certify-names; was accepted, 2026-12-09 (user, Q1428 to Q1430, Q1458 and Q1463;
relayed by the supervisor)).

## Decision

The owner answered on 2026-12-09, in his word: "agree" to Q1428, Q1429 and Q1430. The questions and the
recommendations, as the supervisor relayed them:

1. **Q1428.** "The contract (rule 16) takes the name of a known camera first, then a fixed text for a personal
   device ("iPhone used as camera"), then the cleaned firmware text. The skellycam spec, from your answers Q596 and
   Q628, starts with "no USB id gives `Camera (no USB id)`"." Recommendation: "skellycam follows the contract order,
   as one small lane with spec and tests first. One rule for all packages is easier to keep, and it makes the
   1.11.0 claim true."
2. **Q1429.** "The plan counts one check (`session:exit`) that a clean run does not write. So `total` is one too
   high when cameras are present. The contract asks for the exact number." Recommendation: "fix it in the same
   small lane."
3. **Q1430.** `package.dependencies` is later. The lane does not build it. The lane does not build `seconds`.
4. **Q1458** (2026-12-09, after the review of the lane; his answer: "agree"). A quick run with no camera to check
   writes no rows, so `total` 0 is exact and `done` stays 0. This reverses Q879 and question 2 of ADR-X8XE for
   that run only.
5. **Q1463** (2026-12-09, after the second review of the lane; his answer: "Q1463 yes"). The question: "When a
   hidden direction-control character changes what the privacy rules see, the report gives "Camera vvvv:pppp" in
   place of a filtered name. Agree?"

Thus:

- The rules of [`specs/certify.md`](../../specs/certify.md) 9.4 have the order of the sources of rule 16 of C 6:
  the list of known cameras, the personal-device class, the filtered firmware text, `Camera (no USB id)`. The
  filter does the steps of rule 16. Step 2 replaces a direction control with a space. Each rule of 9.4 that is
  stricter than rule 16 and does not contradict it stays (9.4, "This rule and rule 16 of the contract").
- When a direction control changes what the steps 3 to 6 of the filter remove, the name is `Camera vvvv:pppp`
  (Q1463; 9.4 step 2). Thus a name with a control never holds more text than the same text without it.
- `total` of the plan is the exact count of the rows of `checks` of a run in which nothing goes wrong. It does not
  count `session:exit` (3.6.1, 9.1). A quick run with no camera to check writes no row in `checks` (Q1458; 3.6.1,
  3.6.2, 9.1).
- `package.dependencies` and `seconds` stay not built (3.7).

These sentences of earlier decisions change. Each entry stays absorbed: the text under its heading changes, and
the changed text cites this entry.

- Q596 and Q628 ([ADR-BG8P](BG8P-decision-of-the-user-on-the-any-language-camera-name.md),
  [ADR-M7JC](M7JC-choices-of-the-any-language-camera-name-and-the-usb-capability.md)), 9.4: "1. **No USB id**:
  `Camera (no USB id)`" was the first rule; it is now rule 4. "2. **An Apple device word**" before "3. **A USB id
  in the list of known cameras**": the list is now rule 1, before the class. Filter step 2, "Remove the direction
  control characters", now replaces them with a space.
- 10.8, from Q1074 and Q1076: "a name with an Apple device word gets its class text also when the camera has no USB
  ids (rule 2 before rule 1)": the list name now comes first; the class still comes before `Camera (no USB id)`.
- Question 2 of [ADR-X8XE](X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md), 9.1 (Q1458): "With no
  camera to check, the run still reports `detect`, one check more than `total`: the user accepts this difference of
  one." A quick run with no camera to check now writes no row.
- Q879, 3.6.2 (Q1458): `system:quick-sync` "also runs with no camera", and `system:camera-links` comes "also with
  no camera". A quick run with no camera to check and a detection with no failure now writes neither row.
- Item 10 of [ADR-0Z6Q](0Z6Q-choices-of-the-certify-report-shape-build.md) and item 7 of
  [ADR-MEE1](MEE1-choices-of-the-certify-report-shape.md), 3.6.1: "`total` counts `session:exit` only with a camera
  to check". `total` now never counts `session:exit`.

## Reason

The words of the recommendations above. For Q1463: two reviews found that a choice between the two forms of
step 2 still let a person's name or a serial through. A direction control is almost never in a real USB product
text, so the refusal costs almost no names, and it never gives more text than either form. Rule 16 and the exact `total` are text of the contract of format 1.10.0
and 1.11.0.

## Consequences

The choices of the lane are in
[ADR-SPZ0](SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md).
