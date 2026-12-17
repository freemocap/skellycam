# ASB7 — Choices of the tile draw callback lane

**Status:** absorbed into [`specs/player.md#83-the-tile-interface-l6-agent-25-agent-26`](../../specs/player.md#83-the-tile-interface-l6-agent-25-agent-26), [`specs/player.md#123-test-list`](../../specs/player.md#123-test-list), [`specs/capture-timings.md#7-the-shared-tile-u-q586-u-q587-16`](../../specs/capture-timings.md#7-the-shared-tile-u-q586-u-q587-16), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The tile of `skellycam-ui/src/player/` gets the optional draw callback of a host. `specs/player.md` 8.3 and 7.3 and
`specs/capture-timings.md` 7 state it. These choices of the lane wait:

1. **The signature** is the signature of FreeMoCap, with no change: `TileOptions.draw?: TileDraw`,
   `TileUpdate.drawData?: unknown`, `TileDraw = (ctx, info: TileDrawInfo) => void`, and `TileDrawInfo` with
   `width`, `height`, `data`, `label` and `row`. The player passes the row in one more optional field,
   `TileUpdate.row?: number | null`. The page entry `index.ts` exports the types `TileDraw` and `TileDrawInfo`. No
   existing name, field or signature changes.
2. **The transform** is `setTransform(s, 0, 0, s, (W − width × s) / 2, (H − height × s) / 2)` in the backing pixels
   W × H of the canvas, with s the contain scale. The upright image fills that rectangle, so the rotation needs no
   term of its own: it only swaps `width` and `height`. The host draws in upright image coordinates; the info does
   not hold the rotation (whether FreeMoCap needs `rotationCwDeg` in the info is open with the FreeMoCap session).
   The clip is `rect(0, 0, width, height)`, then a new path. All are between `save()` and `restore()`, after
   `drawImage` and before the text boxes.
3. **The data and the row belong to the image.** The tile keeps `drawData` and `row` with the image, in the same
   place where it sets the image. Thus a superseded update drops them with its JPEG, a JPEG that does not decode
   keeps the old ones, an update with no new image does not change them, and `blank` and `close()` drop them.
4. **The label** in the info is the label of the newest update (the label of the text boxes) when the image has a
   row, and null when it has no row. This gives "playback: the label; preview: null" with no flag for the caller.
5. **A failure** of the callback: the tile catches it, reports it with `console.error` one time for each callback
   function, and draws the text boxes. The next draw calls the callback again.
   The tile gives its own state back also when the host leaves a `save()` open (a throw between its `save()` and
   `restore()`, or no `restore()`) or does one `restore()` too many: it sets `lineDashOffset` to a mark value before
   its `save()` and calls `restore()` after the call until the mark is back (at most 1024 times). Not `ctx.reset()`
   (in Chrome since 99): it also clears the canvas, so the image would need a second draw.
6. **The timing.** The callback runs inside the `ui_draw` bracket and has no step id of its own. A step id such as
   `overlay_draw` must also go into `STEPS` of `skellycam/core/capture_timings.py`, because T-TIM-22 (Python) and
   T-TIM-24 (TypeScript) hold the copy in `tile/timings.ts` equal to that table. A change of Python product code and
   of a Python test is outside a UI-only lane, so the lane stopped there. The options for the user:
   - A: add `overlay_draw` (`work`, `frame`, `ui_tile`) to `STEPS` of `capture_timings.py`, to table 3.1 and 8.5,
     to `STEP_TABLE` of `test_statistics.py`, to the copy and to the handle of `timings.ts`, with the count 24 to 25
     in T-TIM-24; the tile then takes the time of the callback out of `ui_draw`. `version` stays 1 (6.7). A lane
     that can change Python does it.
   - B: a step table of the UI only in `timings.ts`, beside the copy. Python does not change, but the two summary
     functions then know different ids.
   - C (built now): no step. `ui_draw` holds the callback; a host measures its callback in the callback, as
     T-PLAY-106 does.
7. **The live preview of skellycam** (`PreviewTiles`) does not pass `drawData`: skellycam has no overlay. A host
   with its own live preview gives `drawData` in its own `tile.update` calls, so the API is complete for it.
8. **The benchmark T-PLAY-106** feeds the tiles alone (no server), as the player benchmarks do, with one update in
   flight for each tile. It measures `TaskDuration` (CDP), the callback time around the callback, `ui_draw` and
   `ui_jpeg_decode`, with and without the callback, at 30 and 60 fps. Its limit is the 0.5 of B-3 ([ADR-0ZKW](0ZKW-first-run-of-the-step-4b-preview-benchmarks.md)). It does
   not run in a test tier.
9. **The FreeMoCap files.** `tests/bench/freemocap/freemocap-skeleton-draw.ts` is the renderer of FreeMoCap with a
   header that names its source (freemocap commit a4636199, file
   `freemocap-ui/src/services/server/server-helpers/image-overlay/skeleton-overlay-renderer.ts`); it takes the types
   from the player module. The 795 kB `synthetic-skeleton.json` is not in git: `synthetic-skeleton.ts` is a port of
   its generator with the same random generator and seed. No size rule refuses the JSON, but a script rebuilds it.

## Reason

The signature is the request of FreeMoCap, and the user agreed with FreeMoCap that the callback runs on the main
thread before the text boxes. A transform in upright image pixels lets the host draw with the coordinates of its
tracker. Data that lives with its image cannot draw a skeleton on the wrong frame. The step id is a contract of the
Python table, so the lane builds the option that changes no contract.

## Evidence

- The port of the generator gives the same 300 frames as the JSON of the FreeMoCap session: 123,300 values, 0
  differences, and the same names and connections (a comparison script in the scratch folder of the lane, Node
  24 with `--experimental-strip-types`, 2026-12-08).
- The tests: T-PLAY-101 to T-PLAY-105 (`specs/player.md` 12.3). They failed before the code and pass after it.
- T-PLAY-106 is built and not run: the test machine was under load from other sessions.

## Alternatives rejected

- A tracked `synthetic-skeleton.json`: 795 kB of data that a script rebuilds.
- `drawData` through `PreviewTiles` of skellycam: a path that skellycam does not use.

## Open work

[open-work.md](../open-work.md)
