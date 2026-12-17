# 31CX — Choices of the first build review of the hung camera

**Status:** absorbed into [`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves), [`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), [`specs/certify.md#362-the-check-catalogue-for-each-level`](../../specs/certify.md#362-the-check-catalogue-for-each-level), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1388; commit to dom/decisions-q1382; was proposed, 2026-12-03 (agent of the lane `dom/hung-camera`))).

## Decision

The first review of the build of [ADR-K9S3](K9S3-choices-of-the-hung-camera-design-lane.md) found five points. The
rules are in `windows-capture.md` 7.6 items 17 to 19, `camera-requests.md` 1.8 and `certify.md` 3.6.2.

1. **A Detect says whether a click started it.** `POST /camera/detect` gets the query flag `user_act`, default
   false. Only with `user_act` true does a Detect hold only `hung_camera_ids` and read the other held cameras of
   7.6 item 13, also a released camera. With no flag, a Detect holds each camera of `held_camera_ids()` and passes
   the stored rows of those cameras as `known`, so a held camera keeps its stored modes and is not activated; each
   other camera is read as before. The Detect button, the button of the tree header, the button of the settings
   window and the menu send `user_act`; the four effects that run Detect when the list is empty send no flag
   (`AUTO_DETECT`). This changes the automatic Detect for each held camera, not only a released one: before this
   lane, it read the cameras of `closed_failures`, the failed and dead cameras of a group and the open cameras of
   a group. Now it does not activate them, and each keeps the modes of the stored result, or has no modes and
   `needs_detect` when the stored result has none.
2. **A cancelled request keeps its hang.** The detection thread runs in a task that the cancel does not end. When
   the request is cancelled, the task records a hang of its result in `hung_camera_ids` when it ends.
3. **The certify check `system:camera-links`** (Windows, both levels, `record-only`) gives the fact of 7.6 item
   18 that is `[NV]`: it counts the present interface links of `KSCATEGORY_VIDEO_CAMERA`
   (`CM_Get_Device_Interface_List`), the links of `detect` and the links of `detect` that are interface links. It
   activates no camera and reads no mode. The report holds counts only, because a link can hold a serial number.
   The row comes right after `system:quick-sync`. On Windows, the rate rows of full now come after it.
4. **Three orders of the apply change** with item 6 of ADR-K9S3: the 409 checks of the take come before the 422
   content checks; `adopt_search_results` does not run for a request refused by them; the check of `closes`
   covers an existing group too.
5. **Test IDs.** T-CAP-261 to T-CAP-268; T-REQ-152 and T-REQ-153; T-CERT-185 (T-CERT-179 is in use on
   `dom/certify-close`). T-CAP-204, T-CAP-246, T-CAP-253, T-CAP-254 and T-CAP-260 change.
6. **How a detection holds an open camera** (the user decided that it does: Q1165,
   [ADR-7NM0](7NM0-decision-of-the-user-on-detect-and-open-cameras.md)). An open camera is a camera of a group
   whose status is not `failed` or `dead`, or a camera of `opening_camera_ids`. A Detect of the user reads a
   `failed` or `dead` camera of a group (ADR-13D4 item 13). It passes the stored rows of the open cameras as
   `known`. An open camera with no stored modes has `modes_read` and `needs_detect` false. The hold of a pass is the
   state at its start. An apply takes `detect_lock` also with no detection (the user decided this: Q1166,
   [ADR-DSD9](DSD9-decision-of-the-user-camera-changes-wait-for-a-detection.md)) and, under it, puts its selected
   cameras in `opening_camera_ids` until it ends. One path still gives a camera in both `hung_camera_ids` and the
   configs of a group: a `failed` camera of a group that hangs in a Detect of the user. No path opens it: an apply
   removes it from the request, and `fall_back` leaves out each hung camera. The fall back of the watch starts no
   camera process again, so it needs no lock and no entry in `opening_camera_ids`. Tests T-CAP-263 to T-CAP-268.

## Reason

1. Four effects ran a full Detect at each reload and for each second client (review finding 1). A default that
   holds is safe for a client that forgets the flag. The stored rows keep the modes of an open camera in the list.
2. A UI that closes during a rescan must not let the next rescan read the hung camera again (finding 4).
3. A removal needs no unplug to be compared: the interface list holds the same links as the notifications
   (finding 3). The `[NV]` stays until a report gives the counts.
4. A refused request changes nothing; a close during the wait ends each apply (finding 5).
6. Q1165 protects a working camera; a `failed` or `dead` camera has no stream. Without the lock and the set, an
   apply opened a camera while a detection ran (T-CAP-264). An apply removes each hung camera from the request,
   and the fall back retries only the failures of that request, so no check in `fall_back` is needed.

## Alternatives rejected

- A flag whose default reads the held cameras (`automatic=true` for the effects): a client that forgets it reads
  a released camera.
- An automatic Detect with the whole stored result as `known`: it would also stop the read of the cameras that
  are not held, which the effects read before this lane.

- For item 6: a Detect that also holds each `failed` or `dead` camera of a group: it changes ADR-13D4 item 13.

## Open work

See [open-work.md](../open-work.md): lane C.
