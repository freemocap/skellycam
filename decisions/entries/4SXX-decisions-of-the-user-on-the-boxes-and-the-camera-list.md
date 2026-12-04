# 4SXX — Decisions of the user on the boxes and the camera list, Q1087 to Q1089 and Q1092

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), 2026-12-02 (commit to dom/ui-small-3; was accepted, 2026-12-02 (user, Q1087 to Q1089 of 2026-12-01 and Q1092 of 2026-12-02, relayed by the supervisor; commit to dom/ui-small-3)).

## Decision

The user wrote on 2026-12-01: "Agree to Q1077-Q1090". On 2026-12-02 he wrote: "Agree to Q1091 and Q1092." A "yes"
accepts the recommendation of each question.

1. **Q1087.** "remove the dead X buttons of the "Connecting..." and "Connect Cameras" boxes". Replaced by Q1092: the
   question said that the X does nothing, which was wrong. It came from Q1040 of
   [ADR-66VD](66VD-decisions-of-the-user-on-the-first-ui-review-findings.md).
2. **Q1088.** "the camera list scrolls inside the sidebar; header and buttons stay fixed".
3. **Q1089.** "the gear button always stays visible at the right of the row; the chips wrap to a second line".
4. **Q1092.** "keep the X on the "Connecting..." and "Connect Cameras" boxes; it hides the box until the connection
   state next changes". It replaces Q1087.

## Reason

- At small window heights, the last camera rows cannot be reached.
- At window widths of 800 px and less, the chips cover the gear button or push it out of the sidebar.
- The X of the two boxes is not dead: `handleClose` of `promptTooltip.tsx` hides the box. Q1087 was asked on the
  wrong fact, so Q1092 asked again.
