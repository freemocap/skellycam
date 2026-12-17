# 1P9T — Decisions of the user: each camera setting applies at once, Q1433 to Q1438

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#18a-each-setting-applies-at-once`](../../specs/camera-requests.md#18a-each-setting-applies-at-once), [`specs/camera-requests.md#18b-the-order-of-the-requests-camera-safety`](../../specs/camera-requests.md#18b-the-order-of-the-requests-camera-safety), 2026-12-09 (commit to dom/ui-apply-at-once; was accepted, 2026-12-09 (user, his words of 2026-12-09)).

## Decision

The user asked for a list of each control of the camera settings box and when each applies. Before this entry each
setting went into the desired config, and the button "Update Settings" sent all settings of all cameras. Only
"Search exposure" acted at the click. The user answered, word for word:

> Q1433 - All settings must be applied at once. Clear becomes Reset. Copy to N others is the only one that uses the
> Update Settings button.

Then the supervisor asked Q1434 to Q1438 with a recommendation for each. The user answered, word for word:

> Q1436 - there must also be a per-camera reset button in the pop-out & side bar
> Otherwise Q1434-1438 agree

The recommendations that he agreed, word for word:

> (Q1434) a slider and the exposure number send one request when the user lets go. While a request for that camera
> is in work, its controls show "applying" and take no new change.

> (Q1435) while a recording runs, the controls of the pop-out are locked, with the text "Stop the recording to
> change camera settings". No setting can stop a recording by accident.

> (Q1436) "Reset" applies at once, to all cameras, after one question "Reset all cameras to the default settings?".
> A reset can change the resolution, so each camera can close and open again.

His answer adds to Q1436 a reset button for one camera, in the pop-out and in the side bar.

> (Q1437) The camera panel in the side bar ... the same rule there. Each setting applies at once.

> (Q1438) this lane runs before the push, as a UI lane with one review round. The resolution change at once reopens a
> camera at each pick, so the lane also gets a camera-safety read of its request order.

The rules:

1. Each setting of the camera settings box goes to its camera when the user changes it: rotate, resolution, exposure
   mode, exposure value, the focus slider, the focus button "Auto" and the gain slider.
2. "Copy to N others" only prepares the settings of the other cameras. "Update Settings" sends them. The button has
   no other use.
3. "Clear" becomes "Reset". "Reset" of all cameras applies at once, after the question "Reset all cameras to the
   default settings?". A reset button for one camera is in the pop-out and in the side bar.
4. A slider and the exposure number send one request when the user lets go. While a request for a camera is in work,
   its controls show "applying" and take no new change.
5. During a recording the controls of the pop-out are locked, with the text "Stop the recording to change camera
   settings". No setting can stop a recording.
6. The camera panel of the side bar has the same rule.
7. The lane is a UI lane with one review round, before the push, and it gets a camera-safety read of its request
   order.

## Reason

The words of the user. The reasons that the supervisor gave with Q1434: a slider that sends each small move sends
many control calls in a row, which is a wedge risk for the Kiyo Pro, and the server refuses a second change while
one runs.

## Consequences

The choices that the user did not make (the triggers, the lock, a refused request, where the buttons sit, the
defaults of focus) are in [ADR-SW0V](SW0V-choices-of-the-apply-at-once-lane.md), proposed.
