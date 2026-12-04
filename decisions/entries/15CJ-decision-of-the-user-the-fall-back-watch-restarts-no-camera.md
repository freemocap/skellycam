# 15CJ — Decision of the user: the fall-back watch restarts no camera (Q1168)

**Status:** accepted, 2026-12-03 (user, Q1168, with a condition; relayed by the supervisor).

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

The answer of the owner on that loss is awaited (Q1173). Until he answers, the code and the specs keep the fall
back of the watch with an empty retry list, as below, and the lane is held.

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

1. Q1173: the owner decides on the loss above. Until then this entry stays `accepted`: the rule "Open work of the
   entry does not stop the absorb when `open-work.md` states that work in full" of the skill `change-decision-log`
   does not apply, because `open-work.md` names Q1173 only.
