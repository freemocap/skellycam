# 9SG6 — Choices of the fixes of the replug retest

**Status:** proposed, 2026-12-16 (lane `camera-live-findings`, from the real-camera retest of the user on 2026-12-16).

## Decision

The retest of 2026-12-16 unplugged and plugged in a Logitech C922 two times in a group with a Razer Kiyo Pro. The
coordinator session gave four findings. This entry holds the choices of the lane for three of them, and one more change.

1. **The camera number of a `dead` camera (finding 2).** The whole-request check of the server keeps `camera_index`
   unique only among the cameras that can stream after the request. A `failed` or `dead` camera that the request does
   not retry (`retry_camera_ids`) is not counted, and nor is a camera that a carry keeps failed
   (`CameraGroupManager._stays_failed`). A retry of the camera with a number that another camera holds still gets 422.
   [`specs/camera-requests.md`](../../specs/camera-requests.md#81-the-rule) 8.1 states it; T-REQ-223, T-REQ-224.
2. **The modes of a replugged held camera (finding 3).** A held camera with read modes that a detection no longer
   lists keeps its stored row in `absent_held` of the manager while it is held. Each later detection of the route
   takes that row into its `known`. Item 6 of 7.6 then copies the modes when the USB link is the same, with no
   activation and no `needs_detect`. [`specs/windows-capture.md`](../../specs/windows-capture.md) 7.6 item 13 states
   it; T-CAP-344.
3. **The row slot (finding 4).** `rowEnd` of the host is on the first line of the camera row, directly after the gear,
   in a box of the height of the gear and centred on it. A click in it does not open the settings.
   [`specs/shared-packages.md`](../../specs/shared-packages.md) 5.3 states it; T-PKG-9.
4. **The message strip of a host.** `.message-stack` and `.message-stack:empty` of FreeMoCap move into
   `@skellycam/style` (`packages/style/styles/components.css`), next to `.operation-error-banner`. The anchor keeps the
   name `--progress-card-floor`; its fallback `0px` puts the stack on the bottom edge when a host has no such anchor.
   SkellyCam uses no message strip.
5. **The quick replug.** Item 11 of the reopen list of 1.8 states the limit: a replug that no detection sees gets no
   automatic reopen.

Finding 1 (a tick of a camera that the server holds as failed) is not built. It changes the rule of Q1078 and the
Kiyo Pro wedge rule (`device-removed` is a wedge code), so the user decided it (Q1711, [ADR-7JZK](7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md)).

## Reason

1. On Windows `camera_index` is the place of the camera in the device list. An unplug moves the numbers of the
   cameras after it, so the rescan gave the Kiyo Pro the number 6 of the `dead` C922, and the renumber apply got 422.
   A rule in the UI (keep the old number while a kept row holds it) does not cover a replug that puts the device at
   another place in the list: the renumber or the reopen then collides with the number that the server still holds
   for the `dead` camera. The number of a camera that cannot stream has no effect, so the server check is the one
   place that covers each order. A take uses only the cameras that stream (`group_take.py`).
2. The C922 was held (`removed_failed` after the Close of its tile), so the rescan did not read it, and its stored modes
   went at the rescan of the unplug, because each result replaces the last one. Item 13 already keeps the stored modes
   of a held camera that stays plugged in, because a copy activates nothing. The same holds for a camera that is
   unplugged for a time.
3. The user asked that the realtime icon of FreeMoCap lines up with the gear. The slot was centred on the whole row,
   which has more lines than one.
4. The coordinator asked for it: the rules of the banner are already in the package.

## Consequences

- While a `dead` camera is unplugged, two rows can show the same number: the `dead` one and the camera that the rescan
  moved to its place.
- A replug on the same link keeps the stored modes also when a firmware update changed them. Detect reads them
  again (as item 6 of 7.6 already says).
- Not verified with a real camera: the replug order of Windows, and the two server fixes with a real unplug. The
  tests use fake sources and a fake detection backend [NV].

## Alternatives rejected

- The UI keeps a number while a kept row holds it: it fails when the replug changes the order (Reason 1).
- The kept `dead` row gets a new number: the server keeps the number of the request until a request names the
  camera, and a request for a `dead` camera with no retry changes no number.
- A Detect at each replug: it reads a held camera, which item 13 forbids with no act of the user.
