# 7YBD — Decisions of the user on the first public-API lane, Q1129 to Q1133 and Q1106 to Q1108

**Status:** accepted, 2026-12-02 (user; relayed by the supervisor).

## Decision

The user wrote, for Q1105 to Q1114: "Otherwise agree to Q1105-Q1114". For Q1126 to Q1133: "Agree to Q1126-Q1133".
Each question was worded so that "yes" accepts it. The supervisor revised Q1130 and Q1132 before the second
answer; the revised words are the words that the user agreed to. This entry holds only the items of the first
public-API lane:

1. **Q1106.** A declared public Python API for host applications: a spec section and an export list. Yes.
2. **Q1107.** A public way to find the frame rings of open cameras and to learn when a ring was rebuilt. Yes.
3. **Q1108.** The contract "ring frame k of every camera of a group is group frame k", also after the gate is
   removed, and a cheap newest-frame-number read that copies no image. Yes to both.
4. **Q1129.** `close_camera_groups` returns the cameras that failed to close, with their error text, instead of
   only logging; it still never raises partway. Yes.
5. **Q1130 (revised).** Publish the group frame of each ring's first frame; leave ring frame numbers as they are.
   Yes.
6. **Q1131.** A per-group ring generation in the state so a host knows when to re-attach, including a spare-place
   join. Yes.
7. **Q1132 (revised).** Keep the earlier decision (no public `head`/`closed` on the reader); state the probe
   pattern in the public API text. Yes.
8. **Q1133.** Do Q1130 to Q1132 as the first of the public-API lanes, ahead of the take reader. Yes.

## Reason

The decisions of the user of 2026-12-02, on the asks of the host FreeMoCap and a study of the frame rings as a
host sees them. The proposed design is
[ADR-241P](241P-choices-of-the-design-of-the-first-public-api-lane.md).
