# 8Y9N — One message per camera row

**Status:** absorbed into [`specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames`](../../specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames), [`specs/camera-requests.md#15a-the-texts-of-a-slow-camera`](../../specs/camera-requests.md#15a-the-texts-of-a-slow-camera), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#28-ui`](../../specs/camera-requests.md#28-ui), [`specs/camera-requests.md#35-what-the-label-shows`](../../specs/camera-requests.md#35-what-the-label-shows), [`specs/camera-requests.md#36-api-and-ui-changes`](../../specs/camera-requests.md#36-api-and-ui-changes), [`specs/shared-packages.md#53-skellycamcameras-u-4-u-9-p-7`](../../specs/shared-packages.md#53-skellycamcameras-u-4-u-9-p-7), 2026-12-17 (commit to dom/accept-p1ms-8y9n; was accepted, 2026-12-17 (the user, in the supervising session, with item 8 added; commit to dom/accept-p1ms-8y9n); was proposed, 2026-12-17 (the user, through the FreeMoCap session; the entry is filled by an agent)).

## Decision

1. A camera row shows at most one message, as plain text with no box, in a slot that always takes one line (a longer message wraps). The list top has one such slot too. No row moves when a message of one line comes or goes, and a tick or an untick moves no row. The checkbox of a row stays on the line of the name.
2. The message is the first of: the failure of the camera, with the retry hint; then the exposure message, the first of: no manual exposure; `No working exposure found at <mode rate>fps - Try adding more light` (the search failed, and the camera does not deliver more frames than its mode rate); the slow text of [G3] (`Camera is slow. Try adding more light`) or the more-frames text; `Setting exposure…`; `Auto: no value found yet`; `Add light`; the clamped text; then the first warning of focus or gain (`Focus not set`, `Gain search failed`, with the warning text as the tooltip); then `Opening…` or `Closing…`; then the device note.
3. A slow camera whose search did not fail keeps the G3 text. A slow camera whose search failed shows the new text only. This changes the "in every case" of specs/camera-requests.md 1.5a.
4. A thin line is between two camera rows. A row has no box. The settings of a camera are plain values with no box in one strip with its own shade. The strip is as wide as its values. The connection chip keeps its box and place.
5. A message that tells of a problem is in the warning colour: a failure, the no-working-exposure text, the slow text, the more-frames text, `Add light`, and a focus or gain warning (Dom, 2026-12-17). Each other message, for example `Setting exposure…`, is gray.
6. The host slot of the row is `beforeSettings`: the first item of the settings line, before the settings, as upstream FreeMoCap has its real-time switch (Dom, 2026-12-17). It replaces `rowEnd` by the gear (specs/shared-packages.md 5.3).
7. A hover highlights only the button under the pointer (the gear, or the host's slot). The settings target of the row has no hover highlight and does not move when it is pressed. A click on the row still opens the settings (Dom, 2026-12-17).
8. The message line at the top of the list shows one text, by priority: the no-spare-place or ring-not-closed warning, then the rate reason, then the rate note (or the 60 fps check). The other texts are its tooltip (Dom, 2026-12-17).

## Reason

Dom's scenario: Cam 5 at 30 fps showed three similar messages, one in a box, and the list moved when they came and went. After a test in FreeMoCap, Dom saw the rows bounce at a tick and an untick, asked for the problem messages in orange, the real-time switch back on the left, and a hover highlight only under the button.

## Consequences

`specs/camera-requests.md` 1.5a and 1.8 state the change of item 3 and cite this entry. The entries F2KY, JK79 and KG00 (absorbed) and 379P (superseded by 6QFG) also state the old "Camera is slow" rule. They keep their status: a change of the text under a heading that an entry links does not supersede that entry (the Rules of the skill `change-decision-log`). FreeMoCap renames its `rowEnd` host value to `beforeSettings`.

## Open work

None.
