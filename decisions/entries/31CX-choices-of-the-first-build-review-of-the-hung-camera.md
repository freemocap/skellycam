# 31CX — Choices of the first build review of the hung camera

**Status:** proposed, 2026-12-03 (agent of the lane `dom/hung-camera`; the user did not decide these points).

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
4. **Three orders of the apply change** with item 6 of ADR-K9S3: the 409 checks of the take come before the 422
   content checks; `adopt_search_results` does not run for a request refused by them; the check of `closes`
   covers an existing group too.
5. **Test IDs.** T-CAP-261 and T-CAP-262; T-REQ-152 and T-REQ-153; T-CERT-185 (T-CERT-179 is in use on
   `dom/certify-close`). T-CAP-204, T-CAP-246 and T-CAP-254 change.

## Reason

1. Four effects ran a full Detect at each reload and for each second client (review finding 1). A default that
   holds is safe for a client that forgets the flag. The stored rows keep the modes of an open camera in the list.
2. A UI that closes during a rescan must not let the next rescan read the hung camera again (finding 4).
3. A removal needs no unplug to be compared: the interface list holds the same links as the notifications
   (finding 3). The `[NV]` stays until a report gives the counts.
4. A refused request changes nothing; a close during the wait ends each apply (finding 5).

## Alternatives rejected

- A flag whose default reads the held cameras (`automatic=true` for the effects): a client that forgets it reads
  a released camera.
- An automatic Detect with the whole stored result as `known`: it would also stop the read of the cameras that
  are not held, which the effects read before this lane.

## Open work

See [open-work.md](../open-work.md): lane C.
