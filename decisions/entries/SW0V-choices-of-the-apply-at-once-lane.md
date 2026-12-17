# SW0V — Choices of the apply-at-once lane

**Status:** absorbed into
[`specs/camera-requests.md#18a-each-setting-applies-at-once`](../../specs/camera-requests.md#18a-each-setting-applies-at-once),
[`specs/camera-requests.md#18b-the-order-of-the-requests-camera-safety`](../../specs/camera-requests.md#18b-the-order-of-the-requests-camera-safety),
2026-12-09 (commit to dom/answers-q1462; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-09 (agent, the lane dom/ui-apply-at-once; built on these choices)).

## Decision

The choices of the lane for [ADR-1P9T](1P9T-decisions-of-the-user-each-camera-setting-applies-at-once-q1433-to-q1438.md).
[`camera-requests.md`](../../specs/camera-requests.md) 1.8a and 1.8b state them; the marks [SW0V n] there are the items.
The user decided the parts of items 1, 5 and 8 that he answered (Q1451, Q1453, Q1454) and the rule of item 18 (Q1457)
in [ADR-Z35A](Z35A-decisions-of-the-user-on-the-choices-of-the-apply-at-once-lane-q1451-to-q1457.md). These items keep only the choices that he did not answer.

1. The box `CameraGridSettingsModal.tsx` is the only settings UI of a camera in the app. The row of the side bar and
   the tile open it. The side bar is `CameraConfigSidebarPanel.tsx` (`LeftSidePanelContent.tsx` mounts it); its camera
   rows open the box. The app does not mount `CameraConfigPanel.tsx`, the panel stack and the tree view files since
   commit 05433c39e.
2. The triggers: a pick of a segment or of a list item; for a slider, pointer up, key up and blur; for the exposure
   number, a click of minus or plus, Enter and blur.
3. A request holds only the camera of the change, with its whole desired config. A difference that waits for that
   camera goes with it. Since Q1457 an unsent copy does not wait: the close of the box drops it (item 18).
4. One lock for each camera, in this order: a recording, a request that holds the camera ("Applying…"), another
   request or a detection, `starting` or `waiting`, `adjusting`. While any request of the UI runs, each camera is
   locked: the server takes one change at a time. The UI does not queue a change.
5. A network error of the fetch counts as a refusal (Q1454). An answer 200 that reports a failed camera keeps the
   change (ADR-Z7F3).
6. A change that the UI does not send now stays in the desired config: a camera with no group, unticked, `failed` or
   `dead`, or locked by a race.
7. "Update Settings" sends each camera that streams, has no lock and has a difference. It is enabled only when such a
   camera exists and no recording and no request of the UI runs.
8. "Reset" of one camera keeps the frame rate (one value for all cameras) and the tick. It sets
   `focus: 'auto'` when the status gives focus `auto: false` and `auto_supported: true`, else null.
9. "Reset all" sits at the place of "Clear" in the footer of the box. Its question shows in the footer, with "Cancel"
   and "Reset". It keeps the ticks: the old "Clear" ticked each camera, and while cameras are open a tick opens a
   camera.
10. During a recording each control of the box is locked, also "Copy to N others", "Update Settings", "Reset" and
    "Reset all". The box does not call `requestGuardedAction`.
11. The disabled reason of the focus and gain sliders during a recording becomes the text of the lock, so the box
    shows one text.
12. The key `clearCameraSettings` leaves `en-english.json`. The other locale files keep it unused until a cleanup.
13. `hasConfigMismatch` keeps its meaning. No component shows it, and the lane adds no mark.
14. A reset of a camera in `AUTO` starts no new search. "Search again" searches.
15. A slider value or a typed number that is not released before the box closes is not sent.
16. A lost server connection ends the lock and puts the applied configs back. No time limit, no retry. A late answer
    does not put them back again.
17. The gap between the answer of a resolution pick and the live state `adjusting` gets no UI rule (a pick there gets
    409, with no camera write).
18. The exact rule of Q1457: the box keeps the desired configs of the other cameras from before the first copy. "Update Settings" and "Reset" of "Reset all"
    drop that memory. The close puts these configs back, with no request.

## Reason

1. The code: `CameraTreeItem.tsx` renders `CameraGridSettingsModal`, and no file renders `CameraConfigTreeSection`
   (commit 05433c39e replaced it).
2. A release is the end of a move. A key up after each arrow key is the end of a keyboard move.
3. The server takes a whole config for each camera. A smaller request needs a server change.
4. `_check_busy` of `camera_group_manager.py` refuses a second apply request with 409 while one runs
   (`request_runs`), and `_check_request` refuses a changed config of a camera in `starting`, `waiting` or
   `adjusting`. A queue hides from the user that a change waits; a disabled control shows it.
5. A request that fails with no answer did not change the camera that the UI knows. A failed camera keeps the edit
   because "Update Cameras" opens it with that config, as today.
6. These are the rules of 1.8 for a camera that is not open.
7. The button must not send a camera that the server refuses (409) or that does not stream.
8. A null focus writes nothing, so it does not give
   auto focus back.
9. The user knows the place of "Clear". A question in the box does not close the box (a click outside closes it).
10. The words of Q1435: no setting can stop a recording.
11. One text for one rule.
12. As the key `recommend` of 1.8.
13. A new mark is a change that nobody asked for.
14. `_apply_change` of `camera_loop.py` keeps the held value of a camera that stays in `AUTO`.
15. The box closes at a click outside; a draft that has no release is not a decision of the user.
16. A time limit can end the lock while the server still changes the camera. A lock that ends early gets 409.
17. The server sends a live state only at a change, so a lock "until the next live state" can stay forever.
18. That config is the one that the user had. The close must not undo "Reset all".

## Alternatives rejected

- A queue of one change for each camera: it hides the wait, and the server takes one change of the group at a time.
- A request for each camera of "Reset all": more requests, and each one locks the group.
- A browser `confirm` dialog for "Reset all": the app has no dialog component for a plain question.
