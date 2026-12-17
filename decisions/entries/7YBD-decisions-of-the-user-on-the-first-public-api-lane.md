# 7YBD — Decisions of the user on the first public-API lane, Q1129 to Q1133, Q1139 to Q1142, Q1151 to Q1153 and Q1106 to Q1108

**Status:** absorbed into [`specs/host-api.md#1-purpose-and-scope`](../../specs/host-api.md#1-purpose-and-scope), [`specs/host-api.md#2-declared-names-of-this-lane-p14`](../../specs/host-api.md#2-declared-names-of-this-lane-p14), [`specs/host-api.md#3-find-the-rings-of-a-group-u-q1107-q1131`](../../specs/host-api.md#3-find-the-rings-of-a-group-u-q1107-q1131), [`specs/host-api.md#4-read-a-ring-the-probe-pattern-u-q1132`](../../specs/host-api.md#4-read-a-ring-the-probe-pattern-u-q1132), [`specs/host-api.md#5-pair-the-frames-of-the-cameras-of-a-group-u-q1130`](../../specs/host-api.md#5-pair-the-frames-of-the-cameras-of-a-group-u-q1130), [`specs/host-api.md#6-close-at-exit-u-q1129`](../../specs/host-api.md#6-close-at-exit-u-q1129), [`specs/host-api.md#7-later-lanes`](../../specs/host-api.md#7-later-lanes), [`specs/host-api.md#8-tests`](../../specs/host-api.md#8-tests), [`specs/frame-ring.md#79-the-group-frame-of-the-first-frame-u-q1130`](../../specs/frame-ring.md#79-the-group-frame-of-the-first-frame-u-q1130), [`specs/windows-capture.md#132-frames`](../../specs/windows-capture.md#132-frames), 2026-12-07 (commit to dom/housekeeping-5; was accepted, 2026-12-02 (user; relayed by the supervisor). Items 13 to 15: 2026-12-03).

## Decision

The user wrote, for Q1105 to Q1114: "Otherwise agree to Q1105-Q1114". For Q1126 to Q1133: "Agree to Q1126-Q1133".
Each question was worded so that "yes" accepts it. The supervisor revised Q1130 and Q1132 before the second
answer; the revised words are the words that the user agreed to. This entry holds only the items of the first
public-API lane:

1. **Q1106.** A declared public Python API for host applications: a spec section and an export list. Yes.
2. **Q1107.** A public way to find the frame rings of open cameras and to learn when a ring was rebuilt. Yes.
3. **Q1108.** The contract "ring frame k of every camera of a group is group frame k", also after the gate is
   removed, and a cheap newest-frame-number read that copies no image. Yes to both. (Replaced by item 12,
   Q1139.)
4. **Q1129.** `close_camera_groups` returns the cameras that failed to close, with their error text, instead of
   only logging; it still never raises partway. Yes.
5. **Q1130 (revised).** Publish the group frame of each ring's first frame; leave ring frame numbers as they are.
   Yes.
6. **Q1131.** A per-group ring generation in the state so a host knows when to re-attach, including a spare-place
   join. Yes.
7. **Q1132 (revised).** Keep the earlier decision (no public `head`/`closed` on the reader); state the probe
   pattern in the public API text. Yes.
8. **Q1133.** Do Q1130 to Q1132 as the first of the public-API lanes, ahead of the take reader. Yes.

For Q1139 to Q1142 the user wrote: "Q1139 - explain this further and it's impact. / Q1140 - take the QSV path out
of live code for now, and put re-introduction of it into the lockstep gate removal stage. Keep QSV testing in
certify as we still want to know if it works on other machines. / Otherwise agree to Q1139-Q1142". The items of
this lane:

9. **Q1140.** Not one of the offered options: take the Quick Sync (QSV) path out of live code for now; its
   re-introduction belongs to the lockstep gate removal stage; keep the Quick Sync testing in certify. Another lane
   does this.
10. **Q1141.** Publish a take's first group frame in the later lane that gives "stop recording" a typed result.
    Yes.
11. **Q1142.** The ring reader gets one new read-only property for the group frame of the ring's first frame
    (amends ADR-9G2W item 4). Yes.

Then the user wrote "Q1139 agree" to the final form of the question:

12. **Q1139.** The label on each ring (the group frame of its first frame) is built now; no "newest frame number"
    call is built now; zero-copy reading and the newest-number read go on the list for after the 2.0.0 release; no
    promise is made about frame matching after the gate is removed. This replaces both parts of Q1108.

On 2026-12-03 the user wrote "agree" to the recommendation of each of Q1151 to Q1153. The question and the
recommendation, as he saw them:

13. **Q1151.** "When closing one camera's ring fails during a camera change, such as an untick, a retry or a mode
    change, should the change carry on and the failure be reported when the cameras are finally closed? Before, the
    request failed there and then with an error, and the rest of that change was skipped." Recommendation: "Yes,
    with one addition: the response to that change should also carry a warning, so the UI shows it at the time and
    not only in a log. The camera can be reopened either way, since it gets a new ring." Agreed.
14. **Q1152.** "When the only failure in closing a group is a ring, should the close report it? That means an error
    from the close request, the camera named in the result a host receives, and a failed step in certify. Before,
    it was only logged." Recommendation: "Yes. A leaked ring is a real close failure, and a host can only act on
    what it is told. The group still leaves the list, which is the fix above." Agreed.
15. **Q1153.** About T-CAP-226: "Delete it? The alternative is to rewrite it with a test-only stand-in encoder that
    holds one frame." Recommendation: "Yes, delete it. ... The phase 8 item that brings Quick Sync back must state
    the pairing rule again and bring a test with it." Agreed.

## Reason

The decisions of the user of 2026-12-02, on the asks of the host FreeMoCap and a study of the frame rings as a
host sees them. The proposed design is
[ADR-241P](241P-choices-of-the-design-of-the-first-public-api-lane.md).
