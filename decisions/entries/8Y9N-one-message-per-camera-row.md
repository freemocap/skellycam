# 8Y9N — One message per camera row

**Status:** proposed, 2026-12-17 (the user, through the FreeMoCap session; the entry is filled by an agent).

## Decision

1. A camera row shows at most one exposure message, as plain gray text with no box, in a slot that always takes one line (a longer message wraps). The list top has one such slot too. Nothing in the list jumps when a message comes or goes.
2. The message is the first of: no manual exposure; `No working exposure found at <mode rate>fps - Try adding more light` (the search failed, and the camera does not deliver more frames than its mode rate); the slow text of [G3] (`Camera is slow. Try adding more light`) or the more-frames text; `Setting exposure…`; `Auto: no value found yet`; `Add light`; the clamped text.
3. A slow camera whose search did not fail keeps the G3 text. A slow camera whose search failed shows the new text only. This changes the "in every case" of specs/camera-requests.md 1.5a.
4. Each camera row has a thin border. The row of settings chips has its own shade. The connection chip keeps its box and place.

## Reason

Dom's scenario: Cam 5 at 30 fps showed three similar messages, one in a box, and the list moved when they came and went.

## Consequences

When the user accepts this entry, `specs/camera-requests.md` 1.5a and 1.8 and the entries F2KY, JK79, KG00 and 379P need the change of item 3. The failure, note and retry-hint lines of a row are still conditional lines.

## Open work

None.
