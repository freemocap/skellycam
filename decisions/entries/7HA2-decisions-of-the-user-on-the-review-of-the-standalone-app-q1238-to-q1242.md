# 7HA2 — Decisions of the user on the review of the standalone app, Q1238 to Q1242

**Status:** absorbed into [`specs/player.md#83-the-tile-interface-l6-agent-25-agent-26`](../../specs/player.md#83-the-tile-interface-l6-agent-25-agent-26), [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/player-legacy.md#phase-6-player-specification-step-6c-part-1-playback-of-freemocap-v1-recordings`](../../specs/player-legacy.md#phase-6-player-specification-step-6c-part-1-playback-of-freemocap-v1-recordings), 2026-12-08 (commit to dom/speed-f8-near; was accepted, 2026-12-08 (user, his answers of 2026-12-08; commit to dom/native-jpeg)).

## Decision

On 2026-12-08 the user reviewed the standalone app. The supervisor asked these questions. Each is the question
that the user saw, word for word, with its recommendation.

> **Q1238** - **Draw callback in the preview tile for FreeMoCap overlays**: Do I add an optional callback to the
> tile in `skellycam-ui/src/player/`? The tile would call it at the end of each draw, with the canvas context and
> the rectangle of the image, so that FreeMoCap can draw its skeleton and Charuco overlays on the same frame as the
> image. skellycam itself would not use it; with no callback the tile draws as it does today.
>
> Recommendation: Yes, but only after FreeMoCap sends its exact callback signature, which its port plan is working
> out now. It would be a UI-only lane after the style lane: spec and test first, one review. It adds one optional
> field to the tile's interface, which is the only change to what FreeMoCap copies.

> **Q1239** - **Which states show a label**: Besides "Ready", four states are not a problem: Starting, Waiting,
> Checking and Recording. Do they keep their label, so that only "Ready" is hidden?
>
> Recommendation: Yes. Starting, Waiting and Checking explain why a preview is black or not yet trusted, and
> Recording tells you a take is running. The lane builds it this way now. Say "no" and I hide those four too, so
> that a label shows only for Failed, Dead and Too slow.

> **Q1240** - **When the legacy reader is built**: Your order is the test changes of skellycam-2c, then step 3c
> (focus and gain). Do I start the legacy reader as its own lanes beside 3c, beginning with its failing tests?
>
> Recommendation: Yes. It is UI-only work in the player folder with no camera code, so it does not collide with
> 3c, and FreeMoCap cannot remove its own video player until it exists. It is large: 77 tests, an H.264 path and a
> second decoder for older `mp4v` files. It would make the machine busier during 3c, and the "no push until 3c is
> complete" rule would cover it too unless you say otherwise.

> **Q1242** - **Same frame on every preview at a pause**: Do I build that as a lane after the two current ones
> are merged?
>
> Recommendation: Yes, if matching frames at a pause matter to you for checking sync by eye. It is small, but it
> adds to what you review before your "good". Say "later" and I record it as open work.

The answers of the user, word for word:

- "Q1238 yes"
- "yes" (to Q1239)
- "Q1240 no, revert my decision with freemocap for now. Use the legacy player for any old recordings, but keep the
  work to move to a single player for new and old recordings for later."
- "Q1242 yes, but do it after the focus and gain work"

The rules:

1. **Q1238.** The tile of `skellycam-ui/src/player/` gets an optional draw callback for the overlays of a host.
   With no callback, the tile draws as before. The lane that builds it gives the signature in `specs/player.md`.
2. **Q1239.** A preview tile in the state `ready` shows no state label. The states Starting, Waiting, Checking
   and Recording keep their label (`specs/preview-4b.md` 5.4).
3. **Q1240.** The legacy reader of `specs/player-legacy.md` is not built now. An old recording opens in the old
   video player. One player for old and new recordings is later work.
4. **Q1241 was withdrawn.** It asked which Electron version the shared player supports. FreeMoCap moves to the
   Electron version of skellycam on its side.
5. **Q1242.** At a pause, each preview tile of a group must freeze on the same group frame. The UI asks the server
   one time for that frame of each camera. This work comes after items 1 and 2 of step 3c
   ([ADR-4RBJ](4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md)).

## Reason

These are the answers of the user. The other requests of his review are in the entries of the lanes that built
them, marked [U].

## Open work

[open-work.md](../open-work.md)
