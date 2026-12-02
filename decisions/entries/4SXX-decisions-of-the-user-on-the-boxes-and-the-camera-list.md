# 4SXX — Decisions of the user on the boxes and the camera list, Q1087 to Q1089

**Status:** accepted, 2026-12-02 (user, Q1087 to Q1089 of 2026-12-01, relayed by the supervisor; commit to dom/ui-small-3).

## Decision

The user wrote on 2026-12-01: "Agree to Q1077-Q1090". A "yes" accepts the recommendation of each question.

1. **Q1087.** "remove the dead X buttons of the "Connecting..." and "Connect Cameras" boxes". Not built: the question
   said that the X does nothing. In fact it hides the box until the next connection change (`handleClose` of
   `promptTooltip.tsx`). The question goes back to the user (`open-work.md`). It came from Q1040 of
   [ADR-66VD](66VD-decisions-of-the-user-on-the-first-ui-review-findings.md).
2. **Q1088.** "the camera list scrolls inside the sidebar; header and buttons stay fixed".
3. **Q1089.** "the gear button always stays visible at the right of the row; the chips wrap to a second line".

## Reason

- At small window heights, the last camera rows cannot be reached.
- At window widths of 800 px and less, the chips cover the gear button or push it out of the sidebar.
