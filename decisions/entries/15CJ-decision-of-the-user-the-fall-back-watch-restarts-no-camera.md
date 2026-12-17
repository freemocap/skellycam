# 15CJ — Decision of the user: the fall-back watch restarts no camera (Q1168)

**Status:** absorbed into
[`specs/camera-requests.md#24a-the-fall-back-in-the-code`](../../specs/camera-requests.md#24a-the-fall-back-in-the-code),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
2026-12-04 (commit to dom/hung-camera; was accepted, 2026-12-03 (user, Q1168 with a condition, and
Q1173 on 2026-12-04; relayed by the supervisor)).

## Decision

The word of the user was "agree". The question that he saw:

"The fall-back watch no longer restarts cameras: the hung-camera lane changed the group's automatic "this camera
is too slow" watch so it restarts no camera process. Before, it could restart a slow camera that had failed or
died by the time the watch fired. Now only an apply or "Update Cameras" restarts one. The review of this is still
running, and I don't yet know whether the old restart was your decision or a lane choice. If the review finds no
safety problem with the new behaviour, may it stay?"

The recommendation that he saw: "Yes. It keeps "no camera is opened without a user act" simple, and it matches
your never-revive rule. If the review finds a real loss for the user, I hold the lane and ask you instead."

The answer had this condition, in the words of the owner: "the fall-back watch restarting no camera may stay IF
the review finds no safety problem; if the review finds a real loss for the user, hold the lane and ask".

The review found no safety problem, and it found a real, narrow loss for the user. The loss: a slow camera that failed or died with a code that is
not a wedge code before the watch fired restarted at 30 fps before; now it stays failed, with
`camera_not_retried`, until the user clicks "Update Cameras". A camera that is only slow still goes to 30 fps:
the fall back changes its settings in its running process (`changed`, `needs_reopen`).

The owner then answered Q1173 on 2026-12-04, in his words: "Q1173-1177 agree". The question that he saw: "Q1173 -
Accept the watch loss? With the fall-back watch restarting no camera, a slow camera that failed or died with a
non-wedge code before the watch fired stays failed until "Update Cameras". Merge with that?" The recommendation
that he saw: "Yes; queue the smaller fix (the watch shares the detection lock so it can restart safely) as a
follow-up with a design review." Thus the condition of Q1168 is met: the owner accepts the loss.

Thus the fall back that the watch starts has an empty retry list. This changes items 3 and 5 of
[ADR-1T0S](1T0S-choices-of-step-4-one-frame-rate-and-the-fall-back.md) for the watch only: the fall back inside an
apply keeps the retry list of item 3 (each slow camera, except the wedge codes of
[ADR-Z7F3](Z7F3-choices-of-fix-lane-3.md) and each camera of `hung_camera_ids`). ADR-1T0S stays absorbed; its
heading in `camera-requests.md` 2.4a cites this entry beside the changed rule.

## Reason

1. The reasoning of the lane, not of the owner: with no restart, the watch opens no camera that a detection does not hold
   ([ADR-31CX](31CX-choices-of-the-first-build-review-of-the-hung-camera.md) item 6), and no camera opens with no
   act of the user.

## Open work

1. The follow-up of Q1173: the watch shares the detection lock, so that it can restart a camera safely; a design
   review comes first. `open-work.md` (lane C) states it.
