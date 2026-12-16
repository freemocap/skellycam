# TTE0 — The entry files of the player module

**Status:** superseded by [8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md), 2026-12-16 (commit to dom/shared-ui-package; was absorbed into [`specs/player.md#41-folder-and-layout-agent-1`](../../specs/player.md#41-folder-and-layout-agent-1), 2026-12-09 (commit to dom/user-answers-1209; was accepted, 2026-12-09 (user, Q1455, [ADR-4E3A](4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md)); was proposed, 2026-12-09 (agent of the lane `dom/player-module-spec`; a request of the FreeMoCap session, through the supervisor))).

## Decision

1. A host imports the player module only through its entry files, never a deeper file. The build of FreeMoCap
   checks this.
2. The entry files are:
   - `skellycam-ui/src/player/index.ts`: the page (renderer). When `cameras/` and `preview/` exist
     ([ADR-KMJ3](KMJ3-player-module-for-freemocap-q1443-to-q1450.md)), `index.ts` also exports their names.
   - `main/take-scheme.ts`: the Electron main process.
   - `main/bridge.ts`: the preload script.
   - `preview/preview.css`: the one stylesheet of the module. It is planned, not built.
3. A name leaves an entry file only after a notice to the host.
4. `specs/player.md` 4.1 states these rules.

## Reason

FreeMoCap takes the module by path (ADR-KMJ3). A host that imports a deeper file breaks when the module changes
inside. A small, fixed set of entry files lets the module change inside with no change in the host.
`main/take-scheme.ts` cannot go through `index.ts`, because it imports `electron` and `node:` modules, and the page
cannot load these. `main/bridge.ts` is the entry of a different script, the preload script. It imports only types
from `electron`.

## Evidence

Code facts at c7b3cd9bd:

- The product code outside the module imports only `index.ts` (for example `CameraView.tsx`,
  `CanvasTakePlayer.tsx`, `preview-tiles.ts`), `main/take-scheme.ts` (`electron/main/index.ts`,
  `electron/main/api.ts`) and `main/bridge.ts` (`electron/preload/index.ts`). Test code outside the module also
  imports files of the module folder `tests/`.
- T-PLAY-35 (`skellycam-ui/src/player/tests/unit/boundary.test.ts`) allows the product code outside the module to
  import only these three files (the set `PUBLIC`).
- `main/take-scheme.ts` imports `electron` and `node:` modules. `main/bridge.ts` imports the types of `electron`.

## Alternatives rejected

- One entry file for all callers: the page cannot load the `electron` and `node:` imports of `main/take-scheme.ts`.
