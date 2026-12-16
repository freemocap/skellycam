# Phase 6 player specification: step 6a, the canvas player for new takes (video only)

Status: accepted by the user, 2026-11-20 (revision 2;
[ADR-YV3V](../decisions/entries/YV3V-acceptance-of-the-phase-6a-player-spec-and-test-list.md); the
agent choices are in
[ADR-4K7V](../decisions/entries/4K7V-phase-6a-player-spec-and-test-list.md)). The decisions Y1 to Y7
([ADR-J2BQ](../decisions/entries/J2BQ-phase-6-player-decisions-y1-to-y7.md)), the later decisions
M1 to M10 and L1 to L8, and the answers U1 and U2
([ADR-4HNY](../decisions/entries/4HNY-missing-frames-m1-to-m10-and-player-decisions-l1-to-l8.md))
are accepted. Section 18 gives each one in full. Revision 2 applies them, the faults of an
independent review (section 15.2) and a cross-check against the recorder spec. The failing tests of
step 6a come before the product code of step 6a.

## 0. How to read this spec

Marks:

- **[Yn]**, **[Mn]**, **[Ln]**: a decision of the user, 2026-11-19 (section 18). **[Un]**: an answer
  of the user, 2026-11-20 (section 18.4). The corrections of 2026-11-20 after the acceptance are in
  [ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md) (proposed),
  except U3.
- **[En]**: an earlier decision of the user that the decision list of 2026-11-19 cites (section 18.5).
  This spec numbers them for reference only.
- **[SFF-nnn]**: a requirement of the format spec `../skellyspecs/recording-files/SPEC.md`, draft v2, read
  at commit cf6dcc2 (`cf6dcc23b87952e7bdb1ed3be785b93f7b8dd8bd`) of that repository. This spec cites
  it. It does not repeat it. Before 2026-12-02, this spec read commit 24949df of the same repository
  under its old name `skellyfileformat`
  ([ADR-CY2V](../decisions/entries/CY2V-decisions-of-the-user-on-the-format-sync-to-skellyspecs.md)).
  Before 2026-11-21, it read commit d67679a, and then commit
  c1028ef ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
- **[F-list]**: the list F-1 to F-10 of format changes, section 13 of `specs/recorder.md`. The format
  holds these changes since commit c1028ef (skellyspecs ADR-6AT7). The user accepted the details
  of skellyspecs ADR-5B03 and ADR-76NN.
- **[M file]**: measured; the file holds the result. Each research file is on branch `dom/research`
  at commit fc95be447 of this repository. It is not on this branch. Short names:
  - `RT` = `research/skellycam_recording/recording_upgrade/results/range_transport/FINDINGS.md`;
  - `IP` = `research/skellycam_recording/recording_upgrade/results/intra_playback/FINDINGS.md`;
  - `CC` = `research/skellycam_recording/recording_upgrade/results/chromium_codecs/FINDINGS.md`;
  - `GF08` = `research/skellycam_recording/recording_upgrade/results/chromium_sync_scrub/gapfill/GF08_ts_sync.md`;
  - `PLAN` = `research/NATIVE_JPEG_CAPTURE_PLAN.md`.

  The evidence index `research/skellycam_recording/recording_upgrade/results/EVIDENCE_INDEX.md`
  (sections 2.8 and 2.9) points to these files.
- **[M review]**: an experiment of the independent review of 2026-11-19, in Electron 45.3.4
  (Chrome 156) and Node 24.15. The review holds the result. No file of this repository holds it.
- **[C file]**: a code fact of this branch, read on 2026-11-19.
- **[NV]**: not verified. No evidence proves it.
- **[agent n]**: an agent filled a gap that the decisions, the format spec and the evidence do not
  fix. Section 16, item n, lists each one.
- **[Fn]**: feature n of the player of today (section 3).

This spec uses British spelling. It cites files, not line numbers, except where the evidence cites a
line.

## 1. Purpose, scope, non-goals, terms

### 1.1 Purpose

Step 6a gives skellycam-ui a canvas player for takes in the new format: camera JPEGs in MKV, with CSV
timing sidecars [E1]. One master clock drives all cameras. Each tile gets its JPEG by a byte range at
the CSV offset and decodes it with `ImageDecoder` [E1, Y3]. Step 6a closes the playback gap that
recorder step 5a opens, so the two can land together [Y1].

### 1.2 Scope of 6a

6a delivers [Y1]:

- the take reader: the manifest, the video sidecars, the camera files (section 6), with only the
  reader parts that the player needs [L2];
- the master clock and the frame choice (section 7);
- the shared tile, for the player and the live preview (section 8) [Y3, L6];
- play, pause, step, seek, scrub and speed, with each feature of the player of today (section 3);
- the file access through the Electron main process (section 5) [Y2, L7, L8];
- the self-contained module (section 4) [Y6];
- the route: a take folder in the new format opens in the new player, each other folder in the player
  of today (section 10) [L1];
- the tests, with fixtures that the tests build (section 12) [Y7].

### 1.3 What waits for later steps

| Step | Delivers | This spec |
|---|---|---|
| 6b | Audio in the player. It needs recorder step 5b [Y1]. | 6a reads no audio file [agent 14]. |
| 6c | The rest of the switch, old takes, the full reader result and the conformance run [Y1, L1, L2, E2]. | 6a does not read an old take. [`player-legacy.md`](player-legacy.md) (accepted, [ADR-2Z2D](../decisions/entries/2Z2D-answers-of-the-owner-q800-to-q803-and-acceptance-of-the-v1-playback-spec.md)) is the part for FreeMoCap v1 recordings. |
| 6d | The "upgrade recording" converter [Y1]. Cancelled on 2026-11-24 ([ADR-0C4Y](../decisions/entries/0C4Y-answers-of-the-owner-q701-to-q706.md), Q705). | None. |
| recorder 5c | The repair step. It can also fill the file of a killed camera process later [M5]. | 6a opens an unfinished take read only and offers no repair [Y5]. |
| phase 4 | The live preview. | Section 8 gives the tile interface that the preview uses [L6]. |
| step 4b | The measurement of the tile with 8 cameras at 60 fps. A worker only if it misses its target [L6]. | Section 8.1. |
| open work | Option B: the Python server serves the take files [Y2]. | Section 5.9 states the place in the module. Section 14.4 gives the item. |

### 1.4 Non-goals

- A change in skellyspecs. The merged list of the recorder spec holds the proposals (section 13).
- Any feature beyond the features of today (section 3), unless a decision names it. Examples: zoom,
  pan, full screen, frame export, an A-B loop, a camera offset, a seek to a time.
- A change of the player of today [L5], except the one optional prop of `PlaybackControls` [U3]
  (section 10).
- A reload of a take that is still being written. The reader reads a snapshot at open [agent 12].
- The processing info JSON, the calibration TOML, the Parquet and the journal. The player needs none of
  them in 6a [agent 14]. It reads the capture info JSON only for the camera label (8.4).
- The full reader result of SFF-885 and the JavaScript test adapter [L2].

### 1.5 Decided elsewhere

| Subject | Where | This spec |
|---|---|---|
| The take folder, the files, the reader rules | `../skellyspecs/recording-files/SPEC.md` draft v2 | Section 6 applies the reader rules for the scope `player` [SFF-892]. |
| Missing frames: placeholders, the flag `missing`, `camera_dead`, the short file of a killed process | M1 to M10; the recorder spec and its F-list | Sections 6.7, 7.3, 8.3. |
| The camera states | [`windows-capture.md`](windows-capture.md) section 8.1 | The tile shows each of the nine states (8.3) [L6] ([ADR-48PY](../decisions/entries/48PY-choices-of-the-server-contract-lane.md)). |
| What phase 4 needs from the tile | `specs/preview.md` on branch `dom/preview`, section 11 | Section 8 agrees with it (8.6). |
| The rotation value of a ring frame | [`frame-ring.md`](frame-ring.md) section 3 (`rotation_cw_deg`) | The same meaning as `display_rotation` [SFF-751]. |
| Error flags of a ring frame | [`frame-ring.md`](frame-ring.md) section 4 | A flagged ring frame reaches the tile only as a draw with no new image (8.3). |
| The transport and the header rules | `RT` sections 6 to 8 | Section 5. |
| Frame choice by time, not by index | `GF08`, `IP` P2, [SFF-783], [E4] | Section 7. |

### 1.6 Terms

| Term | Meaning |
|---|---|
| take, take folder, camera file, timing sidecar, device pair, position, multi-camera frame, player time | As in section 1 of the format spec. |
| row | A data row of a video timing sidecar. Row k has position k. Row k is group frame k. |
| usable row | A row that the reader uses [SFF-746, SFF-740]. |
| `missing` row | A row with the flag `missing` [M3]. Its byte fields point at a black placeholder block [M1, M2], except in the short file of a killed camera process, where they are empty and the row has no block [M5]. |
| placeholder | The black JPEG block of a `missing` row, with the size and chroma layout of the camera [M2]. The player never shows it [M9]. |
| real row | A usable row that is not `missing`. Its block holds a camera image. |
| dead camera | A camera with a manifest warning `camera_dead` [M8], or, with no manifest that the reader uses, a camera whose rows are `missing` from one row to the end of the file (7.3). |
| K | The number of multi-camera frames that the player shows: the smallest number of usable frames of the camera files that the reader reads [SFF-754]. |
| take time t | An integer number of nanoseconds, relative to the take start [SFF-705]. The master clock holds it. |
| p_c(k) | The player time of row k of camera c [SFF-781]. A `missing` row with no time has none [M3]. |
| T_k | The time of multi-camera frame k (section 7.2). |
| k* | The frame number that the controls show (section 7.2). |
| the module | The player module of section 4 [Y6]. |
| the host | The program that mounts the module: skellycam-ui now, the freemocap UI later. |
| tile | `Tile`, the canvas that shows one camera (section 8) [Y3, L6]. |
| `TakeFiles` | The page-side interface for the bytes of the opened take (section 5.1) [Y2, L8]. |
| handler | The Electron main-process code behind `TakeFiles` (section 5.2) [Y2]. |

## 2. Steps of phase 6 and the done list of 6a

Phase 6 has four steps: 6a, 6b, 6c and 6d. The tests of a step come first [Y1].

Step 6a is done when:

1. All unit, component and electron tests of section 12 pass on Windows, Linux and macOS, on the
   development machine and in the CI workflow of section 12.6 [Y7].
2. The benchmarks of section 12 run on the Windows test machine, and the results go to an evidence
   entry. A benchmark that misses its target goes to the user. It does not stop 6a by itself
   [agent 36].
3. A take that recorder step 5a writes opens and plays in the app [L1].
4. No code outside `skellycam-ui/packages/player/` imports a file of the module, except through the exports of its
   package file. The boundary tests pass (T-PKG-1 and T-PKG-4 of [`shared-packages.md`](shared-packages.md)
   section 6, in place of T-PLAY-35).

## 3. The player of today

### 3.1 Features of today

The player of today is `SyncedVideoPlayer.tsx` with `PlaybackControls.tsx`, in
`skellycam-ui/src/components/playback/` [C]. It plays one `<video>` element for each camera. The
first video is the leader. The others follow when they drift by more than 2 frames. It derives the
frame as `currentTime × fps` [C, `IP` F6]. Its features:

| # | Feature of today | Where |
|---|---|---|
| F1 | A tile grid with one tile for each camera. Auto tiling chooses the column count that gives the largest tile area, with a smallest tile of 80 × 60 pixels. The host can set a manual column count (`manualColumns`) and reset the layout (`resetKey`). | `SyncedVideoPlayer` |
| F2 | Drag a tile onto another tile to swap the two; drag a tile to move it; resize a tile (`react-grid-layout` 2.3.0, no compaction). | `SyncedVideoPlayer` |
| F3 | The image fits the tile ("contain"), on black, with a thin border. | `SyncedVideoPlayer` |
| F4 | Tile overlay, top right: the frame number as `F` and the number with leading zeros, padded to the digits of the total frame count. | `SyncedVideoPlayer` |
| F5 | Tile overlay, bottom left: the camera ID (the video file name). | `SyncedVideoPlayer` |
| F6 | Tile overlay, bottom right: the time. It is the CSV time of the first camera for every tile, or an estimate from frame / fps with a `~` in front. A tooltip tells which ("timestamp from recording" or "estimated from frame number"). | `SyncedVideoPlayer` |
| F7 | Setting: show or hide the overlays (default: show). | `PlaybackControls` settings popup |
| F8 | Setting: time format, seconds (`1.234s`) or timecode (`HH:MM:SS:FF`). The default of the player state is timecode. | `PlaybackControls` settings popup |
| F9 | Play and pause: a button and the Space key. Play at the last frame starts again from frame 0. Pause moves to a whole frame. | both |
| F10 | Previous frame and next frame: buttons, the arrow keys (1 frame) and Shift with an arrow key (10 frames). A step stops play. | both |
| F11 | Jump to the start (button, Home): play continues if it was on. Jump to the end (button, End): play stops. | both |
| F12 | Loop on or off (button, L key): at the end, play starts again from frame 0. | both |
| F13 | Speed menu: 0.1, 0.25, 0.5, 1, 1.5, 2, 4 and 8 times. | `PlaybackControls` |
| F14 | Seek bar: a range input in frames, from 0 to the last frame, in steps of 1. A drag stops play and shows each frame during the drag. The release starts play again if play was on before the drag. | both |
| F15 | Text: "Frame k / N"; "Rec: fps" (the recording rate from the backend); the current time (frame / fps); the duration (the longest `<video>` duration). | `PlaybackControls` |
| F16 | A sync information button with a warning tooltip ("Multi-camera sync may not be frame-perfect"). The dismissal is kept in local storage. | `PlaybackControls` |
| F17 | A settings popup that holds F7 and F8. | `PlaybackControls` |
| F18 | A loading message ("loading videos, ready / total") and an empty state ("no videos loaded"). | `SyncedVideoPlayer` |
| F19 | `initialFrame`: one seek when all videos are ready. `onFrameChange`: a callback at about 5 Hz, so the host keeps the frame across page changes. | `SyncedVideoPlayer`, `PlaybackContext` |
| F20 | The keys do nothing while the focus is in any `<input>` (also the seek bar) or a `<textarea>`. | `SyncedVideoPlayer` |
| F21 | The total frame count is the smallest frame count of the videos (duration × fps). | `SyncedVideoPlayer` |

The page `PlaybackPage.tsx` adds host features around the player: a back button, the recording name,
"open folder", a camera count, the total size, a fps chip, and the column and layout settings of
`CamerasViewSettingsOverlay` [C]. They stay host features.

The player of today has no zoom, no pan, no full screen, no audio, no frame export and no camera
offset [C].

### 3.2 What 6a does with each feature

All features stay, on the new engine, except F16 [L4]. These change, because the new engine reads the
time of each frame from its file [SFF-783, E4]:

- F4: the frame number is k* for every tile (section 8.4).
- F6: each tile shows the player time of its own image [L4]. The `~` estimate goes away. The canvas
  gets the tooltip "timestamp from recording" as its `title` [agent 24].
- F9: pause moves to a whole frame, as today: t becomes T_k* [L4].
- F15: "Frame k* / K"; "Rec: fps" from `nominal_rate` [agent 30]; the current time is t; the duration
  is T_(K-1). Both are take times.
- F16: hidden in the new player [L4].
- F21: the total frame count is K [SFF-754].

## 4. The module [Y6]

### 4.1 Folder and layout [agent 1]

The module is the package `@skellycam/player` in the folder `skellycam-ui/packages/player/`
([`shared-packages.md`](shared-packages.md) 2 and 5.2):

| Path | Content |
|---|---|
| `package.json` | The package file: the name, the version and the exports of [`shared-packages.md`](shared-packages.md) 3 and 5.2. |
| `index.ts` | The public page entry: `openTake`, `electronTakeFiles`, `isTakeFolder`, `Tile` and the types of 4.4 and 8.3. |
| `files/` | `take-files.ts` (the `TakeFiles` interface), `electron-take-files.ts` (the page client of the handler). |
| `reader/` | The take reader: `take.ts`, `manifest.ts`, `sidecar.ts`, `fit.ts`, `matroska.ts`. |
| `clock/` | `clock.ts` (the master clock), `choose.ts` (the frame choice). |
| `tile/` | `tile.ts` (decode and draw), `format.ts` (the overlay text). |
| `main/` | `take-scheme.ts` (the handler, main process), `bridge.ts` (the preload bridge), `recent-folders.ts` (the rules of the recently opened list of 5.10, Node only). |
| `tests/` | `unit/`, `browser/`, `bench/`, `fixtures/`, `harness/` (section 12). |

Planned parts. They are decided, not built (4.5,
[ADR-KMJ3](../decisions/entries/KMJ3-player-module-for-freemocap-q1443-to-q1450.md)) [U Q1448]:

| Path | Content |
|---|---|
| `cameras/` | The pure camera helpers `camera-labels.ts`, `camera-state.ts` and `camera-updates.ts`. They import nothing. Today they are in `skellycam-ui/src/store/slices/cameras/`. Code step 1 moves them unchanged. |
| `preview/` | The preview cell of 4.5: `PreviewCell` and `preview.css`. It is React code. It imports only `react`. |

The entry files ([ADR-TTE0](../decisions/entries/TTE0-entry-files-of-the-player-module.md)) [U Q1455] are the
exports of the package file ([`shared-packages.md`](shared-packages.md) 5.2). A host imports the module only by the package
name and an export, never a deeper file. The resolver refuses a path that `exports` does not list. The build of
FreeMoCap checks this.

| Export | Entry file | For |
|---|---|---|
| `@skellycam/player` | `index.ts` | The page (renderer). When `cameras/` and `preview/` exist, it also exports their names. |
| `@skellycam/player/main` | `main/take-scheme.ts` | The Electron main process. It imports `electron` and `node:` modules, so it cannot go through `index.ts`. |
| `@skellycam/player/bridge` | `main/bridge.ts` | The preload script. |
| `@skellycam/player/tests/*` | `tests/*` | Test code only: the harness and the fixtures. |
| - | `preview/preview.css` | The one stylesheet of the module. Planned, not built. |

A name leaves an entry file only after a notice to the host. The code of skellycam-ui outside the package imports
it only by its name and an export, and T-PKG-4 checks this ([`shared-packages.md`](shared-packages.md) 6).

The root `.gitignore` of the repository ignores each file with the name `index.ts` or `tsconfig.json`.
An exception for `skellycam-ui/packages/` in the `.gitignore`, after those lines, keeps the `package.json`,
`index.ts` and `tsconfig.json` of each package tracked, with no `git add -f` (1ACK 6 as changed by [ADR-4D94](../decisions/entries/4D94-step-6a-choices-of-the-canvas-player.md)).

### 4.2 The boundary rule [Y6] [agent 2]

The boundary rule of [`shared-packages.md`](shared-packages.md) section 6 replaces the rule of this section. T-PKG-1
checks it for the player, in place of T-PLAY-35. In short, a file of the module imports only another file of the module, the web
platform (WebCodecs `ImageDecoder`, canvas, `fetch`, `BigInt`), `electron` and `node:` modules from `main/` and
`tests/`, and `@playwright/test` (1.65.1) from `tests/`. The package file has no dependency and no peer dependency.

Not built: the planned parts of 4.1 (`cameras/` and `preview/`) import React. Thus they go to the package
`@skellycam/cameras` ([`shared-packages.md`](shared-packages.md) 5.3), not to this module.

The module uses only TypeScript syntax that a type stripper can remove (no `enum`, no `namespace`, no
parameter properties). Each import names the `.ts` file. Each import of a type only uses
`import type`: under Node type stripping, an import of an interface without `import type` crashes at
load [M review]. The module has its own `packages/player/tsconfig.json` with `allowImportingTsExtensions` and
`verbatimModuleSyntax`, so that `tsc -p packages/player` reports a missing `import type`. The
root `tsconfig.json` gets only `allowImportingTsExtensions`: `verbatimModuleSyntax` in the root file gives
73 errors in the code of today [C, 2026-11-20]. Then Node runs the unit tests with no build step.

### 4.3 How a host mounts the module [agent 3]

The module is the engine and the tile. The controls bar, the tile grid and the keys stay in the host.

A host does these steps:

1. In the main process, before `app` is ready: call `registerTakeScheme()` of `@skellycam/player/main`.
   After `app` is ready: call `installTakeHandler({ recordingsFolder })` (5.3) [agent 40].
2. In the preload script: call `exposeTakeBridge(contextBridge, ipcRenderer)` of `@skellycam/player/bridge`.
3. In the page: `const files = await electronTakeFiles(folderPath)`. When `isTakeFolder(files)` is
   false, the host closes `files` and uses its other player (section 10). Else
   `const player = await openTake(files)`.
4. Make one `Tile` on a canvas for each camera of `player.state.cameras`, and give it to the player
   with `player.attachTile(cameraIndex, tile)`. This is the one way to bind a tile.
5. Drive the commands of 4.4 from the host controls. Read the state and the events.
6. Call `player.close()` when the host leaves the take.

The FreeMoCap UI does the six steps above, with its own grid and controls. The decided way to take the module
[U Q1444], with the package of [`shared-packages.md`](shared-packages.md) 4: FreeMoCap links the package folder of its
sibling checkout `../skellycam` with a `file:` entry, and imports the TypeScript source by the package name. This is the checkout
that its Python uses. There is no published npm package, no build step and no submodule. FreeMoCap pins one
recorded skellycam commit. Not built: until FreeMoCap switches, the FreeMoCap UI keeps its copy of the old folder
`skellycam-ui/src/player/`.

### 4.4 The public interface [agent 4]

The names below are the names that the tests use. The types are TypeScript.

```ts
openTake(files: TakeFiles): Promise<TakePlayer>
isTakeFolder(files: TakeFiles): Promise<boolean>     // a device pair of SFF-864 exists
electronTakeFiles(folderPath: string): Promise<TakeFiles>

interface TakePlayer {
  readonly state: PlayerState;            // a new object after each change
  play(): void;
  pause(): void;                          // t becomes T_k* [L4]
  step(frames: number): void;             // +1, -1, +10, -10; stops play
  seekFrame(k: number): void;             // the seek bar and the jumps; newest wins
  setSpeed(rate: number): void;           // a rate of F13
  setLoop(on: boolean): void;
  setTileOptions(o: { showLabel: boolean; timeFormat: 'seconds' | 'timecode' }): void;
  attachTile(cameraIndex: number, tile: Tile): () => void;   // returns detach
  on(event: 'state' | 'frame' | 'error', listener: (e: PlayerEvent) => void): () => void;
  close(): Promise<void>;
}

interface PlayerState {
  playing: boolean; speed: number; loop: boolean;
  frame: number;                          // k*
  frameCount: number;                     // K
  time: number;                           // t
  firstTime: number; lastTime: number;    // T_0 and T_(K-1)
  nominalFps: number;                     // section 8.4
  take: { state: 'complete' | 'incomplete'; manifest: 'present' | 'missing' | 'invalid';
          unfinished: boolean; warnings: string[] };
  cameras: CameraState[];                 // in order of group_position, then file name [SFF-890]
}

interface CameraState {
  label: string;                          // the camera label of 8.4
  name: string;                           // the path of the camera file
  state: 'finished' | 'repaired' | 'unfinished' | 'damaged' | 'invalid' | 'unsupported_version';
  reason: string | null;                  // a reason code of SFF-887
  rows: number | null;                    // usable rows [SFF-885]
  tornBytes: number | null;               // [SFF-791]
  fit: boolean | null;                    // [SFF-885]
  warnings: string[];                     // file warnings [SFF-887]
  rotation: 0 | 90 | 180 | 270;           // display_rotation
  missingRows: number;                    // usable rows with the flag missing
  deadFrom: number | null;                // N of "camera lost at frame N" (7.3)
  damagedAt: number | null;               // the position of the bad row (6.6)
}
```

Events [agent 29]:

- `state`: after each command, and at most 5 times per second during play.
- `frame`: when k* changes, at most 5 times per second during play, and at once after a step, a seek or
  a pause. The host uses it for F19.
- `error`: a read error, or a file that becomes `invalid` during play (sections 5.7 and 6.10).

### 4.5 The parts of each app and the preview cell: decided, not built [U Q1443 to Q1450]

The user decided these rules on 2026-12-09
([ADR-KMJ3](../decisions/entries/KMJ3-player-module-for-freemocap-q1443-to-q1450.md)). No code step of this
section is built.

**What the module holds** [U Q1445]: the player engine, the tile, the Electron take part (`main/`, as today), the
camera helpers (`cameras/`) and the preview cell (`preview/`).

**What stays in each app** [U Q1445]: the grid, the playback controls, the camera settings pop-out, the camera
list, the websocket transport, the store, the i18n and the overlay drawing.

**The preview cell** [U Q1445]: the cell of one camera of the live preview. It holds the canvas, the close X, the
failure box with Retry and Close, the search box and the paused icon. It has two host slots: one at the top right
and one at the bottom left. Today these parts are in `CameraGridCell.tsx` and `CameraView.tsx` of
`skellycam-ui/src/components/camera-views/`.

**The X and the requests** [U Q1447]: the module gives a host the X. The pure request builder `selectionRequest`
(`cameras/camera-updates.ts`) is optional for a host. A host keeps its ticks and sends the apply request itself.

**The draft host interface.** This is a draft from the study. The spec step of code step 2 fixes the names and the
types:

```text
PreviewHost      { attachCanvas(cameraId, canvas): () => void; t(key, vars?): string; IconButton; isRecording;
                   isPaused; closeCamera(cameraId); retryCamera?(cameraId) }
PreviewCamera    { id, index, name, selected, connectionStatus, state?, failure?, deviceInfo? }
PreviewCellProps { host, camera, cameras, topRight?, bottomLeft? }
```

**The order of the work** [U Q1449]. Only ADR-KMJ3 and this spec text merge before the end-to-end test of the user.
The code steps merge after that test, in this order:

1. Move `camera-labels.ts`, `camera-state.ts` and `camera-updates.ts` unchanged into `player/cameras/`.
2. Take `PreviewCell` and `preview.css` out of `CameraGridCell.tsx` and `CameraView.tsx`. The behaviour of
   skellycam does not change.
3. FreeMoCap mounts the cell from its copy of the module.
4. FreeMoCap replaces its copy by the package import of 4.3.

Steps 3 and 4 are work in FreeMoCap. Each code step brings its spec change and its test list.

**Annotated videos and the allowed folders** [U Q1443] [U Q1450]. This work comes after the push, with the spec
and the tests first:

- The take reader gets the media folder as a parameter. Thus it can open `annotated_videos/` and
  `annotated_videos/run-<N>/`. For such a folder, the reader does not use `cameras[].timing` of the manifest to find
  the pairs. Today `reader/take.ts` reads only `synchronized_videos/` and keeps only the pairs that
  `cameras[].timing` names.
- The take handler serves those folders. Today `main/take-scheme.ts` serves the take root and
  `synchronized_videos/` only.
- The format source is skellyspecs main at `8f2288781844370a11ab88dea46237acb4ad30b5` (skellyspecs
  [ADR-4WBW](https://github.com/domisjustanumber/skellyspecs/blob/8f2288781844370a11ab88dea46237acb4ad30b5/recording-files/decisions/entries/4WBW-annotated-videos-in-mjpeg-mkv.md),
  SFF-897, SFF-853). Each annotated MKV has its own video timing CSV beside it. A reader does not use `cameras` of
  the manifest to find the annotated videos of a run (SFF-897). An annotated sidecar is not a timing sidecar of the
  take (SFF-853).
- The host gives the take handler its list of allowed recording folders. The host can change the list while the
  app runs. The player does not start to trust remembered folders by itself [U Q1450]. Today `installTakeHandler`
  takes one `recordingsFolder` (5.3).

## 5. File access [Y2] [L7] [L8]

### 5.1 The page-side interface

```ts
interface TakeFiles {
  readonly folderName: string;                          // for display only
  readonly entries: { path: string; size: number }[];   // the snapshot of 5.4
  readRange(path: string, start: number, end: number, signal?: AbortSignal): Promise<Uint8Array>;
  readWhole(path: string, maxBytes: number): Promise<Uint8Array>;
  close(): Promise<void>;
}
```

- `path` is a path of `entries`, relative to the take folder, with `/` [SFF-885].
- `readRange` gives the bytes from `start` to `end - 1`. It fails when it gets fewer bytes.
- `readWhole` fails when the file has more than `maxBytes` bytes.
- Every file read of the player goes through this interface [L8]. The reader and the clock know only
  it. Thus a server path (5.9) and the Node test implementation (12.2) need no change of the player
  [Y2].
- One shared check suite runs against both implementations: the Node one (T-PLAY-39) and the
  Electron one (T-PLAY-64) [L8].

### 5.2 The handler in the Electron main process [agent 5]

- The scheme is `skellycam-take`. `registerTakeScheme()` registers it as privileged with `standard`,
  `secure`, `supportFetchAPI`, `stream` and `corsEnabled`, as the measured harness did [M `RT` §2].
  The handler uses `protocol.handle` on the default session [M `RT` §1, §4].
- A URL is `skellycam-take://<token>/<path>`. `<token>` is 32 lower-case hexadecimal characters (128
  random bits). Chromium makes the host of a standard scheme lower case [M review], so the token is
  lower case from the start. `<path>` is the relative path, percent-encoded.
- The page client `electronTakeFiles` calls `fetch` with `cache: 'no-store'`. It sends no `Range`
  header for `readWhole`, and `Range: bytes=a-b` for `readRange`. It sends no other form.
- The handler reads with positional reads (`FileHandle.read`). It does no synchronous file call while
  it serves a request.

Why this transport: `protocol.handle` with its own range handler served 16 cameras × 60 fps ×
150 kB with 0 dropped ticks (median of 5, Electron 35.7.5 and 45.2.3). The bare FastAPI route was
about 4 % short, and 25 % short behind the logging middleware of skellycam [M `RT` §5, Y2].

### 5.3 Which folders open [L7] [agent 6]

The handler opens a folder only if the folder is inside the recordings folder or inside a folder that
the user picked in the system folder dialog [L7]:

- The recordings folder is `<home>/skellycam_data/recordings`, the default of the backend
  (`get_default_skellycam_recordings_path` in `skellycam/system/default_paths.py`) [C]. The main
  process computes it from `app.getPath('home')` with the same rule and gives it to
  `installTakeHandler` as `recordingsFolder`.
- A picked folder is a folder that `dialog.showOpenDialog` returned in the main process, through the
  existing call `fileSystem.selectDirectory` [C `electron/main/api.ts`], or an entry of the recently opened
  list of 5.10 after the check of a click on it. The main process adds each such folder to a list in its
  memory, for the run of the app. This pick list is not saved: no `picked-take-folders.json` is read or
  written (the ruling of [ADR-4D94](../decisions/entries/4D94-step-6a-choices-of-the-canvas-player.md); Q851 of
  [ADR-88HQ](../decisions/entries/88HQ-decisions-of-the-user-on-q842-to-q856.md); Q919 of
  [ADR-70J6](../decisions/entries/70J6-decisions-of-the-user-on-the-remaining-items-of-4pps.md): "no saved picked-folders file").
  Only the recently opened list of 5.10 is saved, and its entries become picks only at a click (Q965 of
  [ADR-8J08](../decisions/entries/8J08-decisions-of-the-user-on-the-recently-opened-take-folders.md)). A folder that the user
  picked earlier in the same run, for example the base recording folder of the recording browser, stays allowed.
- How long a pick lasts ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md), Q945;
  ADR-8J08):
  until the main process ends. A reload, a navigation or a close of a window does not end it, and each
  window of the run can open the picked folder. A restart of the app ends every pick. After a restart, a folder
  of the recently opened list opens again only by a click on its entry (5.10). The handler writes no file of the
  pick list, and it reads no file of an earlier pick: a `picked-take-folders.json` that an earlier build left
  in the user data folder is not read and not deleted (Q968 of ADR-8J08). T-PLAY-62 and T-PLAY-85 test it.
- The main process keeps the real path of the picked folder, taken at the pick, and never resolves it
  again. A pick allows that folder and each folder below it, by the "inside" rule below. When the picked
  folder is later replaced by a link to another folder, the pick does not follow the link: the other
  folder is refused (T-PLAY-86).
- The handler takes the real path of the recordings folder at each open, so a recordings folder that the
  backend makes after the start of the app is allowed.
- Two ways add a folder to the pick list: a dialog pick in the main process, and the call `openRecent` of 5.10
  for an entry of the recently opened list that passes the check of 5.10. The main process cannot tell a click
  from a script of the page, so the folders that a page can reach are the dialog picks of this run plus the
  entries of the list (normally folders that the user picked in the dialog of the player in earlier runs; the
  file is untrusted, 5.10), each entry after its check [ADR-FHP6]. No bridge call, IPC message or request of a page can add a path to the
  recently opened list other than a pending pick of the player dialog of this run (`played`, 5.10), add any other
  folder to the pick list, or read the pick list [U1, Q965]. The page can
  read the recently opened list, ask to open one of its entries and clear it (5.10). T-PLAY-62 and T-PLAY-89
  test this.
- "Inside" compares real paths (`fs.realpath`): the folder is the allowed folder or below it. On
  Windows the comparison ignores case.
- Links: the rule uses the real path of the folder that the page asks for, never the path through a link.
  A link (a symbolic link or a junction) inside an allowed folder to a folder outside every allowed folder
  is refused (T-PLAY-62). A link outside to a folder inside an allowed folder opens, because the real path
  is inside: it gives no access to a file outside (T-PLAY-85). Inside the opened take folder, the handler
  serves no link (5.4).
- Only this handler uses these folders. The server route of the v1 player has its own allowed roots
  ([`player-legacy.md`](player-legacy.md) 4.2); a pick in the dialog adds no root to that route.
- Any other folder: the open fails with the error "folder not allowed", and no token is made.
- A relative path, a UNC path (`\\host\share`) and a device path (`\\?\`, `\\.\`) fail the same way
  before any file system call: a UNC path makes the main process open a network connection ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
  T-PLAY-62 tests it.

### 5.4 Open, tokens and close [agent 5] [agent 7] [agent 12]

1. The page calls the bridge: `open(folderPath)`. The host gives the path, for example the path of a
   recording that the recording browser lists.
2. The main process takes the real path and checks the rule of 5.3. It refuses a path that is not a
   directory.
3. It lists the root of the folder and the media folder `synchronized_videos/` only [SFF-721]. It
   keeps each regular file. It leaves out each symbolic link, each junction and each other special
   file (by `lstat`). It does not follow a media folder that is a link. It also leaves out
   each regular file with more than one hard link: a hard link can name a file outside the take ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
4. It stores, for each kept file: the relative path, the size, the device and the inode (file ID),
   from `stat(path, { bigint: true })`. File IDs can be larger than 2^53. This list is the snapshot. It
   is also the allow-list of the token.
5. It ties the token to the window that asked (`event.sender`). It closes the token when that window
   navigates, reloads, closes, or opens another take [agent 5]. When the window
   navigated or closed during the open, the open fails and no token is made ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
6. It returns `{ token, folderName, entries }`. `entries` holds the relative paths and the sizes only.
   No absolute path goes to the page.
7. `close(token)` closes each cached handle and deletes the token. A request with a deleted token gets
   404.

A request to the scheme does not say which window sent it. The token is the only key: the main
process gives it only to the window that asked, and it ends with that window [NV: that no other page
can learn a token].

### 5.5 The limit to the opened take folder and the reads [Y2] [agent 7] [agent 8]

- The handler decodes `<path>` and compares it, as a string, with the relative paths of the allow-list
  of the token. It serves only an exact match. It never joins a path from the URL onto the folder path.
  Chromium resolves `..`, `%2e%2e` and `\` in the URL before the handler sees it [M review]. Thus the
  rule that matters, and the rule that T-PLAY-57 tests, is: no request can read a byte of a file that
  is not in the allow-list.
- Camera files (`.mkv`): the handler opens each one at its first read and keeps the handle until
  `close(token)`. At the open it compares `stat` (bigint) with the device and inode of the snapshot, and it
  refuses a file with more than one hard link ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
  When they differ, it refuses the file with 404 and keeps no handle.
- Each other file (the manifest, the sidecars): each read opens the file, checks its identity as
  above, reads, and closes it. The handler keeps no handle on such a file. On Windows, a rename over a
  file that a process holds open fails with `EPERM` [M review]; the recorder replaces the manifest with
  a rename (`os.replace`). Thus a take that the player has open does not stop the recorder from
  writing its manifest.

### 5.6 Responses [M `RT` §6] [agent 9]

The handler serves only bytes below the snapshot size of the file, also when the file is now longer.
It reads the body from the file in pieces of at most 1 MiB, so one response does not hold a large
file in the memory of the main process ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).

| Request | Response |
|---|---|
| GET with no `Range` | 200, `Content-Length: <snapshot size>`, `Accept-Ranges: bytes`, the bytes from 0 to the snapshot size |
| GET `bytes=a-b` | 206, `Content-Range: bytes a-e/<snapshot size>`, `Content-Length: e-a+1`, `Accept-Ranges: bytes`; e is b clamped to the snapshot size − 1 |
| `a` at or above the snapshot size; `a > b`; any other `Range` form (suffix, open end, more than one range, malformed) | 416, `Content-Range: bytes */<snapshot size>` |
| A path that is not in the allow-list; a deleted token; a file whose identity changed | 404 |
| Any method other than GET | 405 |

Each response has `Content-Type: application/octet-stream`, `Cache-Control: no-store`,
`Access-Control-Allow-Origin: *` and
`Access-Control-Expose-Headers: Content-Range, Content-Length, Accept-Ranges`.

Reasons from the evidence:

- Without `Cache-Control: no-store`, Chromium failed 1 to 2 % of concurrent range reads of one URL
  with `net::ERR_CACHE_OPERATION_NOT_SUPPORTED`, in Electron 35 and 45. `no-store` removed every
  failure (0 of 2,880 per configuration) [M `RT` §3].
- A page from `http://` (the Vite dev server) needs the expose header to read `Content-Range` [M `RT`
  §3]. Whether a `file://` page needs `Access-Control-Allow-Origin` and `corsEnabled` for a custom
  scheme is [NV] [M `RT` §4].
- A `net.fetch('file://')` passthrough gives 200 with no `Content-Range`, and it breaks a seek past
  the end of the file [M `RT` §4, `CC` C31, C31a]. The handler does not use it.

The page client accepts a 206 only when the start of `Content-Range` is the start that it asked for.
It accepts a 200 only when the body has exactly the length that it asked for. It treats each other
answer as a read error [M `RT` §7] [agent 10]. Thus a later transport that answers like `file://`
(200, no `Content-Range`) also works [M `CC` C31a].

### 5.7 When the take folder changes while it is open [agent 12] [agent 8] [agent 37]

- The reader uses the snapshot sizes. It does not use bytes that a writer appends after the open. A
  take that is still being written thus plays as it was at the open [Y5].
- A camera file that is deleted or renamed after its first read stays readable through its open
  handle [M review for Windows; NV for Linux and macOS, which keep an unlinked file readable by
  design]. A camera file that is deleted, renamed or replaced before its first read, and a sidecar or
  manifest that is replaced, get 404 at the next open.
- A file that a program shortens gives a short read. The page client treats it as a read error.
- A read error gives the mark "read error" on the tile of that camera [L3], and an `error` event. The
  other tiles keep playing [L3].
- The JPEG payload has no checksum in the format. A changed or corrupted payload decodes with no error,
  with grey pixels [M review]. The player cannot find it. Damage is found only from the timing file
  [L3] (6.6).

### 5.8 What the reader reads

- the manifest: `readWhole('recording_manifest.json', 16 MiB)` [agent 11];
- the capture info JSON, for the camera label of 8.4: `readWhole('<recording_name>_info.json', 16 MiB)`,
  only when 8.4 says so; a failed read gives no error, only the label `camera_label` [agent 40];
- each video sidecar: `readWhole(<csv>, no limit)`;
- each camera file: its head (6.9), the range of each frame that it shows (6.10) and its tail (6.9).

The reader never writes, moves, renames or creates a file [SFF-799]. `TakeFiles` has no write call.

### 5.9 The place for a server path later [Y2]

A server path is a second implementation of `TakeFiles`, for example `files/http-take-files.ts`. It
uses the acceptance rule of 5.6 and passes the shared check suite [L8]. The changes that the Python
route needs are in `RT` §6: serve the original file, send `Cache-Control: no-store` and the expose
header, do not list the folder on each request, and leave the route out of the request log. The review
of option B with threads and process splits is open work, not 6a (14.4) [Y2].

### 5.10 Recently opened folders [agent 41]

The decisions of the user are Q946, Q957, Q959 and Q965 to Q968 of
[ADR-8J08](../decisions/entries/8J08-decisions-of-the-user-on-the-recently-opened-take-folders.md), and Q983 to Q988 of
[ADR-MA1J](../decisions/entries/MA1J-decisions-of-the-user-on-q983-to-q988.md), and Q1000, Q1001 and Q1003 of
[ADR-Y6HZ](../decisions/entries/Y6HZ-decisions-of-the-user-on-q1000-q1001-q1003.md), and Q1004 of
[ADR-G16H](../decisions/entries/G16H-decision-of-the-user-on-q1004.md), and Q1007 of
[ADR-Z9JN](../decisions/entries/Z9JN-decision-of-the-user-on-q1007.md). The details that the user did not decide are in
[ADR-FHP6](../decisions/entries/FHP6-choices-of-the-recently-opened-take-folders-lane.md), marked [agent 41], and in
[ADR-4DP0](../decisions/entries/4DP0-choices-of-the-recently-opened-errors-lane.md), marked [agent 42]. The user accepted both entries as a group
on 2026-12-08 (Q1320).

**The list.**

- The player remembers, across restarts, the folders that the user opened in it. The list holds at most 5
  folders, most recent first (Q946, Q957, Q966).
- An entry is the folder that the user picked in the folder dialog of the player (Q966): the buttons "Select
  recording folder" and "Open the folder dialog" of the recording browser (10). The main process stores the real
  path of the pick (`fs.promises.realpath`, the native call), as the pick of 5.3 (Q965). On Windows it expands an 8.3
  short name and gives the case on disk, so the entry is the same whatever the spelling of the dialog result. An 8.3
  short form in the file is not a real path and fails the check at the click [agent 41]. The other folder dialogs
  of the app (the base recording folder, the video folder of the menu) add no entry and stay as they are (Q983).
- A pick goes into the list only when a take opens from it (Q988). Until then it is a pending pick of the run:
  it is readable for the run (5.3), and it is not saved. A pick that does not play is never saved. "A take opens"
  is the success point of the open of the recording browser (10) [agent 41]: on the canvas route the handler gave
  a token and `isTakeFolder` is true; on the video route the backend answered with the list of videos. Then the
  page calls `played(folder)` with the path of the pick. The page calls `played` only for an open that came from a
  pick of the player dialog, and it calls `played(folder, false)` when that open fails: the pending pick then ends.
  "Clear list" also ends each pending pick. So a pick whose open failed is not saved by a later open of the same
  folder from another route, such as the list of recordings of the backend [agent 41]. After a pick that does not
  play, the dialog start folder does not change: it stays the top entry [agent 41]. Two rare cases stay as built
  (Q1003): a "Clear list" while a picked take loads ends its pending pick, so that folder is not added; and when the
  same folder is picked twice while its first open runs and the first open fails, the pending pick ends, so the
  second open does not add it.
- A take that opens from a pick of a folder that is in the list (the same path: case ignored on Windows, as in 5.3)
  moves that entry to the top. A sixth folder drops the last entry (Q966).
- A click on an entry that passes the check below moves the entry to the top, so the dialog next opens at the
  folder last opened by either route (Q984).
- A pick whose real path fails the item rules of the file below (for example a UNC path) is a pick for the run
  (5.3), and it adds no entry [agent 41].

**The file** (Q968) [agent 41].

- One file, `recent-take-folders.json`, in the user data folder of the app (`app.getPath('userData')`). Only the
  main process reads or writes it (Q965).
- The form: `{"version": 1, "folders": ["<real path>", ...]}`, JSON with a 2-space indent and a final LF.
  `folders` holds 0 to 5 strings, most recent first.
- The main process reads the file once, in `installTakeHandler`. After each change of the list it writes the
  whole file: first `recent-take-folders.json.tmp` in the same folder, then a rename over the file. The writes
  run one after the other. A failed write keeps the list in memory and logs one line with no path. The user
  gets no message.
- The file is untrusted input: a person or another program can change it. At the read:
  - a missing file, a file that is not a regular file (a FIFO would block the read), a file larger than 1 MiB, a
    file that does not read, text that is not JSON, a value that is not an object, a `version` other than the
    number 1, or no `folders` array gives an empty list;
  - an item of `folders` that is not a string, is empty, is longer than 32,767 UTF-16 code units, holds a NUL
    character, is not absolute (`path.isAbsolute`) or starts with two slashes or backslashes is left out. The
    two-slash rule is the only device rule: it covers UNC paths and the forms `\\?\` and `\\.\` (as in 5.3).
    Each other wrong path that the read lets through fails the check at the click;
  - an item with the same path as an earlier item is left out;
  - then only the first 5 items stay.
- The read resolves no path and writes nothing. The list that it gives goes to the file at the next change. A
  file of another `version` (for example from a later build) thus gives an empty list, and the next change
  replaces it.
- An item of the file is not a pick. Its folder opens only by a click, after the check below. An item that is not
  a real path (a path through a link, a path with `..`, or another case on Linux and macOS) fails that check.
- An old `picked-take-folders.json` is not read and not deleted (Q968).

**The calls.** The bridge of 4.3 step 2 gets four calls, on four new channels of `TAKE_CHANNELS`:

- `recent(): Promise<string[]>` (`skellycam-take:recent`) gives the list, most recent first.
- `played(folder: string, opened = true): Promise<boolean>` (`skellycam-take:played`): a take opened from the
  dialog pick `folder` (Q988). The main process finds the pending pick whose path, as the dialog gave it or as its
  real path, is the same as `folder`. With `opened` true it saves that pick and the call returns true; with `opened`
  false it ends that pick and returns false. For any other `folder` it returns false and nothing changes. Thus a page
  can save only a folder that the user picked in the dialog of the player in this run [agent 41].
- `openRecent(folder: string): Promise<string>` (`skellycam-take:open-recent`). The main process takes the entry
  whose path is the same as `folder`. A `folder` that is no entry fails with the error "folder not allowed", and
  nothing changes. Then the main process checks the entry again (Q965): `fs.realpath` of the stored path succeeds,
  its result is the same path as the stored path, and it is a directory. When the check passes and the entry is still in the list
  (a "Clear list" during the check removes it: then the call fails with "folder not allowed" and opens nothing),
  the stored path becomes a pick of the run (5.3), the entry moves to the top, and the call returns the stored
  path. The page then opens the folder as after a dialog pick. A failed check has one of three outcomes (Q1001):
  - **The folder is missing**: `fs.realpath` fails with `ENOENT` or `ENOTDIR`, or its result is not the same path
    as the stored path (a folder replaced by a link, Q985), or its result is not a directory. When the drive of the
    entry is not connected (below), the entry stays in the list, nothing is written, and the call fails with the
    error "drive not connected" (Q987). Else the entry leaves the list, the file is written, and the call fails
    with the error "folder gone" (Q967).
  - **The folder cannot be opened**: any other error of `fs.realpath` or `stat`, for example `EACCES`, `EPERM`
    (no access) or `EBUSY` (in use). The entry stays in the list, nothing is written, and the call fails with the
    error "folder cannot be opened" (Q1001).
  - **The drive cannot be read** (Windows): the drive root exists but `stat` cannot read it (the walk below). The
    entry stays in the list, nothing is written, and the call fails with the error "drive cannot be read" (Q1007).
- The walk. When `fs.realpath` fails, the main process reads each folder of the path with `stat`, from the root
  down, and stops at the first one that it cannot read [agent 42]:
  - On Windows, the drive root (`D:\`) is "drive not connected" only when it is not there (Q987, Q1004). Each other
    error on the root is "drive cannot be read" (Q1007): Node cannot tell an empty card reader or an optical drive
    with no disc and a drive that BitLocker locked apart (libuv gives `UNKNOWN` for both; an open tray gives `EIO`),
    and no permission on the root gives `EPERM` or `EACCES`. The entry stays and nothing is written in each case.
    "Not there" is `ENOENT` or `ENOTDIR` [agent 42]. Measured with Node 26.13.1 on Windows 11 (2026-11-30): a free
    drive letter and a `subst` drive whose target is gone give `ENOENT` for `stat` and the native `realpath`. Not
    measured: a card reader with no media, a locked drive, a root with no permission [NV].
  - On Linux and macOS, `ENOENT` or `ENOTDIR` on a mount folder means that the drive is not connected: a mount folder
    is a folder directly below `/Volumes`, `/mnt` or `/media`, or directly below `/media/<name>` or
    `/run/media/<name>` (Q987, Q1000) [NV: not tested on Linux and macOS]. A permanent mount point whose folder stays
    when the drive is not mounted (an `/mnt/usb` of `fstab`; also an NTFS folder mount point [agent 42]) is seen as "folder gone",
    not as "drive not connected" (the limit of Q1000). Any other error on a mount folder is "cannot open", as on any
    folder: Q1007 names a Windows drive root only [agent 42] [NV].
  - `ENOENT` or `ENOTDIR` on any other folder means that the folder is missing.
  - Any other error on a folder of the walk, for example `EACCES` on a parent folder, means that the folder cannot
    be opened: never "folder gone" and never "drive not connected" [agent 42].
  - When each folder of the walk reads, the folder itself included, the folder exists: the outcome is "cannot open",
    whatever the code of the `fs.realpath` error (Q1001) [agent 42].
  - A Windows deny of access on the folder itself makes `fs.realpath` fail with `EPERM` while `stat` still reads
    it (seen with `icacls` on Windows 11, 2026-11-30); a deny on a parent folder that is not inherited changes nothing for its children,
    because Windows bypasses the check of each folder on the way [agent 42].
- `clearRecent(): Promise<void>` (`skellycam-take:clear-recent`) empties the list and writes the file with an empty
  `folders` (Q967). It ends no pick of the run: a folder already opened in this run stays openable until the app
  quits (Q986). It ends each pending pick, so that none is saved later [agent 41].
- No call adds a path to the list other than a pending pick of the player dialog of this run, by `played` (Q965). The page asks by the path of an entry that `recent()` gave, and the main
  process uses only the stored entry [agent 41]. The page sees the paths of the list; `selectDirectory` gives the
  page the path of a pick today too.
- `TakeHandler` gets `recent()`, `dialogFolder()` (below), and a second argument of `recordPick`:
  `recordPick(folder, {recent: true})` is a pick of the player dialog, pending until `played` [agent 41]. `installTakeHandler` keeps its one
  option `recordingsFolder` (4.3).
- The page client `files/electron-take-files.ts` exports the four calls as `recentTakeFolders()`,
  `takeFolderPlayed(folder)`, `openRecentTakeFolder(folder)` and `clearRecentTakeFolders()`, and `index.ts` exports
  them [agent 41].

**The dialog.** The folder dialog of the player opens at the top entry of the list (Q957). With an empty list it
opens at the recordings folder when that is a folder, else at the home folder (`app.getPath('home')`): an explicit
`defaultPath` in each case, because with none Windows opens the dialog at the folder that it remembers for the
program (Q967) [agent 41]. Thus "Clear list" also forgets where the dialog opens [NV: the native dialog follows
`defaultPath` on each system; to be checked by hand by the user]. `TakeHandler.dialogFolder()` gives this folder. The
host asks for this dialog with `fileSystem.selectDirectory({player: true})`, which passes `dialogFolder()` as
`defaultPath`. With no input the call does what it does today [agent 41].

**No reopen.** At its start the app opens no folder of the list by itself (Q959).

**The UI** (Q946, Q967). The recording browser (10) shows a section "Recently Opened" under the folder button
when the list is not empty. It has one button for each entry, with the folder name; the tooltip of the button is
the full path. A button "Clear list" ends the section. A click on an entry calls `openRecent`, and then opens the
folder as a dialog pick does, with no dialog. On "folder gone" the browser shows "This folder no longer exists or
was moved. It was removed from Recently Opened." and reads the list again. On "drive not connected" it shows "The
drive of this folder is not connected. Connect it and try again."; the entry stays, and the focus stays on it
(Q987). On "folder cannot be opened" it shows "This folder cannot be opened now: there is no access to it, or it is
in use. It stays in Recently Opened."; the entry stays, and the focus stays on it (Q1001). On "drive cannot be read"
it shows "The drive of this folder cannot be read now: it may have no media, be locked, or deny access. It stays in
Recently Opened."; the entry stays, and the focus stays on it (Q1007). The pure function
`recentOpenMessage(error)` of `take-route.ts` gives the message key and its English text for each error [agent 42]. On "folder not allowed" (a list that another window changed) it shows no message and reads the list again.
After the open of a pick of the player dialog, the browser calls `played` with the path of the pick (`opened` false
when the open failed), and it reads the list again when the call returns true. The texts are in `en`, `es`, `zh-CN` and
`ar`; the other locales fall back to English (Q948) [agent 41]. Also [agent 41]:

- The message line is a live region (`role="status"`).
- The section is a group with the label "Recently Opened". The accessible name of each entry is its folder name
  and its full path, so two folders with one name differ.
- When the clicked entry or the whole section goes, the focus moves to the folder button.
- The folder names and paths are isolated from the direction of the text around them (U+2068 and U+2069
  in the text, the tooltip and the accessible name), for `ar`.
- A picked path keeps a root as a root: `D:\` stays `D:\` and `/` stays `/`; a root shows as itself as the name. White space stays: it is part of a folder name.

**Tests.** T-PLAY-87, T-PLAY-88, T-PLAY-90 to T-PLAY-97 (unit), T-PLAY-89 and T-PLAY-62 (electron) test these
rules. Not tested by a test, to be checked by hand by the user [agent 41]: the native dialog and its start folder; the wiring
in `electron/main/api.ts` (the `player` flag, `defaultPath` from `dialogFolder()`, `recordPick` with `recent`);
the UI section of the recording browser and its call of `played` (the host harness does not show the recording
browser); a drive that is not connected on Linux and macOS.

## 6. The take reader

### 6.1 Order of the open

1. Read the manifest (6.2). If the reader cannot use it, rebuild the links by a scan (6.3).
2. Find the device pairs and group them by `take_uuid` (6.4).
3. Read each video sidecar: header, column line, rows, footer (6.5, 6.6).
4. Read the head of each camera file, and the tail of each finished or repaired file (6.9).
5. Compute the player times (6.8), the usable counts, K, T_k and the dead cameras (7.2, 7.3).
6. Give the state of 4.4.

### 6.2 The manifest

- The reader uses `recording_manifest.json` to find the files of the take [SFF-730]. It uses
  `cameras[].video` and `cameras[].timing`. It checks that each path names a file of the snapshot and
  that the two files are a device pair (6.4) [SFF-730].
- It uses the manifest only for the take whose `take_uuid` it holds [SFF-867].
- It reads the warnings `camera_dead` with `last_frame` [M8] (7.3). It adds the code of each warning
  of the manifest to `take.warnings` of the state, for example `camera_file_short` and `take_error`
  (T-PLAY-71) ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)).
  `take.warnings` is the list of the player. It is not the take warnings of the reader result of
  SFF-887: the codes of SFF-727 are not warnings of that result (SFF-895) ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
  SFF-895 asks a reader to parse the `detail` of `camera_file_short`. The player does not parse it,
  because it shows no value of it.
- `state` = `recording` makes the take unfinished (6.11) [Y5].
- It does not use `summary` for playback [SFF-729]. It does not check `sha256` [SFF-730].

### 6.3 No manifest, or a manifest that the reader cannot use

When the manifest is missing, is not valid JSON, is not a manifest of this format, or holds another
`take_uuid`, the reader rebuilds the links by a scan of the media folder [SFF-731, SFF-867]. The take
member `manifest` is `missing` only when the file does not exist, else `invalid` [SFF-867]. Each
rebuild gives the take warning `manifest_missing` [SFF-731].

The rebuild needs `<rec>` only to find the folder files [SFF-868]. The player reads no folder file in
6a, so it does not compute `<rec>` [agent 14].

### 6.4 Device pairs, takes and counts

- A device pair is a `.csv` file of the media folder whose first line is
  `# skellyspecs=video_timing`, with the `.mkv` file of the same stem, whose first bytes are
  `1A 45 DF A3` [SFF-864]. The reader does not read an audio pair in 6a [Y1] [agent 14].
- A camera file with no sidecar is not in the take. A sidecar with no camera file is `invalid` with
  `missing_media`, and it does not count as a camera file [SFF-865].
- The reader groups the pairs by `take_uuid` [SFF-866]. A pair whose `take_uuid` does not have the
  form of SFF-703 is in no take, and it does not count in SFF-869 [SFF-865, SFF-889]
  ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). When the folder holds more than one take, the
  player opens the first take in the order of `take_uuid` and gives the folder warning
  `multiple_takes` in the state [agent 13].
- A file whose name ends in `.tmp` is ignored. The folder warning `stray_tmp` goes into the state
  [SFF-790].
- Fewer camera files than `group_size`: the take is `incomplete`, with `incomplete_take`, and the other
  files open. More: `extra_files` [SFF-869]. A refused pair counts as present for these counts
  [SFF-869].
- Two camera files with one `camera_label`: `duplicate_label`, and the reader keeps both [SFF-870].
- Sidecars that disagree on a take key: `take_fact_mismatch`; the reader uses the values of the lowest
  `group_position` [SFF-871]. A refused sidecar is not in this check [SFF-871].
- The camera order is `group_position`, then the bytes of the file name [SFF-890].

### 6.5 The sidecar header and the column line

- The header lines are `# <key>=<value>` [SFF-742]. The reader needs each key of section 8 of the
  format spec. A missing key makes the file `invalid` with `missing_metadata`; a value in a wrong form
  makes it `invalid` with `bad_metadata` [SFF-748].
- Integer forms [SFF-701]; `take_uuid` [SFF-703]; `nominal_rate` with `num` and `den` from 1 to 2^20,
  else `bad_rate` [SFF-750]; `display_rotation` in {0, 90, 180, 270}, else `bad_rotation` [SFF-751];
  the label pattern, else `bad_label` [SFF-753]; a known `clock`, else `bad_metadata` [SFF-772].
- `group_position` at or above `group_size` is read normally [SFF-748].
- A `major` other than 2 makes the file `unsupported_version` [SFF-708]. A higher `minor` reads
  normally: the reader ignores unknown header keys, unknown columns and unknown flag bits [SFF-709].
- `format_prerelease` above 0 gives the file warning `prerelease`, and the file reads normally
  [SFF-891].
- The reader finds each column by its name. The format has no reader rule for a missing column. When a
  column that the player needs is missing, the player cannot read the file: it gives `invalid` with
  `missing_metadata`, as SFF-748 does for a missing key [agent 15]. Section 14.2 lists it for the
  merged list.

### 6.6 Rows, the row CRC and the footer

- The reader uses a row only when it ends with LF, has one field for each column and has a correct
  CRC [SFF-744, SFF-746].
- A last line with no LF is torn. It ends the read, and its bytes count in `torn_bytes` [SFF-746,
  SFF-791].
- A complete row with a wrong CRC makes the file `damaged` with `crc_mismatch`. The read stops at that
  row. The rows before it are usable [SFF-746]. Thus the take plays only to the smallest usable count
  [SFF-754]. `damagedAt` is the position of the bad row. The tile of that camera shows
  "damaged at frame N", with that N, from the open, so that the user sees why the take is short [L3]
  [agent 22].
- Each integer of a row has the form of SFF-701, and each integer that is not a time is from 0 to
  2^53 − 1, else the file is `invalid` with `bad_metadata` [SFF-701]. An empty field is allowed where
  the format allows it, also each time and `source_frame_number` of a `missing` row [M3].
- The reader uses the row index as the position. It does not compare the `frame` value with it; the
  format has no reader rule for it [agent 15].
- The reader reads no data row after the first footer line [SFF-746]. A file whose last line is
  `# end` is `finished`. A file with a `# repair` line and `# end` as its last line is `repaired`. Each
  other file is `unfinished` [SFF-747, SFF-795]. When two states apply, the reader gives the first of
  SFF-886. The reader ignores the keys of the `# end` line that it does not need, also `missing=`
  [SFF-709, M3]. SFF-729 makes a reader compare `missing` of the summary with the `# end` line when
  both hold it (skellyspecs ADR-76NN item 11). The player does not make
  this comparison: it never reads `summary` (6.2) and it gives no `summary_stale` for any member
  (6.13, L2). The full result of 6c makes it ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
- The flags: bit 0 `gap`, bit 1 `filled`, bit 2 `encode_skip`, bit 3 `repeat` and the flag
  `missing`, bit 4 (16) [SFF-756, M3]. A
  usable row with `gap` gives the file warning `gap`; with `encode_skip`, the file warning
  `encode_skip` [SFF-887]. The player shows the frames with `gap`, `filled`, `encode_skip` or
  `repeat` as all other frames.

### 6.7 `missing` rows, placeholders and the short file [M1 to M5, M9]

- A `missing` row is usable when the row is usable [SFF-746]. It counts in `rows` and in
  `missingRows`.
- In a camera file of M1, each row has one block, also a `missing` row: its byte fields point at the
  placeholder [M1, M3]. Each row then has byte fields, so row k belongs to block k [SFF-740].
- In the short file of a killed camera process [M5], and in the short file of a write error on one
  camera file [U2], the late `missing` rows have empty byte fields and no block [SFF-754]. The
  row-to-block rule counts only the rows with byte fields (`byte_offset` and `byte_size`): the j-th
  row with byte fields belongs to the j-th complete block [SFF-740]. The count of SFF-759 compares
  the rows with byte fields with the blocks [SFF-759].
- The reader refuses the file (`invalid`, `bad_metadata`) when a row has one empty byte field and
  one that is not empty, when a row has empty byte fields and no flag `missing`, or when a row with
  byte fields follows a row with empty byte fields (SFF-759;
  skellyspecs ADR-76NN item 10) ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
- The player never shows a placeholder [M9]. It never decodes the block of a `missing` row. It reads
  the bytes of a placeholder only as part of a range that it checks (6.10).
- A `missing` row keeps its times and `source_frame_number` for a damaged frame that had them, and has
  them empty for a dead camera [M3]. A row with no time has no player time [M3].
- A dead camera's file is never refused because of its `missing` rows or their empty fields.

### 6.8 The time axis [SFF-781] [E8]

- The player time of each row of a camera file is its fitted time, when the sidecar is finished or
  repaired and has a fit that holds each position. Else it is `arrival_ns` for every row of the file
  that has one, and the file gets the warning `missing_fit` [SFF-781]. The reader never mixes the two
  in one file [SFF-781].
- A `missing` row with no `arrival_ns` has no player time [M3]. A `missing` row with an `arrival_ns`
  has a player time by the rule above.
- The reader uses fit lines only of a finished or repaired sidecar [SFF-747]. A sidecar of an
  interrupted repair is `unfinished`, with `fit` false and `missing_fit`, also with fit lines
  [SFF-798].
- A fit whose segments do not hold each position, in order, with no gap and no overlap, is not usable.
  The file then uses `arrival_ns`, with `missing_fit` [SFF-781] [agent 15].
- The fitted time of position p is `t0_ns` + ⌊d × `period_ps` / 1000⌋. d is the difference of the
  source frame numbers of p and `pos_first` when both rows have one, else p − `pos_first` [SFF-777].
  The reader computes it with `BigInt`. `BigInt` division rounds toward zero, so for a negative
  product x the reader rounds down itself: ⌊x / 1000⌋ = (x − (((x % 1000n) + 1000n) % 1000n)) / 1000n
  [SFF-777]. It does not read `fitter_params` and does not change its behaviour for `fitter`
  [SFF-780].
- A file whose `clock` is `synthetic` gets no `missing_fit` [SFF-863].
- The reader parses each time as a `BigInt`. A time or a fitted time with a magnitude of 2^53 or more
  makes the file `invalid` with `bad_time` [SFF-706, SFF-887]. Each other time becomes a JavaScript
  number. The times of the rows are already relative to the take start, so each such number is an
  exact integer [SFF-706] [agent 18].
- The player time of a file never decreases [SFF-782]. The format gives a reader no action when it
  does. The player does not refuse the file. Its search uses the running maximum of the player times
  of the file, so the search stays defined [agent 15].
- Each camera file has its own time base by SFF-781. One camera can use fitted times and another
  `arrival_ns` (14.3).

### 6.9 The camera file head and tail [agent 16] [agent 17]

- Head: the reader reads the first 64 KiB, and more in steps of 64 KiB when the Tracks element ends
  later. It checks the EBML header, DocType `matroska`, one Segment and the Tracks element. It notes
  the number of the video track and the start of the first Cluster. It ignores each Matroska element
  that the format spec does not name [SFF-709].
- The Segment can have an unknown size [SFF-740]. The recorder writes with PyAV (FFmpeg) and
  `cluster_size_limit=1`: while the file is live, and in the file of a killed process, the Segment has
  an unknown size, and each Cluster has a known size, holds one block and has a CRC-32 child element
  (ID `BF`) [recorder spec 6.3]. A Cluster of unknown size is also allowed [SFF-740]. The reader
  handles each of these forms.
- Tail, for a finished or repaired file: the reader reads from the end of the last block that a row
  points at to the end of the snapshot, in reads of 1 MiB. It walks the elements. When it finds a
  SimpleBlock, the rows and the blocks differ, and the file is `invalid` with `bad_metadata`
  [SFF-759]. A repaired file has no normal end and passes [SFF-794].
- The other half of SFF-759 (a block in the middle that has no row) is found when a frame is read
  (6.10). The reader does not walk the whole file at the open: a full walk costs one read for each
  block. SFF-759 allows this order (F-9, section 13).

### 6.10 Reading a frame: trust the CSV, check the block header [SFF-739] [SFF-757] [agent 17]

- The reader takes the byte range of a frame from its row: `byte_offset` and `byte_size` [SFF-757,
  SFF-740, E1].
- It reads one range from the end of the block of the previous row with byte fields to the end of the
  payload of this row. For the first row with byte fields, the range starts at the first Cluster.
- It walks the elements of the range forward. It enters a Cluster (known or unknown size [SFF-740]),
  and it skips each other element of known size: the Cluster Timestamp, the CRC-32 child, a Void
  element, and the placeholder block of a `missing` row. At the
  SimpleBlock of the row, it parses the track number as an EBML variable-size integer, then 2 bytes of
  timestamp, then 1 byte of flags [SFF-739]. It assumes no fixed header length [SFF-739].
- The block is correct when: the track number is the video track; no lacing bit is set [SFF-733]; the
  payload starts at `byte_offset`; and the payload length is `byte_size`.
- Else the rows and the blocks differ: the file becomes `invalid` with `bad_metadata` from then on
  [SFF-759]. The tile keeps its last image with the mark "camera file not readable: bad_metadata"
  [L3], and the player sends an `error` event.
- A block that `ImageDecoder` does not decode: the tile keeps its last image with the mark "damaged at
  frame N" for that frame only, and the next frames show as usual. The player does not read the
  block again in the session ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)) (proposed).
- A frame is the bytes of its block payload [SFF-738]. The reader gives them to the tile unchanged.
- During play, the reader reads one range that holds several frames (9.1). The check above runs for
  each frame of the range.

### 6.11 An unfinished take [Y5]

- A take is unfinished when its manifest has `state` `recording`, or when one or more of its camera
  files is `unfinished`. The player opens it read only, plays the rows and frames that are complete,
  and shows the mark "unfinished" [Y5]. It offers no repair [Y5].
- Where the mark goes [agent 22]: on the tile of each `unfinished` camera file; and on every tile when
  the manifest has `state` `recording`, also when all files are finished. Thus a take whose manifest
  says `recording` gets a take-level mark.
- An unfinished camera file can have no Cues and elements of unknown size [SFF-740]. The reader finds
  its frames from the byte positions of its rows [SFF-740].
- A frame of an unfinished file is usable when its row is usable and its block is complete [SFF-740].
  A block is complete when the end of its payload is not past the snapshot size [agent 12]. The reader
  uses no row after the first row with byte fields whose block is not complete, also no `missing`
  row with empty byte fields, and no block after the last usable row (SFF-740;
  skellyspecs ADR-76NN item 1). A `missing` row with empty byte fields before that row needs no block, and it is
  a usable frame [SFF-740, SFF-754].
- `torn_bytes` of the pair is the bytes of a torn last line of the sidecar, plus the bytes of the
  camera file after its last complete block when the sidecar has no `# end` line [SFF-791].
- The reader reads each complete record of the snapshot in file order, and it checks that it reached
  the end of the snapshot or a torn record [SFF-791].

### 6.12 Equal rows and the multi-camera frames

- Row k of each video sidecar is multi-camera frame k [SFF-754]. With M1, the camera files of a take
  have equal rows and equal blocks; the short file of a killed process has equal rows and fewer blocks
  [M1, M5].
- When the usable counts differ (an unfinished, damaged or refused file), the multi-camera frames are
  0 to K − 1, with K the smallest usable count of the camera files that the reader reads [SFF-754]. A
  refused file (`invalid`, `unsupported_version`) is not in K, and its tile shows "camera file not
  readable: <reason>" [L3].

### 6.13 The reader model and the reader result [L2]

The state of 4.4 holds, for each camera file and for the take, the members of the reader result that
the player needs, with the names, states, reasons and warning codes of SFF-885 to SFF-887. The reader
does not give the full result of SFF-885 (no `folder_files`, no `links`, no `other_files`, no
`legacy`, no privacy member). The full result and the conformance run come with 6c [L2].

## 7. The master clock and the frame choice

### 7.1 One clock [E1] [E4]

One clock holds the take time t for all cameras. Each tile shows, for its camera, the image that the
rule of 7.3 gives for t. No tile has its own clock. The evidence: a master clock gave a spread of 0
frames on 100 % of ticks at N = 4 and N = 8 in all 28 configurations (index-based, on identical clips)
[M `IP` F19]. One `<video>` element per camera stalled tiles at N = 8 and dropped 6 to 8 % of frames at
N = 4 [M `IP` F21].

### 7.2 Multi-camera frame time and the frame number [agent 19]

- T_k = max(T_(k-1), the largest p_c(k) over the cameras c whose row k has a player time). Thus T_k
  never goes down, also when the camera with the latest times loses its times, and a row where no
  camera has a time gets T_k = T_(k-1). A take starts at the first group frame [M7], so row 0 has a
  time in at least one camera; when it has none, T_0 is the smallest player time of the take.
- At t = T_k, each camera with a player time at row k shows row k or a later row.
- The clock range is [T_0, T_(K-1)].
- k* is state. `seekFrame(k)` and `step(n)` set k* to k (clamped to 0 to K − 1) and t to T_k*. Thus a
  step moves exactly one frame, also when two values of T_k are equal: a step back does not stick and
  a step forward does not skip.
- During play, k* is the largest k with T_k ≤ t, and not below the k* before (two equal T_k cannot
  move it back).
- At open, k* is 0, or the `initialFrame` of the host (F19), and t = T_k*.

### 7.3 The frame choice [SFF-783] [E4] [M9] [agent 20] [agent 21]

For each camera c, at take time t and frame number k*:

- **Image.** The image is the block of the largest real row k < K whose player time is at or before t.
  `missing` rows are not candidates [M9]. For this search, the player times are the running maximum of
  6.8. When two candidate rows have the same player time, the image is the row with the higher
  position. When no candidate exists (t before the first real row), the tile is black [SFF-783].
- **Mark.** When row k* of camera c is a `missing` row, the tile shows the last image with the mark
  "no frame" [Y4, M9, SFF-783], or "camera lost at frame N" when k* ≥ N of a dead camera [Y4, M8,
  SFF-895]. For a dead camera from N on, "camera lost at frame N" is the text of the "no frame" mark
  of SFF-783: the tile shows one mark, not two ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
- The player never computes a frame from its index and the frame rate [SFF-783].
- The image depends only on t and the mark only on k*, not on the history of the tile.
- **Row.** Each tile update of the player gives `row`: the camera-file row of the image that the tile shows after
  the update, or null when the tile is black. When the tile keeps its last image (a `missing` row, a row that did
  not decode), `row` is the row of that kept image. The draw callback of a host gets it (8.3)
  ([ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md)).

During play, cameras with different times can make the mark change one display refresh before or after
the image. This is a known effect of a mark from k* and an image from t (14.3).

Dead camera [M8] [agent 21]:

- With a finished manifest that the reader uses: a camera with a warning `camera_dead` is dead. The
  `detail` of the warning is `last_frame=<p> reason=<text>` [SFF-727, SFF-895]. p is the last
  row of the camera that is not `missing`. N = p + 1, the first group frame with no image [M8]. When p
  is `none`, N = 0. A `detail` that does not have this form gives the rule of the next item for that
  camera [agent 21], and the warning `camera_dead` with no frame number [SFF-895]. The take warnings
  of the player hold the code of each manifest warning, so they hold `camera_dead` in each case
  ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)). They are
  the list of the player, not the reader result of SFF-887 (6.2).
- With no manifest that the reader uses, or with a manifest whose `state` is `recording` (it has no
  warnings yet): a camera whose rows are `missing` from one row to the last row of the file is dead.
  N is the first row of that run.
- With a finished manifest and no `camera_dead` for a camera, a run of `missing` rows at the end is
  not a dead camera: the mark is "no frame". This is the case of damaged frames at the end, and of
  the short file of a write error, which has `camera_file_short` and `take_error` and no
  `camera_dead` [recorder spec 7.5].

The search is a binary search on integer nanoseconds. The rule is PREV of the evidence: it was exact on
every tick, camera and path (0 mismatches over 456 ticks × 4 cameras, Electron 35.7.5 and 45.2.3) [M
`GF08` §2.1]. PREV never shows a frame from after t, and it has no tie to break in floating-point
seconds [M `GF08` §2.3, §3].

The evidence also suggests a hold limit after the last frame [M `GF08` §3]. SFF-783 has none, and with
M1 every camera has a row to the end of the take. The player has no hold limit.

### 7.4 Play, pause, end and speed [agent 23]

- Play: at each display refresh (`requestAnimationFrame`), t increases by the speed × the elapsed
  `performance.now()` time, in whole nanoseconds.
- Pause: t becomes T_k*, as today (F9) [L4].
- End: when t reaches T_(K-1), play stops at frame K − 1 (F11). With loop on, k* becomes 0, t becomes
  T_0 and play continues (F12).
- Play when k* = K − 1 starts from frame 0 (F9).
- Speed: a rate of F13. At a rate above 1, the tiles can skip frames (9.3).

### 7.5 Seek and scrub [agent 28]

- A drag of the seek bar stops play and calls `seekFrame` for each new value (F14). The release calls
  `seekFrame` again and starts play when play was on before the drag (F14).
- The newest request wins. Each tile has at most one read and decode in flight and one pending target.
  A new target replaces the pending target. There is no queue of old targets.
- When a decode ends, the tile draws it only when no image of a newer request is on the tile. Then it
  starts the pending target, if there is one.
- The tile thus shows images during a drag, and it ends on the image of the last target.

The evidence: a JPEG `ImageDecoder` scrub at 90 frames per second of drag reached the input ceiling of
the harness, about 58 shown frames per second for each tile at N = 4 and N = 8, with a lag of 2 frames
[M `IP` F23].

## 8. The tile [Y3] [L6]

### 8.1 Decode and thread [L6]

- The tile runs on the main thread of the page. It draws on an `HTMLCanvasElement`. It decodes with
  WebCodecs `ImageDecoder` (`type: 'image/jpeg'`) [Y3, L6]. It closes each `VideoFrame` that it does
  not keep, and the decoder after each image.
- Step 4b measures the tile with 8 cameras at 60 fps. The tile moves to a worker only if that
  measurement misses its target [L6].
- The evidence decoded on the page main thread and drew with `requestAnimationFrame` [C
  `scripts/chromium_sync_scrub/harness/harness.mjs` on branch `dom/research`, M `IP` F20]. At N = 8,
  1080p30, `ImageDecoder` used 1.44 cores against 2.14 for `createImageBitmap` (Electron 45.2.3), and
  it kept the scrub rate at the harness ceiling where `createImageBitmap` fell to 49 to 51 [M `IP` F20,
  F23].
- `<video>`, MSE and the WebCodecs `VideoDecoder` cannot play MJPEG [M `CC` C1 to C3, `IP` F13].
- A JPEG with no JFIF or APP0 segment, with no DHT segment, with any marker order, or with bytes after
  the entropy-coded data must decode [SFF-738]. The recorder stores the DHT that the ring inserted
  [M6], so its files hold a DHT in each frame. A JPEG with no DHT decodes in Chrome 156 when its data
  uses the standard tables of ITU-T T.81 Annex K.3 [M review]. T-PLAY-42 checks both cases.
- A corrupted JPEG decodes with no error, with grey pixels [M review]. The tile does not use the
  decode result to find damage [L3].
- The tile ignores an EXIF orientation tag [SFF-738]. It shows the stored pixels unturned and takes
  the rotation only from `rotationCwDeg` (T-PLAY-43). Chromium applies the tag: for orientation 6,
  `ImageDecoder` gives a `VideoFrame` with `rotation` 90, and `drawImage` turns it. `ImageDecoder` of
  Electron 45.3.4 has no option to ignore the tag. Thus the decoder of the tile undoes it: when the
  frame has a `rotation` or a `flip`, it makes `new VideoFrame(frame, {rotation: r, flip})` with
  r = `rotation` when `flip` is true, else (360 − `rotation`) mod 360, and closes the first frame.
  The result has `rotation` 0 and `flip` false [M: orientations 1 to 8, Electron 45.3.4, 2026-11-20,
  [ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)].

### 8.2 Draw and rotation [SFF-751] [E5] [agent 24]

- The canvas backing size is the client size of the canvas × `devicePixelRatio`. It changes with the
  size (`ResizeObserver`), and the tile then draws again from its kept image.
- The tile draws on black (F3). It rotates the image clockwise by the rotation of the update
  [SFF-751, E5], then fits the rotated image into the canvas ("contain") (F3). The stored frame is in
  sensor orientation [SFF-735].
- The tile draws with a 2D context and `drawImage(VideoFrame)` with a canvas transform.

### 8.3 The tile interface [L6] [agent 25] [agent 26]

```ts
class Tile {
  constructor(canvas: HTMLCanvasElement, options?: Partial<TileOptions>);
  update(u: TileUpdate): Promise<'drawn' | 'superseded'>;   // newest wins
  setOptions(o: Partial<TileOptions>): void;
  close(): void;
}

interface TileOptions {
  showLabel: boolean;                        // F7; default true
  timeFormat: 'seconds' | 'timecode';        // F8; default 'timecode'
  texts: TileTexts;                          // English defaults; the host can translate
  draw?: TileDraw;                           // the overlay of a host (see "The draw callback of a host")
  onDrawn?: (update: TileUpdate) => void;    // the drawn signal of shared-packages.md 5.2
}

interface TileDrawInfo {
  width: number; height: number;  // the shown image, upright (after the rotation), in decoded image pixels
  data: unknown;                  // `drawData` of the update that gave the image
  label: TileLabel | null;        // the player: the label of the newest update; the preview: null
  row: number | null;             // the player: the camera-file row of the image; the preview: null
}

type TileDraw = (ctx: CanvasRenderingContext2D, info: TileDrawInfo) => void;

interface TileUpdate {
  jpeg: Uint8Array | null;                   // null: no new image (see below)
  rotationCwDeg: 0 | 90 | 180 | 270;         // display_rotation, or rotation_cw_deg of a ring frame
  label: TileLabel | null;                   // null: no label
  rateText: string | null;                   // the frame rate text of the camera, shown as given
  cameraState: CameraStateName | null;       // the nine states of windows-capture.md 8.1
  mark: TileMark | null;
  image?: DecodedImage;                      // the decoded image of `jpeg`, made ahead (9.1)
  blank?: boolean;                           // true: drop the image and draw black
  detail?: string | null;                    // a small text under the camera part (player-legacy.md 3.4)
  row?: number | null;                       // the camera-file row of the image; the player gives it
  drawData?: unknown;                        // the data of the host for its draw callback, for this image
}

interface DecodedImage { displayWidth: number; displayHeight: number; close(): void }  // a VideoFrame fits

interface TileLabel {
  frame: number | null;   // k* for the player; the ring frame number for the preview; null: no frame part
                          // (a preview tile before its first frame, specs/preview-4b.md 5.3 rule 5 [Q1])
  frameDigits: number;    // the digits for the leading zeros (F4)
  camera: string;         // the camera label of 8.4 for the player
  timeNs: number | null;  // the time of the shown image, relative to the start; null: no time part
  nominalFps: number;     // for the timecode frame field
  timeEstimated?: boolean; // true: `~` before the time part (player-legacy.md 2.2)
}

type CameraStateName = 'starting' | 'waiting' | 'failed' | 'checking' | 'too_slow'
                     | 'ready' | 'recording' | 'dead' | 'adjusting';

type TileMark =
  | { kind: 'not_readable'; reason: string }     // L3
  | { kind: 'read_error' }                       // L3
  | { kind: 'damaged'; frame: number }           // L3
  | { kind: 'camera_lost'; frame: number }       // Y4, M8
  | { kind: 'no_frame' }                         // Y4, M9
  | { kind: 'flagged' }                          // L6: the live preview got a flagged frame
  | { kind: 'unfinished' }                       // Y5
  | { kind: 'decoder_failed' };                  // player-legacy.md 8.2
```

- **One input for both callers.** The player and the live preview give the same `TileUpdate`. The tile
  imports nothing of the take reader [L6]. The player fills `label` and `mark`, with `rateText` and
  `cameraState` null; the preview fills `rateText`, `cameraState` and the mark `flagged`.
- **A draw with no new image** (`jpeg` = null): the tile keeps its last image, with its rotation, and
  draws it again with the new label, rate text, camera state and mark. When the tile has no image yet,
  it draws black. Thus a flagged frame of the preview and a `missing` row of the player keep the last
  image and change only the overlay [L6, M9].
- **Back to black** (`blank` true, `jpeg` null): the tile closes its image and draws black with the new
  overlay. The player uses it when no image applies at t, for example after a seek to a frame before
  the first real row of a camera (7.3, T-PLAY-46)
  ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)).
- **An image made ahead** (`image` with `jpeg`): the tile does not decode. It draws `image` at once and
  owns it: it closes it when a newer image replaces it, or at `close()`. The promise resolves with
  `'drawn'`. `jpeg` holds the bytes of the same frame. The player uses it for the images of its
  prefetch queue (9.1); the preview gives `jpeg` only
  ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)).
- **An image with no JPEG** (`image` with `jpeg` null): an update with `image` and `jpeg` null is a
  new image. The tile draws and owns `image` as above. The v1 player gives it, because it has no JPEG
  (`player-legacy.md` 11.3) [Q742 yes] [ADR-EM6A](../decisions/entries/EM6A-answers-of-the-owner-to-the-v1-playback-questions-of-revision-5.md).
- **The detail text** (`detail`): the tile draws it in small type under the camera part of the
  overlay, also when `showLabel` is off, as the rate text. `timeEstimated` puts a `~` before the time
  part [Q742 yes].
- **One mark.** An update has at most one mark. When more than one applies, the player gives the first
  in the order of the type above [agent 25].
- **Newest wins.** A new `update` supersedes an update whose decode has not ended. The promise of the
  superseded update resolves with `'superseded'`; the promise of a drawn update resolves with
  `'drawn'` after the draw. The preview uses the second as its signal after each draw
  (`specs/preview.md` section 11).
- **No read back** (2026-11-20,
  [ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)): the
  product never reads a tile canvas back (`getImageData`, `toDataURL`, `toBlob`, `readPixels`). After
  10 s of `getImageData` reads of the tile canvases at N = 8, play fell from 57 to 20 display
  refreshes per second and from 100 % to 0 % correct tiles, and it stayed there after the reads
  stopped (the 0 % of the first T-PLAY-66 runs). A test reads tile pixels only to check them.
- **One place.** Rotation, the label text, the rate text, the camera state and the marks are drawn only
  in `tile/` [Y3]. The callers give raw values; the tile formats them (8.4).

**The draw callback of a host** (rule 1 of
[ADR-7HA2](../decisions/entries/7HA2-decisions-of-the-user-on-the-review-of-the-standalone-app-q1238-to-q1242.md);
the signature of FreeMoCap; the choices are in
[ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md)). A host can give the option `draw`.
The tile then calls it, so that the host draws its overlay (for example a skeleton) on the same frame as the image.
skellycam itself gives no `draw`.

- **When.** The tile calls `draw` in each draw that has an image: a new image, a redraw for a resize or for the
  font load, an update with no new image (a paused tile, a mark, a flagged frame), and `setOptions`. The tile does
  not call `draw` when it has no image (black).
- **Where.** The tile calls `draw` after `drawImage` and before its own text boxes (8.4), between `ctx.save()` and
  `ctx.restore()`. Thus the text boxes are on top of the overlay.
- **The transform.** The host draws in upright image coordinates: the coordinates of the image after the rotation of
  the tile (8.2), in decoded image pixels. They are not the coordinates of the stored pixels. (0, 0) is the top left
  corner of the image as it shows, and (`width`, `height`) is its bottom right corner. For a rotation of 90 or 270,
  `width` and `height` are the height and the width of the decoded image. The info does not hold the rotation.
  Whether FreeMoCap needs `rotationCwDeg` in the info is open with the FreeMoCap session [[ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md) item 2]. The
  context transform holds the contain scale, the letterbox offset and `devicePixelRatio`, so the host never sees CSS
  pixels or device pixels. The tile builds it as `setTransform(s, 0, 0, s, (W − width × s) / 2, (H − height × s) / 2)`,
  with W × H the backing size of the canvas and s the contain scale of 8.2.
- **The clip.** The tile clips the call to the rectangle (0, 0, `width`, `height`). A drawing outside the image
  does not show in the letterbox. After the clip, the tile starts a new path, so the clip rectangle is not the path
  of the host.
- **The data.** `drawData` belongs to the image of its update. The tile keeps it with the image, and `info.data`
  is the `drawData` of the update that gave the shown image. An update that a newer update supersedes drops its
  data with its JPEG. A JPEG that does not decode keeps the old image, so the tile keeps its old data. An update with
  no new image (`jpeg` null and no `image`) does not change the data. A `blank` update and `close()` drop it.
- **The row and the label.** `row` of an update is the camera-file row of its image. The tile keeps it with the
  image, as `drawData`. The player gives it (7.3). When the image has a row, `info.row` is that row and
  `info.label` is the label of the newest update (the label that the text boxes show). When the image has no row
  (the live preview), both are null. When the tile keeps an old image (a `missing` row, a flagged frame, a JPEG that
  does not decode), `row` and `data` belong to the kept image, but `label` is the newest label. Thus a host keys its
  overlay on `row` or `data`, not on `label.frame`.
- **The option.** `setOptions({draw})` draws again at once, so that a host can turn a layer on or off with no new
  frame. `setOptions({draw: undefined})` removes the callback. With no callback, the tile draws as it did before:
  the same calls, the same pixels and the same timing samples.
- **The rules for the host.** The callback must be synchronous. It must not resize the canvas, keep the context
  after it returns, or change the transform or the clip outside a `save()` and `restore()` pair of its own.
- **The state after the callback.** The tile gives its own state back after each call, also when the host breaks
  the rules above: a throw between its `save()` and `restore()`, a `save()` with no `restore()`, or one `restore()`
  too many. Before its `save()`, the tile sets `lineDashOffset` to a mark value (the tile draws no dashed line).
  After the call, it calls `restore()` until `lineDashOffset` has the mark value again, at most 1024 times. Thus no
  clip, transform or style of the host stays for the text boxes or for the next frame, and the state stack does not
  grow. `ctx.reset()` is not used: it also clears the canvas.
- **A failure.** When the callback throws, the tile catches the error, reports it one time for each callback with
  `console.error`, and draws its text boxes. The update resolves as before, and the next draw calls the callback
  again.
- **The timing.** The callback runs inside the `ui_draw` bracket (`capture-timings.md` 7). It has no step of its own
  ([ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md) item 6).
- **The live preview.** A host that shows its own live preview gives `drawData` in its own `tile.update` calls.
  `PreviewTiles` of skellycam gives none, because skellycam has no overlay.

Texts (English defaults; `texts` can replace each) [agent 26]. Each text starts with a capital letter (the request
of the owner of 2026-12-08, [ADR-G46F](../decisions/entries/G46F-choices-of-the-tile-style-lane.md)). An empty text
shows no box:

| Item | Text |
|---|---|
| `not_readable` | "Camera file not readable: <reason>" |
| `read_error` | "Read error" |
| `damaged` | "Damaged at frame N" |
| `camera_lost` | "Camera lost at frame N" |
| `no_frame` | "No frame" |
| `flagged` | "Flagged frame" |
| `unfinished` | "Unfinished" |
| `decoder_failed` | "Decoder failed" |
| each camera state | the state name as a word, for example "Starting" and "Too slow" for `too_slow`; "Setting exposure…" for `adjusting` (the exposure search, camera-requests.md 1.4) ([ADR-48PY](../decisions/entries/48PY-choices-of-the-server-contract-lane.md)) |

### 8.4 The label and the overlay [E6] [agent 24]

The tile draws the overlay in the canvas, from the fields of the update [E6]. The take holds no
overlay [SFF-737].

| Part | Place | Value |
|---|---|---|
| Frame | top right: its box ends 36 CSS px from the right edge, and the top line is 8 CSS px from the top edge | `F` and `frame` with leading zeros to `frameDigits` digits (F4); none when `frame` is `null` |
| Camera | bottom left: its box is 4 CSS px from the left and the bottom edges | `camera` (F5) |
| Time | bottom right: its box ends 4 CSS px from the right and the bottom edges | `timeNs` as seconds with 3 decimals (`1.234s`), or as `HH:MM:SS:FF`, with FF = ⌊fraction of the second × `nominalFps`⌋ (F6, F8) |
| Rate text | bottom right, with the right edge of the time part; one line above the time part when the time part shows (the request of the owner of 2026-12-08, [ADR-D2P6](../decisions/entries/D2P6-choices-of-the-tile-controls-lane.md)) | `rateText` as given |
| Camera state | top left: its box starts 36 CSS px from the left edge, on the top line | the state text |
| Mark | middle, clearly visible | the mark text (Y4) |

- The places keep each text clear of the buttons of a preview tile (`preview-4b.md` 5.6), also when a button does
  not show, and the player uses the same places ([ADR-G46F](../decisions/entries/G46F-choices-of-the-tile-style-lane.md)).
  The buttons are 4 CSS px from the edges. The X (top left) and the settings button (top right) are 28 CSS px. So the
  top line is centred on the buttons (4 + (28 − 20) / 2 = 8 CSS px from the top), and the top texts start and end
  4 + 28 + 4 = 36 CSS px from the side edges. The resize handle at the bottom right is not a button: the bottom texts
  keep only the edge inset (the owner, 2026-12-08). No text is nearer than 4 CSS px to an edge.
- `showLabel` turns the frame, camera and time parts on or off (F7). The rate text, the state and the
  mark stay visible.
- The overlay has a fixed size in CSS pixels. Its text is `500 12px "Inter Variable", sans-serif`: the face of
  `--font-sans` of `skellycam-ui` and `freemocap-ui`, at the weight of their UI text, and the generic face when the
  host app does not bundle it. One line is 20 CSS px: the text with 4 CSS px above and below. Each part has a box of
  `rgba(0, 0, 0, 0.75)`. The frame part is `#00ff88`, the mark is `#ffcc00` and each other part is white (`#fff`).
  These are the colours on a host app that defines no colour tokens. The tile reads the tokens of the host from the
  computed style of its canvas at each draw, and uses a literal only when the token is not defined (decision Q20):
  - the box: `--tile-box-bg` (an optional colour of the host), else `--color-scrim-strong`, else `rgba(0, 0, 0, 0.75)`;
  - the frame part: `--color-status-ok`, else `#00ff88`;
  - the state `recording`: `--color-status-record` (coral); `failed` and `dead`: `--color-status-error-text` (red);
    `too_slow`: `--color-status-warning-text` (orange); each other state, and the camera, time and rate parts:
    `--color-text-primary`; each of them else `#fff`;
  - the marks `camera_lost`, `read_error`, `not_readable` and `damaged`: `--color-status-error-text`; `no_frame`,
    `flagged` and `unfinished`: `--color-status-warning-text`; each of them else `#ffcc00`.
  The letterbox stays `#000`.
- The digits are tabular: the tile sets `font-variant-numeric: tabular-nums` on its canvas, so that the frame, time
  and rate boxes keep their width while the digits change.
- The tile asks `document.fonts.load` for its font when it starts, and draws again when the load ends, so that the
  first draw in the generic face does not stay. The tile imports no style file
  ([ADR-G46F](../decisions/entries/G46F-choices-of-the-tile-style-lane.md)).
- The canvas `title` is "timestamp from recording" while the time part shows (F6).
- The tile keeps the text of its last overlay, so that a test can read it.
- For the player: `frame` = k*, `frameDigits` = the digits of K, `camera` = the label below, `timeNs` =
  the player time of the image row, `nominalFps` = the nominal rate of the camera.
- The label on the tile (`label.camera`) is `Cam <os_index> · <os_name>` [U Q1368] [[ADR-WAD0](../decisions/entries/WAD0-decision-of-the-user-on-the-short-camera-label-on-the-tiles-q1368.md)]. `CameraState.label` keeps
  the form below, because a host reads it [agent Q1368]. The camera label of the player is `Camera <os_index> · <os_name>`, from `device.os_index` and `device.os_name`
  of the member of the camera in `camera_configs` of the capture info JSON ([`recorder.md`](recorder.md) 6.7). The
  tiles are in the order of `group_position`. A take without these values (an older take, a take with no
  manifest, a capture info that is missing or does not parse, or a null value) shows `camera_label`
  (Q11 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md); Q851 of [ADR-88HQ](../decisions/entries/88HQ-decisions-of-the-user-on-q842-to-q856.md);
  Q919 of [ADR-70J6](../decisions/entries/70J6-decisions-of-the-user-on-the-remaining-items-of-4pps.md)). The reader finds the file by the name `<recording_name>_info.json` of the
  manifest [agent 40]. The details ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md), Q945 of
  [ADR-318R](../decisions/entries/318R-decisions-of-the-user-on-q942-to-q955.md)):
  - **The read.** The reader reads the file once, at the open, only when it uses the manifest (6.2), the
    manifest member `recording_name` is a string that is not empty and holds no `/` and no `\`, and
    `<recording_name>_info.json` is an entry of the snapshot at the root of the take folder. Else it reads
    no capture info, and each camera shows `camera_label`. A change of the file after the open changes no
    label.
  - **The file.** The reader uses the file only when it is a JSON object with `skellyspecs`
    `capture_info`, the `take_uuid` of the take and an object `camera_configs`. A file that is missing, that
    is larger than 16 MiB, whose read fails, that does not parse or that fails this check gives
    `camera_label` on each camera. The reader checks no other member: the checks of SFF-803 belong to the
    full reader result of 6c [L2].
  - **The camera.** The member of a camera is the member of `camera_configs` whose key is the `camera_key`
    of the sidecar of the camera, as SFF-803 links them. The label uses it only when `device.os_index` is a
    JSON integer from 0 to 2^53 − 1 and `device.os_name` is a string with a character that is not white
    space. `os_name` shows as it is, with no length limit: the tile cuts a long name. Each other case gives that
    camera `camera_label`, and the other cameras
    keep their labels: no member, a sidecar with no `camera_key`, the key `0` of a converted take (skellycam
    never writes it, SFF-752), and a value that is null, absent or of another type.
  - **`camera_label`** is the value of the sidecar header. A refused file whose header has no
    `camera_label` gives the empty text.
  - **No message.** A fallback gives no error, no `error` event and no warning. The label changes no camera
    order, no state, no warning and not K.
  - **Equal labels.** Two cameras can get the same label, from equal values in the capture info or from
    `duplicate_label` (6.4). Each tile shows its label as it is, with no added text; the tiles stay in the
    order of `group_position`. `duplicate_label` comes only from the `camera_label` of the sidecars
    [SFF-870], never from the label of the player.
  - The `camera` part of the overlay holds the short form `Cam <os_index> · <os_name>` [U Q1368]. The state member
    `label` (4.4) and `data-camera-label` of the host view (10) keep the long form [agent Q1368]. T-PLAY-83 and T-PLAY-84 test these rules.
  - A FreeMoCap v1 recording has no capture info of this format: its label is the stem of the video
    file (T-LEG-09 of [`player-legacy.md`](player-legacy.md)). The rules of this item do not apply to it.
- `nominalFps` of the player state, for "Rec: fps", is the nominal rate of the camera with the lowest
  `group_position`, rounded to 3 decimals as SFF-728 rounds `nominal_fps` [agent 30]. The text "Rec: <r> fps"
  shows it with at most 2 decimals and no trailing zero, for example `30`, `29.97` and `59.94` (`fpsText` of
  `skellycam-ui/src/components/playback/fps-text.ts`) [Q1057 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)]. T-PLAY-98.

### 8.5 One tile, one place [Y3]

The player calls the tile. The live preview of phase 4 calls the same tile [Y3, L6].

### 8.6 Agreement with the step 4a spec

`specs/preview.md` on branch `dom/preview`, section 11, lists what phase 4 needs. This spec gives each
item:

| Need of phase 4 | Here |
|---|---|
| A live source, without the take reader | `Tile.update` takes JPEG bytes; the tile imports nothing of `reader/` (8.3) |
| A frame rate text for each camera | `rateText` (8.3, 8.4) |
| The camera state, each of the nine states | `cameraState` (8.3, 8.4) |
| A flagged-frame mark that keeps the last image | `jpeg` = null with the mark `flagged` (8.3) |
| A rotation for each frame | `rotationCwDeg` of each update (8.2) |
| The main thread, `ImageDecoder`; a worker only if 4b misses its target | 8.1 |
| A signal after each draw | the promise of `update` resolves with `'drawn'` (8.3) |

The live view of today decodes with `createImageBitmap` on a worker and draws with a bitmap renderer on
an offscreen canvas [C `frame-decode.worker.ts`, `offscreen-renderer.worker.ts`]. `PLAN` §5 states the
same. By Y3 and L6, phase 4 changes it to this tile.

## 9. Prefetch, back-pressure and memory [agent 27] [agent 28]

### 9.1 Prefetch during play

- Each camera has a queue of decoded images ahead of t. The player decodes them with its decoder
  (`ImageDecoder` by default, with the orientation rule of 8.1). It gives each image to the tile in
  `TileUpdate.image`, with its JPEG bytes in `jpeg`, so that the tile draws it in the same display
  refresh with no decode (8.3)
  ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)). The queue
  holds at most
  min(8, max(2, ⌊64 / N⌋)) images, with N the number of cameras. The evidence used 8 decoded frames
  ahead for each camera at N = 4 and N = 8 [C `harness.mjs` `JpegPlayer`, M `IP` F19, F20].
- Each camera has at most one range read in flight. One read holds the frames that the queue needs, up
  to 4 MiB. The queue holds only real rows; it skips `missing` rows [M9].
- After a seek, the queue is emptied, and each image in it is closed.
- When play is off and the queue is full, the player still reads the row that the tile needs. It closes the
  image of the queue that is farthest from t, to make room. A tile that attaches late gets its image
  in this way. During play, a full queue gives no read.

### 9.2 Back-pressure

- A tile never draws an image of an older request after an image of a newer request (7.5).
- During play, at each display refresh, the player gives the tile the image of the queue with the
  largest position at or before the chosen row, and closes the older images of the queue. A tile never
  shows an image older than the image on it, except after a seek back.

### 9.3 Speed above 1

At a rate above 1, the prefetch reads only the rows that the clock chooses at the next display
refreshes, at the current rate. It skips the rows between them. The cost at 8 times is not measured
(M-PLAY-7).

### 9.4 Memory limits

- Decoded images held at one time: at most the queue limit + 1 (kept by the tile) + 1 (in decode) for
  each camera, so at most 64 + 2N for the take.
- Each `VideoFrame` is closed when it leaves the queue or the tile. `close()` of the player closes each
  image, each decoder and each file.
- The evidence: a working set of 987 MB at N = 8, 1080p30, with `ImageDecoder` and 8 frames ahead
  (Electron 45.2.3) [M `IP` F20].

## 10. Host integration in skellycam-ui [L1] [L4] [L5] [agent 31]

- The player of today does not change [L5].
- The new host view is `src/components/playback/CanvasTakePlayer.tsx`. It uses `PlaybackControls.tsx`
  of today as it is [L5], and it does not show the sync information warning of F16 [L4]. For this,
  `PlaybackControls` gets one optional prop `hideSyncInfo`. The player of today does not give it, so
  the player of today does not change. `CanvasTakePlayer` gives `hideSyncInfo` true [U3]. No other
  change of the player of today [L5]. It holds its
  own grid with the behaviour of F1 to F3 and its own keys with the behaviour of F9 to F12 and F20. It
  does not import code from `SyncedVideoPlayer.tsx`. The tile math of F1 and F2 is the shared module
  `src/components/playback/tile-grid.ts`: `SyncedVideoPlayer` and the live view use it too (T-PLAY-109).
- The route [L1]: when the user opens a recording, the UI calls `electronTakeFiles(path)` and
  `isTakeFolder(files)` before any backend video call. A folder in the new format opens in
  `CanvasTakePlayer`; each other folder opens in the player of today. The rest of the switch is step
  6c [L1].
- The backend playback list of the recorder spec shows a new-format take with `needs_new_player: true`,
  and its video endpoints give HTTP 409 [recorder spec 10, item 13]. The recording browser shows the
  mark as information only. The mark never stops the UI from opening the take in the new player.
- The reader accepts only the name `skellyspecs`. The format was never deployed under its old name
  (recorder spec 6.10, [ADR-H606](../decisions/entries/H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md)): a file with the old name is not a file of this format [SFF-864].
- The loading message (F18) counts the cameras whose first image is drawn, and each camera whose tile
  got a mark or black (a refused file, no real row at t, no frame) ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
- A take of the new format in a folder that the handler refuses (L7) does not go to the player of
  today. The recording browser tells the user to open the folder with the folder dialog and shows a
  button that opens it ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)).
- The recording browser shows the recently opened folders of 5.10 and their "Clear list" button.
- The host gives `initialFrame` and gets `frame` events for F19.

## 11. Performance

### 11.1 Versions that the evidence measured

- Electron 35.7.5 with Chromium 134.0.6998.205, Electron 45.2.3 with Chromium 156.0.8078.80, and Chrome
  156 (functional runs only) [M `IP` header, `RT` header].
- One Windows 11 machine: Intel i7-14700K, NVIDIA RTX 3070 (the active Chromium GPU), Intel UHD 770
  present and not used [M `IP` header].
- skellycam-ui pins Electron 45.3.4 [C `package.json`]. The review ran its experiments in Electron
  45.3.4 (Chrome 156) and Node 24.15 [M review]. The timing results on 45.3.4 are [NV].
- The CI pins Node 26.13.1 (12.6). Nobody ran the module or its tests on Node 26.13.1 [NV].

### 11.2 Measured

| Item | Value | Source |
|---|---|---|
| Frame-exact seek and step, JPEG by range read | 800/800 seeks and 976/976 steps for each decode path and browser | [M `IP` F4] |
| Camera JPEGs out of an MKV by range read | 450 of 450 byte-identical, 720p, 300 frames, decode with both paths (untimed) | [M `IP` F14] |
| Frame choice by time, 4 cameras with different times, gaps, late start, early end | 0 mismatches, 456 ticks × 4 cameras, PREV and NEAREST, Electron 35 and 45, 720p, fixed tick list | [M `GF08` §2.1] |
| Sync spread with a master clock, N = 4 and N = 8, 1080p30 | 0 frames on 100 % of ticks (index-based, identical clips) | [M `IP` F19] |
| Seek latency p50, JPEG range read + `ImageDecoder`, 1080p | 4.6 ms (Electron 45.2.3), 4.4 ms (Electron 35.7.5) | [M `IP` F18] |
| CPU, N = 8, 1080p30 sync, `ImageDecoder` | 1.44 cores (45.2.3), 1.45 cores (35.7.5), Electron processes only | [M `IP` F20] |
| Working set, same case | 987 MB (45.2.3) | [M `IP` F20] |
| Scrub, 90 frames/s of drag, `ImageDecoder` | 58.0 to 58.75 shown/s for each tile at N = 4 and 8 (the input ceiling of the harness), lag 2 frames; 3.05 to 3.20 cores at N = 8 | [M `IP` F23] |
| Transport, `protocol.handle`, 16 × 60 fps × 150 kB, 4 s | 960 reads/s, 0 dropped ticks (median of 5) in both Electrons; 113 to 116 % of one core for all processes; the handler 75 to 78 % of one core in the main process | [M `RT` §5] |
| Small reads (1.5 and 4 kB), concurrency 1 | p50 0.3 to 0.5 ms (`protocol.handle`) | [M `RT` §5] |

Limits: the timed JPEG clips were `mjpeg_qsv` re-encodes of about 207 kB, not camera bytes; the bench
read them from a local HTTP server in the Electron main process, not through `protocol.handle`; one
run for each configuration; a warm page cache [M `IP` §3.3, §5]. The JPEG timing on camera bytes is
[NV] [M `IP` §6].

### 11.3 Targets of 6a (to verify with the benchmarks) [agent 36]

| Case | Target | Benchmark |
|---|---|---|
| N = 8, 1080p30, speed 1, 60 s | After 1 s, in 99 % of display refreshes or more, each tile shows its chosen image; Electron CPU at most 2.0 cores; working set at most 1.5 GB | T-PLAY-66 |
| N = 4, 1080p30 | Seek: all tiles drawn, p50 at most 10 ms, p95 at most 33 ms | T-PLAY-67 |
| N = 8, 1080p30, drag at 90 frames/s, input each 16 ms | At least 50 shown frames/s for each tile | T-PLAY-68 |
| Transport, 16 × 60 fps × 150 kB, 60 s | At most 0.5 % dropped ticks | T-PLAY-65 |
| Main process during the transport case | IPC round trip p95 at most 50 ms | T-PLAY-69 |
| N = 8 tiles alone, 1080p30 and 1080p60, with the FreeMoCap skeleton callback and its `drawData` for each frame (8.3) | `TaskDuration` share of the page at most 0.5, the limit of B-3 of `preview-4b.md` 6.3 ([ADR-0ZKW](../decisions/entries/0ZKW-first-run-of-the-step-4b-preview-benchmarks.md)); the callback time recorded as its own number | T-PLAY-106 |

Step 4b measures the tile with 8 cameras at 60 fps for the live preview [L6]. That measurement is not
part of 6a.

### 11.4 Not measured

720p60; 16 cameras of playback (the transport only was measured at 16); the cameras' own JPEG bytes
(timed); Linux and macOS; timing on Electron 45.3.4; speed above 1; takes longer than 600 frames; a
cold disk; a low-end laptop; a file that a writer still writes; real clock alignment across cameras
(GF08 aligned the clocks by construction) [M `GF08` §3, `IP` §6, `RT` §5].

## 12. Tests

### 12.1 Kinds and runners [agent 34]

- **unit**: the reader, the clock, the frame choice, the scheduling and the `TakeFiles` check suite on
  the Node implementation. No browser. Node with `node --test --experimental-strip-types`, as the
  existing test `electron/main/services/tests/unit/graceful-python-shutdown.test.mjs` [C `package.json` `test:recording-shutdown`].
  The decoder and the time source are test doubles.
- **component**: the tile and the player in Electron 45.3.4, with the real `ImageDecoder` and canvas.
  `@playwright/test` 1.65.1 starts a test Electron app (`tests/harness/`) with `_electron.launch`. A
  test Vite config builds the harness page and the harness main process. The tests of the host view are
  in `skellycam-ui/src/components/playback/tests/` and use the same runner.
- **electron**: the handler, in the same test Electron app, with real files. The harness gives
  `installTakeHandler` a temporary `recordingsFolder`, and it sets the Electron `userData` folder to a
  folder in the temporary folder of the test, so no test touches the profile of the user and the
  checks of 5.3 see each file of the harness ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md)). It has two test-only
  hooks: one records a dialog pick (with `{recent: true}`, a pick of the player dialog of 5.10), one makes the
  reads of one path fail.
- **No request outside the harness** [ADR-8HHG](../decisions/entries/8HHG-no-request-outside-the-browser-test-harness.md): a browser test sends no request outside its harness. The
  harness main process blocks each `http`, `https`, `ws` and `wss` request, except to a loopback port that its hook
  `allowServerPort` registered. The hook refuses 53117. A browser test registers a port only from a started
  `UiServer` of `preview-kit.ts` (the port that `ui_server.py` bound); the preview bench registers the port of its
  config. The fetch of each harness page refuses each server URL that the page did not allow. The close of the app
  fails the test with each blocked or refused request; the check runs before the close, so a close that fails does
  not hide it. The preview bench run fails with the same list at its end. A request that starts during the close is
  not checked. The page `camera-list` sets the server URL of the app to `no-server.invalid:9` at load, with the public
  setters of `serverUrls` (RFC 2606 reserves `.invalid`, so the name never resolves [@rfc2606]). The page `preview` sets its own
  host and port. The pages `harness` and `host` use no server URL. No product code changes for these guards.
- **benchmark**: timed runs on the Windows test machine, started by hand. They record results and
  compare them with the targets of 11.3. They do not run in CI.

Today: the UI has one Node test (`test:recording-shutdown`). No UI test runs in CI [C `.github/workflows/`].

npm scripts: `test:player:unit` and `test:player:browser`. No new npm package is needed.

### 12.2 Fixtures [Y7] [agent 32]

- The fixture builder is TypeScript in `skellycam-ui/packages/player/tests/fixtures/`. It runs in Node. Each
  test builds its takes at run time in a new temporary folder below the test `recordingsFolder` and
  deletes it after the test. No take, JPEG or MKV goes into the repository.
- It writes the files from the format spec and M1 to M10: the MKV of section 6 (EBML header, Segment,
  Info, Tracks with one `V_MJPEG` track, Clusters, one JPEG per SimpleBlock); the sidecar of sections 7
  and 8 with the row CRC (`zlib.crc32` of Node), the flag `missing`, fit lines and the `# end` line
  with `missing=`; and the manifest of section 5 with the warning `camera_dead` and `last_frame`. It
  does not use the recorder code, so the tests check the recorder and the player against the spec, not
  against each other.
- Synthetic JPEGs: the flat-block encoder of 12.2.1. A row of blocks is a barcode of the camera index
  and the position. Four quadrants of four colours show the rotation. Options: the sampling factors;
  no DHT segment (the data still uses the Annex K tables, so it decodes [M review]); the DHT inserted
  before the first SOS, as the ring does [M6]; no APP0 segment; an EXIF orientation tag; bytes after
  the EOI.
- Placeholders [M2]: for each camera file, one black JPEG from the same encoder, with the width, the
  height, the component count and the sampling factors of the SOF segment of the first frame of that
  camera that is not `missing`, made once and written for each `missing` row [F-1 of the recorder
  spec].
- The MKV of the fixtures `unfinished`, `dead_short` and `write_error_short` has the form that FFmpeg
  writes live (6.9): a Segment of unknown size, and one Cluster of known size for each block, with a
  CRC-32 child. The other fixtures have a finished file with known sizes. One `block_*` fixture has a
  Cluster of unknown size.
- A Node implementation of `TakeFiles` (`tests/fixtures/node-take-files.ts`) reads the temporary folder
  for the unit tests.
- The benchmarks make larger JPEGs at run time with the JPEG encoder of Chromium
  (`OffscreenCanvas.convertToBlob`, quality 0.9) from a noise pattern with a barcode, about 190 kB at
  1080p, near the 192,382 B mean of the C922 at 1080p [M `IP` §3.3] [agent 33].

The takes that the builder makes:

| Fixture | Content |
|---|---|
| `normal` | 4 cameras × 120 rows at 30/1, finished, fit lines, a manifest, rotation 0, 4:2:2 |
| `offsets` | 4 cameras with different arrival offsets (0, +7.65 ms, −3 ms, +19.9 ms) and jitter, and two rows 11 µs apart, after `GF08` §1.1 |
| `missing` | `normal` with damaged frames in camera 1 at rows 0, 10 and 40 to 59: `missing` rows with placeholders, times kept at rows 10 and 40 to 59, no time at row 0; `missing=22` |
| `dead` | `normal` with camera 2 dead after row 69: placeholders and `missing` rows with no time from row 70 to 119; the manifest warning `camera_dead` with `last_frame` 69; `missing=50` |
| `dead_no_manifest` | `dead` with no manifest |
| `dead_short` | `normal` with camera 3 from a killed process: 80 blocks in the MKV; rows 80 to 119 `missing` with empty byte fields and no time; a `# repair` line and a `# end` line; the manifest warnings `camera_dead` (`last_frame=79 reason=hang`) and `camera_file_short` (`blocks=80 rows=120`) |
| `write_error_short` | as `dead_short`, for a write error on the file of camera 3: the manifest warnings `camera_file_short` and `take_error`, and no `camera_dead` [U2] |
| `trailing_damage` | `normal` with a manifest, no `camera_dead`, and camera 1 `missing` (with times) from row 115 to 119 |
| `unfinished` | manifest `state` `recording`; no `# end`; usable counts 120, 97, 120 and 110: camera 1 with its last blocks cut in the MKV after row 96, camera 3 with a torn last line after row 109 |
| `recording_finished` | manifest `state` `recording`; each sidecar finished |
| `no_manifest` | `normal` with no manifest; `bad_manifest_*`: not JSON, not a manifest, another `take_uuid` |
| `bad_crc` | `normal` with a wrong CRC in row 50 of camera 1 |
| `rotations` | 4 cameras with `display_rotation` 0, 90, 180 and 270 |
| `no_fit` | `normal` with no fit lines in camera 2; and a fit that does not hold each position |
| `fit_negative` | a fit segment in which a source frame number is below that of `pos_first` (a negative d) |
| `header_*` | one changed sidecar each: leading zero, `+` sign, a `take_uuid` with dashes, row integer 2^53, rate 0/1 and 2^20 + 1, rotation 45, bad label, missing key, missing column, unknown clock, major 3, minor 1 with an unknown key, column and flag bit 7, prerelease 0 and 1, a time of 2^53, a `frame` value that is not the position, a time that decreases |
| `block_*` | a payload offset that is wrong by 1; an extra block in the middle; a block with a lacing bit; an extra block after the last row; a 2-byte track number and 8-byte sizes; a Void element and a Cluster start between two payloads |
| `jpeg_forms` | JPEGs with no DHT, with an inserted DHT, with no APP0, with an EXIF orientation 6, with 1 KiB of bytes after the EOI |
| `pairs` | a lone MKV, a lone sidecar, a sidecar with no mark, a `.tmp` file, an audio pair, two takes |
| `counts` | fewer and more camera files than `group_size`, a duplicate label, a take key that differs |

#### 12.2.1 The flat-block JPEG encoder [agent 32]

The recorder spec uses this description as the model of its placeholder, so it is exact:

- Markers in this order: SOI; optional APP1 (EXIF, only for the EXIF option); one DQT segment with two
  8-bit tables, table 0 (Y) and table 1 (Cb and Cr), each with all 64 entries equal to 16; SOF0
  (baseline sequential DCT, sample precision 8); one DHT segment with the four tables of ITU-T T.81
  Annex K.3 (DC luminance as class 0 id 0, AC luminance as class 1 id 0, DC chrominance as class 0 id
  1, AC chrominance as class 1 id 1), left out by the option "no DHT"; SOS; the entropy-coded data;
  EOI. No APP0, no DRI, no restart marker.
- SOF0 holds the height, the width and the components: either 1 component (id 1, Y) or 3 components
  (ids 1, 2 and 3: Y, Cb, Cr). Each component has its own H and V from 1 to 4, with the sum of H × V
  over the components at most 10 (T.81 B.2.2); the Y component uses quantisation table 0, Cb and Cr use
  table 1. The fixtures use Y 1x1, 2x1 and 2x2 with Cb and Cr 1x1 (4:4:4, 4:2:2 and 4:2:0), and 1
  component.
- SOS holds all components of SOF0, in SOF0 order (interleaved), with Y on DC table 0 and AC table 0,
  Cb and Cr on DC table 1 and AC table 1; Ss = 0, Se = 63, Ah = Al = 0.
- The image is padded to whole MCUs. Each 8 × 8 block holds one flat value v (0 to 255) for its
  component, so its DC coefficient is (v − 128) × 8 / 16, rounded to the nearest integer, and each AC
  coefficient is 0. The encoder codes each block as the DC difference from the previous block of the
  same component (Annex F.1.2.1), then the AC code 0x00 (EOB). It inserts a 0x00 byte after each 0xFF
  byte of the data, and pads the last byte with 1 bits.
- A black placeholder has Y = 0 and Cb = Cr = 128 in each block (Y only for 1 component).

### 12.3 Test list

| ID | Kind | What it does | Pass criterion |
|---|---|---|---|
| T-PLAY-01 | unit | Build `normal` and `missing`, then parse them back with an independent small parser in the test. | One `V_MJPEG` track; one SimpleBlock per row at the CSV offsets; each row CRC is the zlib CRC-32 of its bytes; each JPEG starts with SOI and ends with EOI; the SOF of each placeholder has the size and the sampling factors of the first frame of its camera; `missing=` equals the count of `missing` rows. |
| T-PLAY-02 | unit | Open `normal` through the manifest. | 4 cameras in `group_position` order; each pair from `cameras[]`; `manifest` `present`; no warning except `prerelease`. |
| T-PLAY-03 | unit | Open `no_manifest`. | The same 4 cameras by a scan; `manifest` `missing`; take warning `manifest_missing`. |
| T-PLAY-04 | unit | Open the three `bad_manifest_*` takes. | `manifest` `invalid`; a rebuild by scan; `manifest_missing`. |
| T-PLAY-05 | unit | `counts`: a manifest path to a deleted sidecar; 3 of 4 files; 5 files for `group_size` 4; one refused pair of 4. | `incomplete` with `incomplete_take`; `extra_files`; the refused pair counts as present, is not in K, and gets the mark "camera file not readable". |
| T-PLAY-06 | unit | Open `pairs` with a recording spy on `TakeFiles`. | The lone MKV is not in the take; the lone sidecar is `invalid` with `missing_media` and not counted; a sidecar with no mark is ignored; no read of the `.m4a` file. |
| T-PLAY-07 | unit | Open `pairs` with two takes and a `.tmp` file. | The first take in `take_uuid` order opens; warnings `multiple_takes` and `stray_tmp`; the `.tmp` file is not read. |
| T-PLAY-08 | unit | Open each `header_*` form fixture. | `invalid` with the reason of 6.5 for each: `bad_metadata`, `bad_rate`, `bad_rotation`, `bad_label`, `missing_metadata` (also for the missing column); the other cameras open. A `take_uuid` with dashes: the pair is in no take and does not count, so 3 cameras and `incomplete_take` [SFF-865, SFF-869, SFF-889]. |
| T-PLAY-09 | unit | Open the version fixtures, and `normal` with one row flagged `gap` and one flagged `encode_skip`. | Major 3: `unsupported_version`, reason null; minor 1: reads with the unknown key, column and flag bit; prerelease 1: warning `prerelease`; prerelease 0: no warning; the flagged rows give the file warnings `gap` and `encode_skip`, and their images are chosen as other images. |
| T-PLAY-10 | unit | Times of 2^53 − 1 and of 2^53; `take_start_host_ns` above 2^53. | 2^53 − 1 reads exactly; 2^53 gives `invalid` with `bad_time`; the large take start parses as `BigInt` with no loss. |
| T-PLAY-11 | unit | Open `bad_crc`. | Camera 1 `damaged`, `crc_mismatch`, `rows` 50, `damagedAt` 50; K = 50; the other cameras have 120 usable rows. |
| T-PLAY-12 | unit | Camera 3 of `unfinished` (torn last line). | The torn row is not used; `torn_bytes` includes its bytes; state `unfinished`. |
| T-PLAY-13 | unit | Footer cases: rows after `# end`; a `# repair` line with `# end` last; a `# repair` line with no `# end`. | No row after the first footer line; `repaired`; `unfinished`. |
| T-PLAY-14 | unit | `normal` with two fit segments, a source frame gap and a `period_ps` with a remainder; `fit_negative`. | Each fitted time equals an independent `BigInt` computation of SFF-777 with floor division, also for the negative d; a change of `fitter` changes nothing. |
| T-PLAY-15 | unit | `no_fit` and the `unfinished` takes; a sidecar with `clock` `synthetic` and no fit. | Arrival times for the whole file, `missing_fit`, `fit` false; with fit lines in an unfinished file still arrival times; `synthetic`: no `missing_fit`. |
| T-PLAY-16 | unit | The `header_*` fixtures with a wrong `frame` value and with a decreasing time. | Neither file is refused; the position is the row index; the search over the decreasing file uses the running maximum and gives the same image as a reference that uses it. |
| T-PLAY-17 | unit | Open `missing`; choose at the frame numbers 0, 9, 10, 40, 59 and 60 (t = T_k), with a spy on the reads and the test decoder. | The `missing` rows are usable and counted; each maps to its placeholder block; no placeholder is decoded; at k* = 10 the image is row 9 and at 40 to 59 row 39, each with "no frame"; at k* = 0 the tile is black with "no frame"; at 60 the image is row 60 with no mark. |
| T-PLAY-18 | unit | Open `dead`. | Camera 2 is not refused; `deadFrom` = 70 from the manifest; for k* ≥ 70 the image is row 69 and the mark "camera lost at frame 70"; T_k for k ≥ 70 comes from cameras 0, 1 and 3; K = 120. |
| T-PLAY-19 | unit | Open `dead_no_manifest` and `trailing_damage`. | `dead_no_manifest`: `deadFrom` = 70 from the run of `missing` rows at the end; `trailing_damage`: no dead camera, the mark at rows 115 to 119 is "no frame". |
| T-PLAY-20 | unit | In `missing`: row 10 (a `missing` row with a time) and row 0 (with no time), against a reference; a variant in which no camera has a time at one row. | T_10 uses the time of camera 1 at row 10; T_0 ignores camera 1; at the row with no time T_k = T_(k-1); images as T-PLAY-17. |
| T-PLAY-21 | unit | Open `dead_short`; also a copy whose `camera_dead` has `last_frame=none`. | Camera 3 is `repaired` and not refused; rows 80 to 119 have no block; the SFF-759 count compares 80 rows with byte fields and 80 blocks and passes; the unknown-size Segment and the CRC-32 children are read; `deadFrom` = 80 from `camera_dead`; with `none`, `deadFrom` = 0. |
| T-PLAY-22 | unit | Open `unfinished`. | Usable counts 120, 97, 120 and 110; K = 97; T_k and k* only to 96. |
| T-PLAY-23 | unit | Open `unfinished` and `recording_finished`. | `take.unfinished` true in both; camera 1 uses no row with byte fields after its last complete block; `torn_bytes` adds the bytes after that block; no file is written. |
| T-PLAY-24 | unit | Open `normal` with a `TakeFiles` whose snapshot sizes are smaller than the files: half of the last block and 2 rows are past the snapshot. | The rows and the block past the snapshot are not used; the file is read as unfinished. |
| T-PLAY-25 | unit | Read each frame of `block_*` with a 2-byte track number and 8-byte sizes. | Each payload equals the JPEG that the builder wrote; no fixed header length is used. |
| T-PLAY-26 | unit | Read the frames around a Void element, a Cluster start, a placeholder block and an unknown-size Cluster. | Each payload is correct. |
| T-PLAY-27 | unit | `block_*`: a wrong offset; an extra block in the middle; a laced block; an extra block after the last row; a Cues tail. | Wrong offset, middle block and laced block: `invalid` with `bad_metadata` at the read of that frame, and an `error` event; extra block at the end: `invalid` at the open; Cues tail: passes. |
| T-PLAY-28 | unit | A camera file with no EBML magic. | Not a device pair; the sidecar is `invalid` with `missing_media`. |
| T-PLAY-29 | unit | Frame choice on fixed lists: each exact time, 1 ns before and after, equal times, before the first real row, after the last. | The largest real row with p ≤ t; equal times give the higher position; before the first real row, black; no use of index × rate (a list with irregular times proves it). |
| T-PLAY-30 | unit | T_k on `offsets` with two equal values of T_k; `step(±1, ±10)`, also at both ends and across the equal values. | T_k as 7.2; each step moves k* by exactly the step; no stick and no skip at the equal values; steps clamp to 0 and K − 1. |
| T-PLAY-31 | unit | The clock with a scripted time source: play at each rate of F13, end with loop off and on, play at the last frame, pause. | t advances by rate × elapsed time; stop at frame K − 1; loop to frame 0; play at the end starts from frame 0; pause sets t = T_k*. |
| T-PLAY-32 | unit | 100 seeks within 200 ms to one tile, with a test decoder of random delay 1 to 30 ms. | At most one decode in flight; after the last decode, the tile shows the last target; no draw of an older request after a newer draw. |
| T-PLAY-33 | unit | Play at rates 1 and 8 with a slow test decoder. | The drawn position never goes down during play; each image that is not drawn is closed. |
| T-PLAY-34 | unit | `offsets` and `missing`: 456 fixed ticks in a shuffled order (exact times, midpoints, ±1 ns, ±1 ms, inside `missing` runs, at the start, at the end), after `GF08` §1.4. | Each image and each mark equal a brute-force reference written independently in the test. |
| T-PLAY-35 | - | Replaced by the player part of T-PKG-1 ([`shared-packages.md`](shared-packages.md) section 6). | - |
| T-PLAY-36 | unit | `counts`: a duplicate label; a take key that differs in camera 2. | `duplicate_label` and both kept; `take_fact_mismatch` and the values of `group_position` 0. |
| T-PLAY-37 | unit | The overlay text of `tile/format.ts`: `frameDigits` 1, 3 and 5; times 0.0334 s and 3,725.5 s; rates 30 and 29.97; both formats; `timeNs` null. | `F` with 1, 3 and 5 digits; `0.033s` and `3725.500s`; timecode `00:00:00:01` and `01:02:05:15` (14 at 29.97); no time part for null. |
| T-PLAY-38 | unit | N = 4 and N = 16 with a counting test decoder; play, seek and close. | Open images never exceed min(8, max(2, ⌊64/N⌋)) + 2 for each camera; 0 open images after `close()`. |
| T-PLAY-39 | unit | The shared `TakeFiles` check suite on the Node implementation: entries, sizes, `readRange` at the start, the middle and the end, a range past the snapshot, `readWhole` with a limit, a path not in the entries. | Each result as 5.1 [L8]. |
| T-PLAY-40 | component | A bare page with only `Tile` (no host code, no reader): one update with a barcode JPEG. | The canvas pixels of each block equal the block colour within ±8 levels; the promise resolves with `'drawn'`. |
| T-PLAY-41 | component | `rotations`: draw each camera. The poll waits for a drawn tile (`{camera, position: 0, black: false}`) [[ADR-2S74](../decisions/entries/2S74-choices-of-the-flaky-tests-lane.md)]. | The quadrant colours are at the upright corners for 0, 90, 180 and 270. |
| T-PLAY-42 | component | `jpeg_forms`: no DHT (Annex K data), inserted DHT, no APP0, bytes after the EOI. | Each decodes; pixels as T-PLAY-40. |
| T-PLAY-43 | component | `jpeg_forms`: EXIF orientation 6 with rotation 0. | Drawn as stored, not rotated. |
| T-PLAY-44 | component | Label on and off; seconds and timecode; the canvas title. | The kept overlay text changes as T-PLAY-37; with the label off, no frame, camera or time text; the title is "timestamp from recording" while the time shows. |
| T-PLAY-45 | component | `Tile` alone: an image, then updates with `jpeg` null and each of the nine camera states, a rate text, the mark `flagged` and no mark; then two quick updates. | The image pixels stay; only the overlay changes; each state text shows; the first of the two quick updates resolves `'superseded'`, the second `'drawn'` [L6]. |
| T-PLAY-46 | component | Player on `missing`: seek to rows 9, 10, 40 to 59 and 0. | The barcode shows row 9 or 39 with "no frame"; the placeholder is never drawn; at row 0 black with "no frame" [M9]. |
| T-PLAY-47 | component | Player on `dead` and `dead_no_manifest`: seek to rows 69, 70 and 119. | Row 69 normal; rows 70 and 119 show the image of row 69 with "camera lost at frame 70", in both takes. |
| T-PLAY-48 | component | `unfinished` and `recording_finished`: open and play to the end. | "unfinished" on the tiles of the unfinished files; on every tile of `recording_finished`; play ends at K − 1. |
| T-PLAY-49 | component | `offsets` and `missing`: the 456 ticks of T-PLAY-34 through `seekFrame` and the clock, with the Electron `TakeFiles` and the real handler, waiting for each draw. | The barcode and the mark of each tile equal the reference for each tick. |
| T-PLAY-50 | component | `normal`: play 3 s at 1, pause, play to the end, loop on for one more pass. | After the pause, t = T_k* and each barcode equals the choice; the end stops at K − 1; loop starts again from frame 0. |
| T-PLAY-51 | component | Host view `CanvasTakePlayer` with today's `PlaybackControls`: each button, each key of F9 to F12, Shift steps, a key while the seek bar has the focus, a key in a text input, each speed, a seek drag and release while playing. | Each command changes the state as F9 to F15 and F17 give; keys do nothing while an `<input>` has the focus; the sync warning button is not shown [L4]; the drag shows images and the release resumes play. |
| T-PLAY-52 | component | Host view grid: 1, 4 and 9 cameras; manual columns 2; reset; drag tile 1 onto tile 3. | Auto tiling as today; 2 columns; reset restores the layout; tiles 1 and 3 swap. |
| T-PLAY-53 | component | Host view: `initialFrame` 50; play 2 s; the loading message; an empty camera list; the route with a folder of today's format and a take folder. | The first draw is at frame 50; `frame` events at most 5 per second; the loading count; the empty state; the old folder opens in today's player and the take in the new one [L1]. |
| T-PLAY-54 | component | `bad_crc`; `counts` with a refused pair; the read fault hook on camera 3 of `normal` during play. | "damaged at frame 50" on camera 1 from the open; "camera file not readable: <reason>" on the refused camera; "read error" on camera 3 with its last image; the other tiles keep playing [L3]. |
| T-PLAY-55 | electron | The range matrix of 5.6 on a file of 1 MiB whose snapshot size is 512 KiB (512 KiB appended after the open): no range, `a-b` inside, `a-b` across the snapshot end, `a` at the snapshot size, a suffix range, an open end, two ranges, a malformed range, a POST. | Status, bytes and headers as 5.6; no byte at or above the snapshot size is served. |
| T-PLAY-56 | electron | 640 reads of 150 kB at concurrency 16, default session cache. | 0 failed reads [M `RT` §8 item 2]. |
| T-PLAY-57 | electron | Requests that try to leave the folder: `..`, `%2e%2e`, `\`, an absolute path, a file in `annotated_videos/`, a name not in the list, a link to a file outside (a junction to a folder on Windows; a file link on Linux and macOS), a token in upper case, a closed token. | No byte of a file outside the allow-list reaches the page; each such request gets 404 or reads an allowed file; the token is 32 lower-case hexadecimal characters. |
| T-PLAY-58 | electron | During an open take: append 1 MiB to a camera file; replace the manifest by a rename (as `os.replace`); delete a camera file after its first read; delete another camera file before its first read. | The append: reads within the snapshot unchanged; the rename succeeds on each system; the first deleted file stays readable; the second gives a read error. |
| T-PLAY-59 | electron | A test variant of the handler answers 200 with the exact length, 200 with the whole file, and 206 with a wrong `Content-Range` start. | The page client accepts only the first; the two others are read errors. |
| T-PLAY-60 | electron | A sparse file of 5 GiB; read 3 ranges past 4 GiB. | The bytes equal the bytes that the test wrote at those offsets. |
| T-PLAY-61 | electron | Open `normal`, play it to the end, seek 50 times, close. | Each file of the folder has the same bytes and modification time as before [SFF-799]. |
| T-PLAY-62 | electron | Open a folder outside the test `recordingsFolder` and not picked; the page calls each bridge and IPC channel of the module with that folder; the same folder after the test hook records a pick of the player dialog (`{recent: true}`) and the page calls `played`; a folder inside the `recordingsFolder`; a link inside the `recordingsFolder` to an outside folder. | Refused with "folder not allowed" and no token, also after the page calls; the page calls add no entry (`recent()` is empty); allowed after the pick; refused again after a restart of the harness, while `recent()` still lists it (it opens again only by a click, T-PLAY-89); from before the page calls to after the restart, no file below the temporary folder of the test is added or changed outside the user data folder of the harness, and the only file below the temporary folder that holds the path of the pick is `recent-take-folders.json` of the user data folder; no `picked-take-folders.json` exists (5.3, 5.10, ADR-4D94, ADR-70J6, ADR-8J08); allowed inside; the link is refused [L7, U1]. |
| T-PLAY-63 | electron | Open a take in window A; navigate A; open a take in window B, then open a second take in B; close B. | A's token gets 404 after the navigation; B's first token gets 404 after the second open; B's second token gets 404 after the close. |
| T-PLAY-64 | electron | The shared `TakeFiles` check suite of T-PLAY-39 on the Electron implementation. | The same results as T-PLAY-39 [L8]. |
| T-PLAY-65 | benchmark | 16 readers × 60 fps × 150 kB for 60 s through the handler; CPU of the main, renderer and GPU processes. | Target 11.3; results recorded [M `RT` §8 item 3]. |
| T-PLAY-66 | benchmark | Play N = 4 and N = 8, 1080p30, 60 s, Chromium JPEGs of about 190 kB; read the barcode of each tile at each refresh. | Target 11.3; results recorded. |
| T-PLAY-67 | benchmark | 200 seeks at N = 1, 4 and 8. | Target 11.3; p50, p95 and maximum recorded. |
| T-PLAY-68 | benchmark | Scrub at 90 frames/s for 8 s at N = 4 and 8. | Target 11.3; shown/s, lag and CPU recorded. |
| T-PLAY-69 | benchmark | IPC round trips and window events of the host while T-PLAY-65 runs. | Target 11.3 [M `RT` §8 item 4]. |
| T-PLAY-70 | benchmark | Cases that nobody measured: 720p60 at N = 4; 720p30 at N = 16; speed 8 at N = 4, 1080p30. | No target; results recorded for the user. |
| T-PLAY-71 | unit | Open `write_error_short`; choose at frame numbers 79, 80 and 119. | The take plays to K = 120; camera 3 is `repaired` and not refused; rows 80 to 119 have no block; no dead camera (`deadFrom` null); at 80 and 119 the image is row 79 with "no frame", never "camera lost"; the take warnings hold `camera_file_short` and `take_error` [U2]. |
| T-PLAY-72 | component | Player on `write_error_short`: play from frame 70 to the end. | The other tiles play to the end; camera 3 holds the image of row 79 with "no frame" from frame 80 [U2]. |
| T-PLAY-73 | unit | 40 seeks to frames 1 to 40, one each 5 ms, with a test decoder of 30 ms ([ADR-1ACK](../decisions/entries/1ACK-corrections-and-choices-of-the-6a-player-code.md)). | The tile draws 3 or more images during the seeks (7.5: a finished decode of an older request is drawn when no newer image is on the tile); no older request after a newer one; the last image is frame 40. |
| T-PLAY-74 | unit | One block of `normal` that the decoder rejects; seek to the frames before, at and after it. | The tile keeps the last image with "damaged at frame 30" at frame 30 only; frame 31 shows with no mark; the camera is not refused ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-75 | unit | `openTake` with a `TakeFiles` whose read of a sidecar fails. | `openTake` rejects and closes the files ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-76 | unit | `header_uuid_dashes`. | The pair is in no take (SFF-889); the take is `incomplete` with `incomplete_take` (SFF-869) ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-77 | electron | A hard link in the media folder to a file outside; a hard link made after the open to a file of the snapshot. | The first is not in the entries; a read of the second gets 404 ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-78 | electron | Open a UNC path, a device path to a folder inside the recordings folder, and a relative path. | Each fails with "folder not allowed" ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-79 | electron | A GET with no `Range` of a sparse file of 512 MiB. | 200 with all bytes; the main process grows by less than 200 MB ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-80 | component | Host view on `counts_refused`. | The loading message goes away ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-81 | unit | The route with a bridge double that refuses the folder, and with an old folder. | `not_allowed` for the first (`chooseTakePlayer` still gives `video`); `video` for the second, and the files close ([ADR-5FBS](../decisions/entries/5FBS-fixes-of-the-6a-code-review.md)). |
| T-PLAY-82 | unit | Copies of `dead_short` whose camera 3 has: row 100 with one empty byte field; row 100 with empty byte fields and no flag `missing`; row 78 with empty byte fields and no block, so that row 79 has byte fields after it. Also a copy whose camera 3 has no block. | The first three: camera 3 is `invalid` with `bad_metadata` (SFF-759; skellyspecs ADR-76NN item 10). No block: camera 3 is `repaired` and not refused, 120 rows, `deadFrom` 0, K = 120, the mark "camera lost at frame 0" (SFF-754) ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)). |
| T-PLAY-83 | unit | `normal` with a capture info `<rec>_info.json` whose members give camera 0 `os_index` 0 and `os_name` "USB Camera"; camera 1 `os_name` null; camera 2 no member; camera 3 `os_index` "3" (a string). A copy whose cameras 2 and 3 get `os_index` 7, `os_name` "Same Cam"; a copy whose camera 1 gets `os_name` "  " and camera 2 `os_index` −1. ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md)) | Camera 0: `Camera 0 · USB Camera` in the state and `Cam 0 · USB Camera` in the tile label [U Q1368]; each other camera of the first take: its `camera_label`; the copy: cameras 2 and 3 both `Camera 7 · Same Cam` in the state, no added text, no `duplicate_label`; the second copy: cameras 1 and 2 `camera_label`; the camera order, the take warnings and K equal those of the take with no capture info; no `error` event (8.4). |
| T-PLAY-84 | unit | `normal` with a usable capture info, then copies: the capture info missing; not JSON; another `take_uuid`; `skellyspecs` another value; `camera_configs` not an object; a read of the file that fails; `recording_name` of the manifest with a `/`, and with a `\`; no manifest. A spy records the path and the limit of each whole read. ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md)) | The usable file: the labels of the capture info, read once with the limit 16 MiB; each copy: `camera_label` on each camera, no `error` event, the take warnings of the take with no capture info, and the take opens; with the capture info missing, with the `/`, with the `\` and with no manifest, no read of a capture info (5.8, 8.4). |
| T-PLAY-85 | electron | Record a dialog pick of a folder outside the test `recordingsFolder`; open it and a folder below it in the first window; reload that window and open it again; open it in a second window; open it through a link outside every allowed folder that points to it. ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md)) | Each open gives a token; the pick adds or changes no file below the temporary folder of the test outside the user data folder, and no file there holds the path of the pick (5.3). |
| T-PLAY-86 | electron | Record a dialog pick of a folder P outside the test `recordingsFolder` and open it; replace P by a link to a folder S outside every allowed folder; open P, S and a folder below S; make a real folder P again with a link inside it to S, and open that link. ([ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md)) | The first open gives a token; after the swap P, S and the folder below S are refused with "folder not allowed"; the link inside P to S is refused (5.3). |
| T-PLAY-87 | unit | The list and the file of 5.10 in `main/recent-folders.ts`: picks of A, B, A again; 6 picks; a pick with another case; a relative and a UNC pick; the text of a list and of an empty list; the read of: no file, a folder in place of the file, a FIFO in its place (not on Windows), a file larger than 1 MiB, not JSON, an array, `version` 2 and "1", `folders` not an array, items that are not strings, empty, too long, with a NUL, relative, UNC, device, repeated, and 7 valid items. | [A], [B, A], [A, B]; 5 entries, the first pick dropped; another case is the same entry on Windows only; the relative and the UNC pick add no entry; the text is `{"version": 1, "folders": [...]}` with a 2-space indent and a final LF, and it reads back the same list; each wrong file gives an empty list; each wrong item is left out; the first 5 of the 7 stay. |
| T-PLAY-88 | unit | The check at the click (5.10) with real folders: a listed folder; a path that is no entry; the listed path in another case; the folder deleted; the folder replaced by a link (a junction on Windows) to another folder; a file in its place; an entry that is the path of a link to a real folder; on Windows, an entry in the 8.3 short form of a real folder (with a temporary folder by its native real path). | The listed folder passes with the stored path; the path that is no entry is "not listed"; another case passes on Windows only; each other case is "gone". |
| T-PLAY-89 | electron | Record picks of the player dialog of A (on Windows by its path in upper case) and B, and `played` for each; a pick of C with no `played`; a pick of D with no `recent` and `played(D)`; a pick of E and `played(E, false)`, then `played(E)`; then a restart; restart; open A; `openRecent` of a folder that is no entry, of A, of B after B is replaced by a link to a folder S, and of A after its delete; `clearRecent`; `dialogFolder()` of the handler after the picks and after the clear (with the recordings folder made); a hand-edited `recent-take-folders.json` and a `picked-take-folders.json` before a restart. | C is readable before the restart, never listed, and refused after it; each `played` of D and E returns false and lists nothing; after the restart A is refused until `openRecent(A)`, which returns A and moves it to the top; the list and the file hold the native real paths (`fs.realpathSync.native`), in that order; the folder that is no entry fails with "folder not allowed" and changes nothing; B and A fail with "folder gone" and leave the list and the file; B and S stay refused; `clearRecent` leaves `folders` empty; `dialogFolder()` is B after the picks and the recordings folder after the clear; the hand-edited file gives its first 5 valid items; the path of `picked-take-folders.json` is refused and not listed, and that file keeps its bytes (5.10, ADR-8J08). |
| T-PLAY-90 | unit | The store of 5.10 on a temporary file: picks of A and B; a click on A; a click on a path that is no entry; a click on B after its delete; a clear. Then a click on A with a clear while its check runs. | The click returns A, gives A to the pick once and moves it to the top, and the file follows; the path that is no entry fails with "folder not allowed"; B fails with "folder gone" and leaves the list and the file; the clear leaves `folders` empty. The click during the clear fails with "folder not allowed", makes no pick, and the list and the file stay empty. |
| T-PLAY-91 | unit | `dialogFolder` with a list; with an empty list and no recordings folder, a file in its place, and a recordings folder. | The top entry; the home folder twice; the recordings folder. |
| T-PLAY-92 | unit | `trimFolder` and `folderNameOf` of `take-route.ts` on `D:\`, `/`, a Windows path and a POSIX path with trailing separators. | A root stays a root and is its own name; the trailing separators go; the name is the last part. |
| T-PLAY-93 | unit | The check at the click with a drive that is not connected: on Windows an entry on a drive letter with no drive; the mount-folder rule of Linux and macOS on paths below `/Volumes`, `/mnt`, `/media`, `/media/<name>` and `/run/media/<name>` and on other paths; the store with such an entry, and with a missing folder on a connected drive. | The entry on the drive with no drive is "drive not connected"; the rule names each mount folder and no other path; the store keeps that entry and does not write the file (a compact file text stays as it is, and no `.tmp` file shows), and fails with "drive not connected"; the missing folder on a connected drive is "folder gone" and leaves the list. |
| T-PLAY-94 | unit | The store with pending picks: a pick of A, `played(A)` twice; a pick of B, `played` of a path that is no pending pick, then `played(B)`; a pick of A again and `played(A)`. Picks by a link (a junction on Windows) to a real folder: `played` by the link path, and for a second pick by the real path. A pick and `played(folder, false)`, then `played`; a pick, "Clear list", then `played`. | A is listed only after the first `played`, which returns true; the second returns false; B is not listed until `played(B)`; the other `played` returns false and changes nothing; the repeat pick of A moves it to the top. Both link picks are saved by their real paths. After `played(folder, false)` and after the clear, `played` returns false and nothing is saved. |
| T-PLAY-95 | unit | The check with injected errors (a test double of `realpath` and `stat`): `realpath` fails with `ENOENT` and with `ENOTDIR` and `stat` fails with the same code on the folder; `realpath` fails with `EACCES`, `EPERM`, `EBUSY` and an unknown code while each `stat` reads; `realpath` fails with `ENOENT` while each `stat` reads, the folder included; `stat` fails with `EACCES` on the parent folder during the walk; `realpath` passes and `stat` of the folder fails with `EBUSY`, and with `ENOENT`; on Windows `stat` of the drive root fails with `ENOENT`, `ENOTDIR`, `UNKNOWN`, `EIO`, `EPERM`, `EACCES` and `EBUSY`; the store with an entry whose check fails with `EACCES`, and with `ENOENT` while each `stat` reads. | The two missing cases give "gone"; `EACCES`, `EPERM`, `EBUSY`, the unknown code and the `ENOENT` with each `stat` reading give "cannot open"; the parent `EACCES` gives "cannot open", not "gone" or "offline"; the `stat` `EBUSY` gives "cannot open" and the `stat` `ENOENT` (deleted during the check) "gone"; the root `ENOENT` and `ENOTDIR` give "offline", each other root code "drive cannot be read" (not "cannot open"); the store keeps the entry, writes nothing and fails with "folder cannot be opened" in both cases; on Windows the store with an entry whose drive root fails with `UNKNOWN` keeps it, writes nothing and fails with "drive cannot be read". |
| T-PLAY-96 | unit | Windows: a listed folder with an `icacls` deny of full access for the user, removed in a `finally`; the store opens it, then again after the deny is removed. | The check gives "cannot open"; the store keeps the entry, writes nothing and fails with "folder cannot be opened"; after the removal the open passes. Skipped, with the reason, when `icacls` cannot set the deny. |
| T-PLAY-98 | component | Host view (`host.spec.ts` set-up) with a take of 2 cameras whose `nominal_rate` is `25033/1000` (the player state holds 25.033), then a take of 2 cameras at `30/1`. | The frame counter reads "Rec: 25.03 fps", then "Rec: 30 fps" (8.4) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). 30000/1001 reads 29.97 with 3 and with 2 decimals, so it cannot test the rounding ([ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md) item 13). |
| T-PLAY-97 | unit | `recentOpenMessage` of `take-route.ts` with the errors "folder gone", "drive not connected", "folder cannot be opened", "drive cannot be read", "folder not allowed" and another error, each as the text of an IPC error. | The keys `recentFolderGone`, `recentDriveNotConnected`, `recentFolderCannotOpen` and `recentDriveUnreadable` with their English texts, the entry kept for the second to the fourth; no message for the last two. |
| T-PLAY-99 | - | Retired: no code knows the old name (10) [H606]. | - |
| T-PLAY-100 | - | Retired: no list entry has `open_error`, and `openRoute` is deleted (10) [H606]. | - |
| T-PLAY-101 | unit | `Tile` on the canvas double with a `draw` that records its calls: an image of 256 × 128 with rotation 90 on a 640 × 320 canvas; an update with no new image; rotation 180 and 270; an image of 256 × 64 (a letterbox above and below); a tile with no image; a tile with no `draw`; a call after `close()`. | The calls are in this order: `drawImage`, `save`, `setTransform(1.25, 0, 0, 1.25, 240, 0)`, `rect(0, 0, 128, 256)`, `clip`, `beginPath`, the callback, `restore`, the text boxes. The info is `{width: 128, height: 256}`. The update with no new image calls the callback again; a tile with no image does not call it; a tile with no `draw` makes no `save`, `rect`, `clip` or `restore` call; rotation 180 gives `setTransform(2.5, 0, 0, 2.5, 0, 0)`, 270 the transform of 90, the 256 × 64 image `setTransform(2.5, 0, 0, 2.5, 0, 80)`; after `close()` no call (8.3). |
| T-PLAY-102 | unit | `Tile` with a decode double that the test resolves: update A, then update B before A decodes; a JPEG that does not decode; an update with no new image and other `drawData`; a `blank` update; updates with `image` and `row`, with no new image and another label, and with `image` and no `row`. | `drawData` of A never reaches the callback; the failed decode and the update with no new image keep the data of B; after `blank` no call; `info.row` is the row of the image and `info.label` the newest label; with no row, both are null (8.3). |
| T-PLAY-103 | unit | `Tile` with `setOptions({draw})`, then `setOptions({draw: undefined})`; a `draw` that throws, in two draws; on a canvas double that keeps a state stack, three frames each of a `draw` that throws after its own `save()` and `clip()`, one that returns with a `save()` open, and one that does one `restore()` too many; a tile with a timing handle on a fake clock and a `draw` that moves the clock 3 ms. | `setOptions` calls the new callback at once and then no more; the throw gives one `console.error`, the text boxes still draw, and the update gives `'drawn'`; with the three bad hosts, no text box draws under a clip, the state box draws in each frame, and the stack depth is 0 after each frame; the `ui_draw` sample holds the 3 ms of the callback (8.3, `capture-timings.md` 7). |
| T-PLAY-104 | unit | `missing` with the tile double: a seek to each frame, then play to the end. | Each update with a JPEG has `row` = the camera-file row of that JPEG; each update with no new image has `row` = the row of the image that the tile keeps; a `blank` update has `row` null (7.3). |
| T-PLAY-105 | component | A tile with `devicePixelRatio` 2, a 320 × 320 CSS canvas, the barcode JPEG with rotation 90 and a `draw` of the page that fills the rectangles of its `drawData`; updates with a small rectangle, a rectangle larger than the image, a flagged frame (the mark box in the middle), two updates with no wait, a resize, and a `draw` that throws, one that throws after its own `save()` and `clip()`, and one that returns with a `save()` open. | The small rectangle lands on the canvas point of the same image point (`canvasPoint` of the fixtures); the letterbox stays black; the mark text box is on top of the overlay; the data of the superseded update is never seen; the flagged frame and the resize draw the data of the kept image; with each bad `draw`, the image and the state text box in the letterbox draw in that frame and in the next frames, and a next frame with no state clears the letterbox; then the callback draws again (8.3). |
| T-PLAY-106 | benchmark | 8 tiles of 512 × 256 CSS px fed with Chromium JPEGs of 1920 × 1080 at 30 and 60 fps for 60 s, one update in flight for each tile; with no callback, and with the FreeMoCap skeleton callback and its `drawData` for each frame (`tests/bench/freemocap/`). `freemocap-skeleton-draw.ts` names its source file and the freemocap commit a4636199. The 795 kB `synthetic-skeleton.json` is not in git: `synthetic-skeleton.ts` makes the same 300 frames with the same random generator and seed [[ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md) item 9]. | The `TaskDuration` share of the page at most 0.5 with the callback (the limit of B-3, [ADR-0ZKW](../decisions/entries/0ZKW-first-run-of-the-step-4b-preview-benchmarks.md)); the callback time (p50, p95, max, share), `ui_draw`, `ui_jpeg_decode` and the drawn ratio recorded (11.3). |
| T-PLAY-107 | electron | `packages/player/tests/browser/no-network.spec.ts`, the page `harness`. (A) A fetch of the page to `http://localhost:53117/health`; then an `XMLHttpRequest` to port 53117 of `localhost`, `127.0.0.1` and `[::1]`, and to `http://no-server.invalid/health`; then `allowServerPort` with 53117. (B) An `XMLHttpRequest` to port 53117 that the test does not take. No listener on port 53117. | (A) The fetch rejects with "no fake answer for GET http://localhost:53117/health"; each request gets no answer (status 0); the main process keeps the refused fetch and each blocked request; `allowServerPort` refuses 53117. (B) The close of the app fails the test (an expected failure) (12.1). |
| T-PLAY-108 | electron | The page `harness`: a WebSocket to `ws://localhost:53117/skellycam/websocket/connect` and to `ws://127.0.0.1:53117/skellycam/websocket/connect`. No listener on port 53117. | Each WebSocket gets `error`, then `close`, and never `open`; the main process keeps each one as blocked (12.1). |
| T-PLAY-109 | unit | `src/components/playback/tests/unit/tile-grid.test.ts`: the pure functions of `src/components/playback/tile-grid.ts`, which the live view, `CanvasTakePlayer` and `SyncedVideoPlayer` use ([ADR-B07E](../decisions/entries/B07E-choices-of-the-ui-store-lane-part-1.md)). Auto tiling of 0, 1 and 4 tiles in some sizes; manual columns 3, 9 and 0 of 5 tiles; the first layout; a drop onto a tile, into free space and outside the grid; the row height. | Auto tiling gives the column count with the largest tile area and no tile under 80 × 60 pixels, else one column (F1). Manual columns are clamped to 1 to n. A drop onto a tile swaps the two tiles; another drop moves the tile and keeps it inside the 12 columns and the rows (F2). The row height fills the height, at least 30 pixels. |
| T-PLAY-125 | unit | `Tile` with `onDrawn` and a decode double that the test resolves: update A, then update B before A decodes; a JPEG that does not decode; an update with a mark; a `blank` update; an update with only a rate text; an update with `jpeg` and `image`; then an update after `close()`. | `onDrawn` gets B, the JPEG that does not decode, the mark, the blank and the update with `image`, each one time, after `update()` resolves `'drawn'`; not A (superseded), not the update with only a rate text, not the update after `close()`; the return values of `update()` do not change ([`shared-packages.md`](shared-packages.md) 5.2). |

### 12.4 Decisions and reader rules to tests

| Decision or rule | Tests |
|---|---|
| Y1 | No test for the step order. Video only: T-PLAY-06 (no audio read). |
| Y2, L8 | T-PLAY-39, T-PLAY-64 (one suite, two implementations); T-PLAY-55 to T-PLAY-60, T-PLAY-63, T-PLAY-65, T-PLAY-69 |
| Y3, L6 | T-PLAY-40 to T-PLAY-45 |
| Y4, M8, M9 | T-PLAY-17 to T-PLAY-21, T-PLAY-46, T-PLAY-47 |
| Y5 | T-PLAY-22 to T-PLAY-24, T-PLAY-48 |
| Y6 | T-PKG-1 and T-PKG-4 ([`shared-packages.md`](shared-packages.md) 6); T-PLAY-40 uses the tile in a page with no host code |
| Y7 | T-PLAY-01 (the builder); the parity of 12.5 and the CI of 12.6 |
| M1, M2, M3 | T-PLAY-01, T-PLAY-17, T-PLAY-20, T-PLAY-26, T-PLAY-46 |
| M4, M6 | T-PLAY-42 (inserted DHT) |
| M5 | T-PLAY-21 |
| U1 | T-PLAY-62, T-PLAY-85, T-PLAY-89 |
| U2 | T-PLAY-71, T-PLAY-72 |
| M7 | T-PLAY-20 (T_0) |
| M10 | No test here: it is a rule of the shared Python reader. |
| L1 | T-PLAY-53 |
| L2 | No test: the scope of the reader (6.13). |
| L3 | T-PLAY-11, T-PLAY-54, T-PLAY-58 |
| L4 | T-PLAY-31, T-PLAY-44, T-PLAY-50, T-PLAY-51 |
| L5 | T-PLAY-51 (today's `PlaybackControls` as it is); no test changes the player of today. |
| L7 | T-PLAY-62, T-PLAY-85, T-PLAY-86 |
| E1 | T-PLAY-25, T-PLAY-40, T-PLAY-49, T-PLAY-66 |
| E2 | T-PLAY-53 (an old folder opens in today's player) |
| E3 | No test: the reader is in the module (T-PKG-1). |
| E4, SFF-783 | T-PLAY-29, T-PLAY-34, T-PLAY-49 |
| E5, SFF-751 | T-PLAY-08, T-PLAY-41 |
| E6 | T-PLAY-37, T-PLAY-44 |
| The label of 8.4 (Q11 of ADR-VYS7, Q919), SFF-803 | T-PLAY-83, T-PLAY-84 |
| The draw callback of a host (rule 1 of ADR-7HA2, ADR-ASB7) | T-PLAY-101 to T-PLAY-106 |
| No request outside the harness (12.1, ADR-8HHG) | T-PLAY-107, T-PLAY-108 |
| The recently opened folders of 5.10 (ADR-8J08, ADR-MA1J, ADR-Y6HZ) | T-PLAY-62, T-PLAY-87 to T-PLAY-97 |
| E7, SFF-706 | T-PLAY-10 |
| E8, SFF-781 | T-PLAY-14, T-PLAY-15, T-PLAY-20 |
| E9 | Replaced by M1 to M5; tests as M1 to M5 |
| SFF-701, SFF-703, SFF-742, SFF-748, SFF-750, SFF-753, SFF-772 | T-PLAY-08 |
| SFF-708, SFF-709, SFF-891 | T-PLAY-09 |
| SFF-721 | T-PLAY-57 (a file in another subfolder is not served) |
| SFF-730 | T-PLAY-02, T-PLAY-05 |
| SFF-731, SFF-867 | T-PLAY-03, T-PLAY-04 |
| SFF-733 | T-PLAY-27 |
| SFF-738 | T-PLAY-42, T-PLAY-43 |
| SFF-739, SFF-757 | T-PLAY-25, T-PLAY-27 |
| SFF-740 | T-PLAY-21, T-PLAY-23, T-PLAY-24, T-PLAY-26 |
| SFF-744, SFF-746 | T-PLAY-11, T-PLAY-12, T-PLAY-13 |
| SFF-747, SFF-795, SFF-798, SFF-886 | T-PLAY-13, T-PLAY-15 |
| SFF-754 | T-PLAY-11, T-PLAY-22, T-PLAY-82 |
| SFF-756, SFF-887 (file warnings) | T-PLAY-09, T-PLAY-15 |
| SFF-759, SFF-794 | T-PLAY-21, T-PLAY-27, T-PLAY-82 |
| SFF-777, SFF-780 | T-PLAY-14 |
| SFF-782 | T-PLAY-16, T-PLAY-29 |
| SFF-790 | T-PLAY-07 |
| SFF-791 | T-PLAY-12, T-PLAY-23 |
| SFF-799 | T-PLAY-61 |
| SFF-863 | T-PLAY-15 |
| SFF-864, SFF-865 | T-PLAY-06, T-PLAY-28 |
| SFF-866 | T-PLAY-07 |
| SFF-868 | No test: 6a reads no folder file, so it does not compute `<rec>` (6.3). |
| SFF-869, SFF-870, SFF-871 | T-PLAY-05, T-PLAY-36 |
| SFF-729, SFF-872, SFF-883, SFF-885, SFF-892 (the full result) | No test in 6a: the player does not compute them (6.13, L2). The player never reads `summary` (6.2). |
| SFF-890 | T-PLAY-02 |
| F1 to F21 | T-PLAY-31, T-PLAY-37, T-PLAY-44, T-PLAY-50 to T-PLAY-53, T-PLAY-109 (F1, F2) |

Counts: 65 unit, 19 component, 18 electron, 7 benchmark: 109 tests.

### 12.5 Parity of the systems [Y7]

- Each unit, component and electron test runs on Windows, Linux and macOS [Y7].
- T-PLAY-57: the outside link is a junction to a folder on Windows, because a file link on Windows
  needs a privilege; it is a file link on Linux and macOS [agent 38] [NV: that `lstat` of Node reports
  a junction as a link on the runner].
- T-PLAY-58: the rename and the delete run on each system. The review measured them on Windows only
  [M review].
- T-PLAY-60: the test sets the sparse flag with `fsutil sparse setflag` on Windows; Linux and macOS
  make sparse files by a seek past the end.
- The benchmarks run on the Windows test machine. Their runs on Linux and macOS are owed (M-PLAY-3).
- Electron needs a display on Linux. The Linux job runs the component and electron tests under
  `xvfb-run`.

### 12.6 CI [agent 35]

A new workflow `.github/workflows/player.yml`, on the pattern of `.github/workflows/capture.yml` and
`.github/workflows/ring-arm64.yml`:

- Trigger: each push to the product branch `dom/native-jpeg` that changes
  `skellycam-ui/packages/**`, `skellycam-ui/src/components/playback/**`, `skellycam-ui/electron/**`,
  `skellycam-ui/package.json`, `skellycam-ui/package-lock.json`, `skellycam-ui/tsconfig.json`,
  `specs/player.md` or the workflow; and by hand
  ([ADR-S1DJ](../decisions/entries/S1DJ-decisions-of-the-user-on-the-ci-lane.md), Q915; the name:
  [ADR-V7TV](../decisions/entries/V7TV-decisions-of-the-user-on-the-name-of-the-product-branch.md),
  [ADR-Q36X](../decisions/entries/Q36X-choices-of-the-rename-to-dom-native-jpeg.md)), with the
  trigger paths and the uv steps of [`preview-4b.md` 7.8](preview-4b.md#78-counts-and-ci-agent-12). On a push to
  `dom/native-jpeg`, `player-macos` runs only by hand, as the macOS jobs of `capture.yml` and `recorder.yml`
  ([ADR-C47T](../decisions/entries/C47T-choices-of-the-ci-lane.md), Q952 of
  [ADR-318R](../decisions/entries/318R-decisions-of-the-user-on-q942-to-q955.md)).
  The push trigger also holds the product paths `skellycam/__init__.py`, `skellycam/api/**`,
  `skellycam/core/**`, `skellycam/utilities/**`, `pyproject.toml` and `uv.lock`, because the browser suite starts
  the product server ([ADR-SE6K](../decisions/entries/SE6K-when-to-run-table-in-agents-md.md)).
  Each pull request into `main`, `development` or `dom/native-jpeg` runs the workflow with no path filter, so that
  the check `Player gate` always reports. A pull request into `dom/native-jpeg` (the quick tier) does not run
  `player-macos` [ADR-FM2D](../decisions/entries/FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md).
- `permissions: contents: read`; a concurrency group for each ref with `cancel-in-progress`.
- The same pinned actions as the existing workflows: `actions/checkout` at
  `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1); `actions/setup-node` at
  `949feb2413d6458794dcd2491c4babbbce0c15c1` (v7.1.0) with Node `26.13.1`, as
  `build-installers-pyinstaller.yml` [NV: no test ran on Node 26.13.1].
- Steps in `skellycam-ui/`: `npm ci`, `npm run test:player:unit`, `npm run test:cameras`,
  `npm run test:recording-shutdown` [ADR-FM2D](../decisions/entries/FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md), `npm run test:player:browser`.
- The last job, `Player gate`, runs always. It needs the three player jobs and fails unless each of them has the
  result `success`, or `skipped` for `player-macos`. It also fails when the conclusion of a job of the run attempt
  from the API is not `success` or `skipped`, and it logs each result [ADR-CCQ2](../decisions/entries/CCQ2-the-ci-gates-list-the-good-results.md). A skipped macOS job does not fail it. A branch rule requires this one check [ADR-FM2D](../decisions/entries/FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md).
- Job `player-windows` on `windows-2025`; job `player-linux` on `ubuntu-24.04`, with the `xvfb` of the runner
  image: a step prints its version and checks `xvfb-run`; the image label is the pin, because an apt pin goes
  away at the next update of the archive (5FBS 11 of [ADR-4D94](../decisions/entries/4D94-step-6a-choices-of-the-canvas-player.md)); job `player-macos` on `macos-15`, with its own concurrency group and a
  time limit of 40 minutes, as the macOS job of `capture.yml`.
- In each job the test steps run only when `npm ci` passed (5FBS 11).
- The browser suite runs with one worker in `player-linux` [U Q1501] and in `player-macos` [U Q1658], and with two
  workers in `player-windows`. All workers of the Linux job share one virtual display. A window of one test can then
  end the hover of another test. The one worker on macOS changes how CI runs the tests, not a limit
  [ADR-KK62](../decisions/entries/KK62-choices-of-the-macos-fake-delivery-lane.md).
- The workflow does not run the benchmarks.

## 13. Format changes that the player contributes

The one merged list of format changes is section 13 of `specs/recorder.md` (the F-list). It also
holds the rules of M1 to M10. This spec does not repeat that list and does not edit skellyspecs.
The player contributed three items to it [agent 39]. Since commit c1028ef, the format holds them: item
1 is F-8 and item 3 is F-10 in SFF-783, and item 2 is F-9 in SFF-759 (skellyspecs ADR-6AT7)
([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)). The text of the format applies. The items as the player proposed them:

1. **Equal player times** (addition to SFF-783): when two or more frames of a camera have the same
   player time, the last frame at or before t is the one with the highest position.
2. **The order of the SFF-759 check in a player**: a player MAY show the frames of a finished or
   repaired camera file before it has counted the blocks of the file. It then checks, for each frame
   that it reads, that the block of the frame is the next block after the block of the previous row
   with byte fields (SFF-739), and, at the open, that no block follows the last block that a row
   points at. When a check fails, the player stops showing images of that camera file and reports the
   file as `invalid` with `bad_metadata`. The reader result of SFF-885 does not use this order.
3. **A `missing` row in a player**: a player never shows the placeholder of a `missing` row as a
   picture. It holds the last real image of the camera and shows a "no frame" mark [M9].

Revision 1 of this spec proposed four more texts (a separate no-image flag, a lost-camera flag, a codec
check, and checks of the `frame` value, the time order and the column line). M1 to M10 replace the
first two. The other two are dropped, because they made this reader stricter than the other readers.
Section 14.2 lists the cases that the format still leaves open.

## 14. Measurements, open points, weak points, open work

### 14.1 Measurements owed

| ID | Measurement | Test |
|---|---|---|
| M-PLAY-1 | The targets of 11.3 on Electron 45.3.4 | T-PLAY-65 to T-PLAY-69 |
| M-PLAY-2 | Playback cost on the cameras' own JPEG bytes, on a take of recorder step 5a that the user gives | T-PLAY-66 with that take |
| M-PLAY-3 | The benchmarks on Linux and macOS (the machines of phase 0) | T-PLAY-65 to T-PLAY-70 |
| M-PLAY-4 | 720p60 at N = 4 and 720p30 at N = 16 | T-PLAY-70 |
| M-PLAY-5 | Main-process latency while the handler serves | T-PLAY-69 |
| M-PLAY-6 | The tile at 8 cameras × 60 fps (step 4b, for the preview) | in step 4b [L6] |
| M-PLAY-7 | Speed 8 | T-PLAY-70 |
| M-PLAY-8 | Real clock alignment across cameras in a take of step 5a | a take of the user |

### 14.2 Open points

1. **The F-list of the recorder spec** is in the format since commit c1028ef (skellyspecs
   ADR-6AT7). This spec follows the format text: the bit 4 of `missing` and `missing=` before the last
   key of `# end` (F-1), the short file (F-2), and the `detail` forms of `camera_dead` and
   `camera_file_short` (F-5). The user accepted the details of skellyspecs ADR-76NN ([ADR-3B97](../decisions/entries/3B97-format-sync-to-the-format-commit-with-f1-to-f10.md)).
2. **Cases that the format leaves open**: a missing column that a reader needs; a `frame` value that
   is not the position; a player time that decreases; a camera file whose track is not `V_MJPEG`.
   None of the four is in the merged list F-1 to F-10 of the recorder spec. They stay open. The
   player does not refuse a file for the last three (6.5, 6.6, 6.8). For the first, it cannot read the
   file. The three items that the player gives (section 13) are in that list as F-8, F-9 and F-10.
3. The Chromium version of Electron 45.3.4: `process.versions` gives Chrome 156.0.8078.100 and Node
   24.22.3 (read on the Windows test machine, 2026-11-20). The timing on 45.3.4 is still [NV].
4. A page from `http://` (Vite dev server) that reads the custom scheme was not tested [M `RT` §4].
5. Node 26.13.1 [NV].
6. That no other page can learn a token (5.4) [NV].
7. The golden folders of skellyspecs: G1 to G16 and G18 exist, each case with a `.player.json`
   result (`../skellyspecs/recording-files/golden/README.md`). The conformance run against them comes with 6c
   [L2]. G18 holds `missing` rows, placeholders, short files and a camera file with no block (the case
   `no_block`). G1 to G16 hold no placeholder.

### 14.3 Weak points

- SFF-759 is checked late for a block in the middle of a file (6.9). A user can see images of a file
  that the reader later refuses.
- One bad CSV row in one camera ends the take for all cameras at that row [SFF-746, SFF-754].
- Each file has its own time base [SFF-781, E8]. In one take, one camera can use fitted times and
  another arrival times. A fitted time is not corrected for latency, so the tiles can differ by the
  arrival delay.
- The mark comes from k* and the image from t (7.3). With different camera times, the mark can change
  one display refresh before or after the image.
- With no manifest, damaged frames at the end of a file look like a dead camera (7.3).
- A corrupted JPEG payload decodes with no error, with grey pixels [M review]. The player cannot find
  it (5.7).
- A request to the scheme does not name its window; the token is the only key (5.4).
- A recordings folder that the user set in the settings and never picked in the dialog, outside the
  default folder, is refused until the user picks it, in each run of the app (5.3).
- All timing evidence is from one Windows machine with an NVIDIA GPU, at 1080p30 and 720p, with JPEG
  re-encodes (11.2).
- The decode runs on the page main thread. A busy page can delay the draws (step 4b measures it).
- Pause moves t back to T_k* [L4]. A camera whose image at t was row k* + 1 then shows row k* again.

### 14.4 Open work for `decisions/open-work.md` [Y2]

- **Option B for the take files (not part of 6a).** Review how the Python server can serve the take
  files with a performance on par with the Electron handler: threads, process splits, no request
  logging on the route, no folder listing per request, `Cache-Control: no-store`, and the expose
  header [Y2, M `RT` §5, §6]. The measured gap: the bare FastAPI route was 4 % short and 25 % short
  behind the logging middleware, at 16 × 60 fps × 150 kB.

### 14.5 Not built

- **The tile draw callback** ([ADR-ASB7](../decisions/entries/ASB7-choices-of-the-tile-draw-callback-lane.md)):
  T-PLAY-106 ran one time on 2026-12-08 (callback p95 0.2 ms, 8 tiles at 1080p; not a quiet machine); its numbers
  are in no tracked file. Open: item 6 of ADR-ASB7 ([`capture-timings.md`](capture-timings.md) 7) and
  `rotationCwDeg` (8.3).

## 15. Contradictions and review faults

### 15.1 Contradictions found

1. **The evidence against SFF-783 after the last frame.** `GF08` §3 suggests a hold limit and a stale
   flag. SFF-783 holds the last frame with no limit. With M1, no camera ends early. The spec follows
   SFF-783 and Y4.
2. **The versions.** The evidence measured Electron 35.7.5 and 45.2.3. The pin is 45.3.4 (11.1).
3. **SFF-892 against 6a.** A JavaScript reader gives the scope `player` result in full. L2 defers it
   to 6c.
4. **SFF-759 against a fast open.** A count of the blocks at the open needs one read for each block.
   Section 13, item 2.
5. **`RT` §6 against Y2 and L7.** `RT` maps a URL to the allowed recording roots. Y2 limits the
   handler to the opened take folder, and L7 limits the folders that open. The spec follows Y2 and L7.
6. **`PLAN` §5 and the live view of today against Y3 and L6.** They decode with `createImageBitmap` on
   a worker. Y3 and L6 put `ImageDecoder` in the one tile on the main thread.
7. **F6 of today against the new rule.** Today all tiles show the time of camera 0, or an estimate.
   The new tiles show the player time of their own image [SFF-783, L4].
8. **The evidence harness against this spec.** The harness decoded on the page and read through a
   local HTTP server; the transport test used `protocol.handle` with no decode. No run combined the
   two (M-PLAY-1).
9. **M8 against the time rule.** A dead camera's rows have no time, so a choice by time alone would
   show its last image with no mark. The mark comes from k* (7.3).
10. **The recorder spec against the backend route.** The recorder spec says that the UI shows the mark
    `needs_new_player` and plays nothing [recorder spec 10, item 13]. L1 opens such a take in the new
    player; the UI routes by the folder before any backend video call, and the mark is information
    only (10).

The cross-check against the recorder spec on 2026-11-20 also gave: `missing` is bit 4; the live and
short MKV forms of FFmpeg (unknown-size Segment, known-size Clusters with a CRC-32 child); T_k that
never goes down; the dead-camera rules for a manifest in the state `recording` and for the `detail`
form; `camera_dead` in `dead_short`; T-PLAY-35 with `main/` loaded in Electron; the write-error short
file (U2, T-PLAY-71, T-PLAY-72); the exact flat-block encoder (12.2.1). No item was rejected.

### 15.2 Faults of the independent review and what this revision did

| Fault | Change |
|---|---|
| B1: a `missing` row can have no time | T_k from the cameras with a time; the image from real rows; the mark from row k*; a dead camera's file is not refused (6.7, 6.8, 7.2, 7.3). |
| B2: Windows unlink and rename behaviour | `readWhole` opens, reads and closes; handles only for camera files; no claim of 404 for a deleted file with an open handle; T-PLAY-54 and T-PLAY-58 changed (5.5, 5.7). |
| B3: Chromium normalises the URL and lowercases the host | T-PLAY-57 tests only that no request leaves the folder; the token is lower-case hexadecimal (5.2, 5.5). |
| B4: interface imports under type stripping | `import type` and `verbatimModuleSyntax` (4.2, T-PLAY-35). |
| S5 | `electronTakeFiles` is exported from `index.ts` (4.1). |
| S6 | No claim that a decode failure finds damage; "damaged at frame N" from the timing file (5.7, 6.6, 8.1). |
| S7 | Only bytes below the snapshot size (5.6, T-PLAY-55). |
| S8 | Tokens tied to the window (5.4, T-PLAY-63). |
| S9 | k* is state after a step or a frame seek (7.2, T-PLAY-30). |
| S10 | A take-level "unfinished" mark when the manifest says `recording` (6.11, T-PLAY-48). |
| S11 | One shared suite on both `TakeFiles` implementations; T-PLAY-49 goes through the handler (5.1, T-PLAY-39, T-PLAY-64). |
| S12 | The fixture encoder uses the Annex K tables (12.2). |
| Minor items | F20, F15, the F6 tooltip, the default time format, the counts of T-PLAY-22 from the `unfinished` fixture, floor division for a negative d, `stat` with `bigint`, the pull request trigger, Node 26.13.1 marked [NV]. |
| Over-design | One tile binding (`attachTile` with a `Tile`); no React in the module; only GET and `bytes=a-b`; no `seekTime`; the old choice 32 replaced by L5. |

No fault was rejected.

## 16. Choices of the agent

Each item fills a gap that the decisions, the format spec and the evidence do not fix. The body marks
each one [agent n].

1. The folder `skellycam-ui/src/player/` and its layout (4.1). Since step 2 of
   [`shared-packages.md`](shared-packages.md), the folder is `skellycam-ui/packages/player/`.
2. The boundary rule and its scan; erasable TypeScript, `.ts` imports, `import type`,
   `allowImportingTsExtensions` and `verbatimModuleSyntax` (4.2).
3. The module holds the engine and the tile; the controls bar, the grid and the keys stay in the host;
   one tile binding `attachTile(cameraIndex, tile)` (4.3).
4. The names of the public interface, the state and the events (4.4).
5. The scheme `skellycam-take`, its privileges, the token of 32 lower-case hexadecimal characters, tied
   to the window that asked (5.2, 5.4).
6. The recordings folder computed with the backend rule; the picked folders in memory for the run of the
   app, with no list file in 6a (ADR-4D94; the one saved list is that of 5.10, ADR-8J08); "inside" by real path, without case on Windows
   (5.3).
7. The open: a scan of the root and the media folder only, regular files only, no links or junctions,
   an allow-list by exact relative path, identities by `stat` with `bigint`, no absolute path to the
   page (5.4, 5.5).
8. Handles only for camera files; each other read opens, reads and closes; an identity check at each
   open (5.5, 5.7).
9. The response table: GET with no range and `bytes=a-b` only, 416 for each other range form, 405 for
   other methods, the snapshot clamp, and the headers (5.6).
10. The page client accepts a 206 with the asked start, or a 200 with the exact length (5.6).
11. The manifest read limit of 16 MiB; no limit for a sidecar (5.8).
12. A snapshot of sizes at the open; no use of later bytes; no follow and no reload in 6a (5.7, 6.11).
13. With two or more takes in a folder: open the first in `take_uuid` order (6.4).
14. No read of audio files, folder files or `<rec>` in 6a (6.3, 6.4).
15. The cases that the format leaves open: a missing needed column gives `missing_metadata`; the
    `frame` value is ignored; a decreasing time is searched by its running maximum; a fit that does
    not hold each position is not used (6.5, 6.6, 6.8).
16. The head read in steps of 64 KiB and the tail read in steps of 1 MiB (6.9).
17. The SFF-759 check at each frame read, from the end of the previous block, and at the tail; a
    mismatch makes the file `invalid` from then on (6.9, 6.10).
18. Times parsed as `BigInt`, checked against 2^53, then kept as JavaScript numbers (6.8).
19. T_k = the largest player time at row k; T_(k-1) when no camera has one; the clock range; k* as
    state after a step or a frame seek, and not moving back during play (7.2).
20. The image from the real rows by time, the mark from row k*; the placeholder is never decoded
    (6.7, 7.3).
21. The dead camera without a manifest: the run of `missing` rows to the end; with a manifest and no
    `camera_dead`, a run at the end is damage (7.3).
22. Where the "unfinished" mark goes (on unfinished files, and on every tile when the manifest says
    `recording`); "damaged at frame N" shows from the open (6.6, 6.11).
23. The end of play and the loop on the clock (7.4).
24. The canvas size from its client size × `devicePixelRatio`; contain on black; the overlay in the
    canvas at a fixed CSS size; the canvas title for F6; the tile keeps the overlay text for tests
    (3.2, 8.2, 8.4).
25. The details of the tile interface: `update` with `jpeg` null, the promise result, one mark for each
    update with the order of the mark kinds (8.3).
26. The default texts and the places of the overlay parts; a camera state shows as its name (8.3,
    8.4).
27. The prefetch queue of min(8, max(2, ⌊64 / N⌋)) images; one range read in flight for each camera, up
    to 4 MiB; at a rate above 1, only the rows that the clock will choose (9).
28. Newest wins: one decode in flight and one pending target for each tile (7.5, 9.2).
29. The events and their rate (4.4).
30. "Rec: fps" from the nominal rate of the camera with the lowest `group_position`, rounded as SFF-728
    (8.4); the text shows at most 2 decimals (Q1057).
31. The new host view `CanvasTakePlayer.tsx` with its own grid and keys, and the route through
    `isTakeFolder` (10).
32. The fixture builder in TypeScript; temporary folders below the test recordings folder; the
    flat-block JPEG encoder with the Annex K tables and its options; the placeholders; the fixtures of
    12.2.
33. The benchmark JPEGs from the JPEG encoder of Chromium, about 190 kB at 1080p (12.2).
34. The runners, the harness and its two test hooks, the npm script names (12.1).
35. The workflow `player.yml`: triggers, jobs, runner labels, pins, `xvfb-run` on Linux, the macOS job
    rules (12.6).
36. The pass thresholds of the test table and the targets of 11.3; a missed benchmark target goes to
    the user and does not stop 6a by itself (2, 11.3).
37. A read error also sends an `error` event; a shortened file is a read error (5.7).
38. The link case of T-PLAY-57 on Windows is a junction (12.5).
39. The wording of the three items that the player contributes to the F-list (13).
40. Of the answers of 2026-11-26 (Q851): the capture info found by `<recording_name>_info.json` of the
    manifest, read with the limit of the manifest; each failure of that read falls back to `camera_label`
    with no error; `installTakeHandler` loses `pickedFoldersFile` (8.4, 5.3, 5.8). Accepted by Q919
    ([ADR-70J6](../decisions/entries/70J6-decisions-of-the-user-on-the-remaining-items-of-4pps.md) items 1 and 2).
    The details of the label and of the picks are in
    [ADR-WP77](../decisions/entries/WP77-choices-of-the-player-label-and-picked-folders-lane.md) (accepted by Q945).
41. The details of the recently opened folders of 5.10: which dialog adds an entry, a click as an open, the time of
    the entry, the file form and its read and write, a folder replaced by a link, "Clear list" and the picks of the
    run, the calls, the texts, the module and the tests. They are in
    [ADR-FHP6](../decisions/entries/FHP6-choices-of-the-recently-opened-take-folders-lane.md).
42. The details of Q1001 in 5.10: the error codes of each outcome, the walk with a parent folder that cannot be read,
    the Windows root, the message and `recentOpenMessage`, the tests. They are in [ADR-4DP0](../decisions/entries/4DP0-choices-of-the-recently-opened-errors-lane.md).

## 17. Questions for the user

None open. The user answered the four questions of revision 1 on 2026-11-19 with L1 to L4.

## 18. Decisions of the user

### 18.1 Y1 to Y7 (grilling of 2026-11-19, Q217 to Q226)

The user decided these on 2026-11-19
([ADR-J2BQ](../decisions/entries/J2BQ-phase-6-player-decisions-y1-to-y7.md)). They are binding. M1 to
M10 replace the "gap row with no image" reading of Y4.

- Y1 (Q217): The player has four steps, tests first: 6a the player for new takes, video only (the take
  reader for the manifest and the CSVs, the master clock, the canvas tiles, play, pause, step and
  scrub); 6b audio in the player (it needs step 5b of the recorder); 6c the switch between the new
  player and the old video-element path, and old takes; 6d the "upgrade recording" converter. Step 6a
  closes the playback gap that recorder step 5a opens, so the two can land together.
- Y2 (Q218): File access for the player: option A now. A handler in the Electron main process serves
  the bytes, limited to the opened take folder. It sits behind a small interface in the page, so a
  server path can be added later without a change of the player. The user also asked for a task for
  later (open work, not part of 6a): review how to implement option B (the Python server serves the
  files), including threading and process splitting, to get its performance on par with the Electron
  handler. Evidence: `research/skellycam_recording/recording_upgrade/results/range_transport/FINDINGS.md`
  on branch `dom/research` (Electron `protocol.handle`: 16 cameras x 60 fps x 150 kB with 0 dropped
  ticks; FastAPI fixed and bare 4 % short, 25 % short behind the logging middleware; `file://` gives
  200 with no `Content-Range`; concurrent ranges need `Cache-Control: no-store`).
- Y3 (Q219): The "JPEG to canvas" tile is built once, with `ImageDecoder`, and is used by the player
  now and by the live preview in phase 4 (which decodes with `createImageBitmap` today). One place for
  rotation and for the frame label.
- Y4 (Q220): A gap: when the frame at time t is a gap row, the tile keeps the last real image and
  marks it clearly as "no frame". For a dead camera the tile shows "camera lost at frame N" from that
  point to the end.
- Y5 (Q221): A take that was never finished: until the repair step (recorder 5c) exists, the player
  opens it read-only, plays the rows and frames that are complete, and shows an "unfinished" mark. No
  repair is offered yet.
- Y6 (Q222): The player is a self-contained TypeScript module inside the skellycam UI
  (`skellycam-ui`), in its own worktree and branch (`dom/player`, off `dom/native-jpeg`), with no
  dependency on the rest of that UI, so the freemocap session can take it into its own UI later.
- Y7 (Q223, final answer): The player's tests build their own small takes in the new format, from the
  format specification, with synthetic JPEGs. (The idea to convert the freemocap sample data was
  dropped by the user.) The tests run on Windows, Linux and macOS (the user requires parity across the
  three systems).

### 18.2 Missing frames M1 to M10 (2026-11-19)

The user decided these on 2026-11-19
([ADR-4HNY](../decisions/entries/4HNY-missing-frames-m1-to-m10-and-player-decisions-l1-to-l8.md)).
They replace the "row with no image" reading of R2, R3 and Y4.

- M1: A missing frame is stored as a black placeholder JPEG block on its row. Cases: a damaged frame,
  and a dead camera whose process still runs (the writer keeps writing placeholders to the end of the
  take). Every camera file then has exactly one block for each group frame, constant block times (no
  time jump), and equal block counts across cameras.
- M2: The placeholder has the same width, height and chroma layout (sampling factors) as that camera's
  own frames, taken from the SOF segment of that camera's first frame. It is made once for each camera
  file, with optimised Huffman tables (measured: 16.5 kB at 1080p 4:2:2, 1.8 GB for one hour at
  30 fps). A different layout breaks Blender; a different size breaks every tool when it is the first
  block.
- M3: The row of a placeholder has the flag `missing` (one new flag bit; the word "gap" keeps its
  format meaning of a jump in the source frame number). The end line of the timing file gets a
  `missing=` count (placed where SFF-745 allows a new key). The manifest says how many rows of each
  camera are placeholders. The row's byte offset and size point at the placeholder block. Which other
  row fields are empty (times, source frame number) is as recorder P-1 says: kept for a damaged frame
  that had them, empty for a dead camera. A row with no time has no player time.
- M4: The format rule "the stored bytes are the camera's bytes" gets two stated exceptions: the
  placeholder on a `missing` row (M1), and the inserted DHT table (M6).
- M5: One case stays short: when a camera process is killed or hangs, nothing can write its video
  file. That file ends early. The main process completes its files (timing rows with `missing`, no
  block) only after the process has ended, and the manifest says that the video file is shorter than
  the row count. Crash repair in step 5c may fill it later. This is the one exception to "one block for
  each row", and readers get the rule: a `missing` row whose byte fields are empty has no block.
- M6: The recorder stores the JPEG bytes with the DHT table that the ring inserted when the camera sent
  none (the ring flag `DHT_INSERTED` says which frames). The format rule changes to allow this one
  insertion.
- M7: A take starts at the first group frame; the first block of a file is never smaller than the
  camera's frames (M2 guarantees it).
- M8: A dead camera is also recorded in the manifest: warning `camera_dead` with `last_frame`. In the
  player, "camera lost at frame N": N is the first group frame with no image from that camera.
- M9: The player never shows the black placeholder as a picture. It shows the last real image with the
  "no frame" mark (Y4), from the `missing` flag. Other programs that ignore the flag see black.
- M10: skellycam's shared reader (`SequentialVideoReader`) needs no change for M1 (tested: 300 of 300
  frames). The interface notes for freemocap and skellytracker say: a placeholder row is black and is
  flagged `missing` in the timing file; "image i is group frame i" stays true, except for a file of a
  killed camera process (M5), which is shorter.

### 18.3 Player decisions L1 to L8 (2026-11-19)

The user decided these on 2026-11-19, after revision 1 of this spec and its review
([ADR-4HNY](../decisions/entries/4HNY-missing-frames-m1-to-m10-and-player-decisions-l1-to-l8.md)).

- L1: A take folder in the new format opens in the new player; every other folder opens in today's
  player. The rest of the switch is step 6c.
- L2: 6a builds only the reader parts the player needs. The full reader result and the conformance run
  come with 6c.
- L3: Three more tile marks: "camera file not readable: <reason>", "damaged at frame N", "read error".
  The other tiles keep playing. (A corrupted JPEG decodes with no error, so damage is found from the
  timing file, not from the decoder.)
- L4: The "may not be frame-perfect" warning is hidden in the new player. Each tile shows the time of
  its own frame. Pause moves to a whole frame, as today (the writer's "pause keeps t" is rejected).
- L5: No restructuring of today's player. The new player's view uses today's controls component as it
  is.
- L6: The shared tile runs on the page's main thread with ImageDecoder. Step 4b measures 8 cameras at
  60 fps; a worker only if the target is missed. The tile must also serve the live preview: a live
  source feeds it without the take reader; it shows a per-camera frame rate text, the camera state
  (eight states) and a flagged-frame mark that keeps the last image (a draw with no new image).
- L7: The file handler opens a folder only if it is inside the recordings folder or the user picked it
  in the system folder dialog.
- L8: Y2 stands: every file read of the player goes through one small interface; one shared check suite
  runs against both implementations (Node and Electron).

### 18.4 Answers U1 and U2 (2026-11-20)

The user gave these answers on 2026-11-20, relayed by the supervisor
([ADR-4HNY](../decisions/entries/4HNY-missing-frames-m1-to-m10-and-player-decisions-l1-to-l8.md)):

- U1: A folder that the user picked in the system folder dialog is remembered across restarts of the
  app. A page must not be able to add to the list without a dialog pick. For 6a, ADR-4D94 overturns the
  first sentence: the picks are kept for the run of the app, and the list file waits for step 6c (5.3).
  ADR-8J08 brings the first sentence back for the folder dialog of the player: the recently opened list of
  5.10 is remembered, and an entry opens only by a click that passes its check.
- U2: A write error on one camera file is a second short-file case: the same short pair as a killed
  process (`missing` rows with empty byte fields and no block, `# repair`, `# end`), with the manifest
  warnings `camera_file_short` and `take_error`, and no `camera_dead`.
- U3 (2026-11-20, relayed by the supervisor): `PlaybackControls` of today gets one optional prop that
  hides the "may not be frame-perfect" sync button. The player of today does not give it, so nothing
  changes there. The view of the new player gives it. No other change of the player of today (L5).

### 18.5 Earlier decisions (cited, not repeated)

The decision list of 2026-11-19 cites these as decided before the grilling. This spec numbers them
E1 to E9 for reference only:

- E1: A canvas player in skellycam-ui replaces the `<video>` player and the H.264 web transcode: HTTP
  range fetch per frame at the CSV byte offset, `ImageDecoder`, one master clock.
- E2: Old recordings keep a `<video>` path.
- E3: skellycam owns the JavaScript reader.
- E4: A player shows, at take time t, the last frame of each camera whose time is at or before t,
  never a frame computed from index and frame rate, and no frame before position 0 (SFF-783).
- E5: The player applies `display_rotation`.
- E6: The player draws the frame label from the sidecar fields (no overlays are recorded).
- E7: A JavaScript reader uses BigInt for 64-bit values (SFF-706).
- E8: The time axis is the fitted time when fit lines exist and cover every position, else
  `arrival_ns` for the whole file with the warning `missing_fit` (SFF-781).
- E9: The recorder decisions R2 and R3 (a dead camera and a damaged frame give gap rows with no image,
  so every camera's CSV has equal rows). M1 to M5 replace the "no image" reading.
