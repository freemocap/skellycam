# KMJ3 — Decisions of the user on the player module for FreeMoCap, Q1443 to Q1450

**Status:** superseded by [8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md), 2026-12-16 (commit to dom/shared-ui-package; was accepted, 2026-12-09 (user,
Q1443 to Q1450)).

## Decision

No code step is built now. This entry and the spec text are "step 0".

1. **Q1444.** FreeMoCap takes the player module as TypeScript source by path from its sibling checkout
   `../skellycam`. This is the checkout that its Python uses. There is no npm package, no build step and no
   submodule. FreeMoCap pins one recorded skellycam commit.
2. **Q1445.** The module holds the player engine, the tile, the Electron take part (as today), the camera helpers
   and a preview cell. The preview cell holds the canvas, the close X, the failure box with Retry and Close, the
   search box and the paused icon. It has host slots at the top right and at the bottom left. The grid, the playback
   controls, the camera settings pop-out, the camera list, the websocket transport, the store, the i18n and the
   overlay drawing stay in each app.
3. **Q1446.** FreeMoCap shows the name label "Cam <n> · <name>" in the tile, as skellycam does
   ([ADR-WAD0](WAD0-decision-of-the-user-on-the-short-camera-label-on-the-tiles-q1368.md)). FreeMoCap records its
   own side.
4. **Q1447.** The module gives a host the X. The pure request builder `selectionRequest` is optional for a host. A
   host keeps its ticks and sends the apply request itself.
5. **Q1448.** The module stays at `skellycam-ui/src/player/`, with two new subfolders. `cameras/` holds the pure
   helpers `camera-labels.ts`, `camera-state.ts` and `camera-updates.ts`, which are today in
   `skellycam-ui/src/store/slices/cameras/`. `preview/` holds `PreviewCell` and `preview.css`. It is React code and
   imports only `react`.
6. **Q1449.** Only this entry and the spec text merge before the end-to-end test of the user. The code steps merge
   after it, in this order: (1) move the three helper files unchanged into `player/cameras/`; (2) take `PreviewCell`
   and `preview.css` out of `CameraGridCell.tsx` and `CameraView.tsx`, with no change of skellycam behaviour; (3)
   FreeMoCap mounts the cell from its copy; (4) FreeMoCap replaces its byte copy by the import by path.
7. **Q1443.** After the push, with spec and tests first: the take reader gets the media folder as a parameter. Thus
   it can open `annotated_videos/` and `annotated_videos/run-<N>/`. For such a folder, it does not use
   `cameras[].timing` of the manifest to find the pairs. The Electron take handler serves those folders. The format
   source is skellyspecs main at `8f2288781844370a11ab88dea46237acb4ad30b5`: skellyspecs
   [ADR-4WBW](https://github.com/domisjustanumber/skellyspecs/blob/8f2288781844370a11ab88dea46237acb4ad30b5/recording-files/decisions/entries/4WBW-annotated-videos-in-mjpeg-mkv.md),
   rules SFF-897 and SFF-853. Each annotated MKV has its own video timing CSV beside it.
8. **Q1450.** The host gives the take handler its list of allowed recording folders. The host can change the list
   while the app runs. The player does not start to trust remembered folders by itself. This work is built with the
   Q1443 work, after the push.

The draft host interface of the study (`PreviewHost`, `PreviewCamera`, `PreviewCellProps`) is in
[`specs/player.md`](../../specs/player.md) 4.5. It is a draft. The spec step of code step 2 fixes it.

## Reason

The user decided. One source of the module in one checkout, which the Python of FreeMoCap also uses, keeps the two
apps on the same code. A path import needs no package release and no build step.

## Consequences

- Before code steps 1 and 2, their spec step changes the boundary rule of `specs/player.md` 4.2 and T-PLAY-35:
  today the test refuses each of the imports that the new folders need (see Evidence).
- The test list of each code step comes with that step.

## Evidence

Code facts at c7b3cd9bd:

- `camera-labels.ts`, `camera-state.ts` and `camera-updates.ts` in `skellycam-ui/src/store/slices/cameras/` have no
  import. The first line of each is "No imports: the node unit test loads this file directly."
- `CameraGridCell.tsx` holds the search box, the failure box with Retry and Close, and the X (`IconButton`).
  `CameraView.tsx` holds the canvas and the paused icon.
- T-PLAY-35 (`skellycam-ui/src/player/tests/unit/boundary.test.ts`) lets a module file outside `main/` and `tests/`
  import only a module file that names its `.ts` file. Thus `react`, a `.tsx` file and a `.css` file are refused.
  It lets the rest of the UI import only `index.ts`, `main/take-scheme.ts` and `main/bridge.ts` (test code also
  the module folder `tests/`).
- `selectionRequest` is in `camera-updates.ts`.
- The reader (`reader/take.ts`) reads only `synchronized_videos/` and keeps only the pairs that `cameras[].timing`
  names. The handler (`main/take-scheme.ts`) serves the take root and `synchronized_videos/` only.
  `installTakeHandler` takes one `recordingsFolder`, and it allows also the folder picks of the app run.
- skellyspecs at `8f2288781844370a11ab88dea46237acb4ad30b5` (read in `../skellyspecs`): SFF-897 says that a reader
  does not use `cameras` to find the annotated videos of a run. SFF-853 says that an annotated sidecar is not a
  timing sidecar of the take. Item 4 of its ADR-4WBW gives each annotated video its own sidecar beside it.

## Open work

[open-work.md](../open-work.md)
