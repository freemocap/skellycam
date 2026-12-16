# GHX0 — Choices of step 2 of the shared packages

**Status:** proposed, 2026-12-16 (agent of the lane `dom/shared-ui-package`, step 2 of
[ADR-8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md); choices under the rule of the user for a choice that
the answers do not cover, FreeMoCap ADR-9KFC, Q28).

## Decision

1. A Node test of a host that loads `@skellycam/player` runs without `--preserve-symlinks`. The player has no peer
   dependency, so its real path is enough. Step 3 decides the form for `cameras`, which has React as a peer
   dependency, before its spec step (`specs/shared-packages.md` 4 and 11.1).
2. T-PKG-1 also checks that a relative `url()` or `@import` of a package CSS file names a file of the package. It
   lets one url through as a shortcut: `../images/splashmodal_art.webp` in `style/styles/components.css`, which the
   host serves from its `public/images/` folder (`specs/shared-packages.md` 11.3).
3. T-PKG-1 imports each `.ts` file of the player outside `main/` and `tests/` in Node, so that a missing
   `import type` fails (section 6 rule 4). The `.ts` files of `style` re-export `.tsx` files, which Node cannot
   load, so the check covers the player only. The fixed list of 15 files of T-PLAY-35 goes: T-PKG-3 checks the
   exports.
4. T-PKG-4 also refuses an import of a `@skellycam/*` path that `exports` does not list, and an import of
   `@skellycam/*/tests/*` from a file outside a `tests/` folder. T-PLAY-35 checked both.
5. The player harness build (`vite.player-harness.config.ts`) uses `skellycam-ui/` as its root, with no public
   folder, because its pages are in `src/` and in `packages/`.
6. `Tile` calls `onDrawn` in a side chain on the promise of `update()`, at the time of the old patch in
   `CanvasTakePlayer.tsx`. A throwing callback cannot break the decode chain of the tile, and a rejection of
   `update()` is not reported a second time.
7. The new test of `onDrawn` is T-PLAY-125, because other branches already use T-PLAY-109 to T-PLAY-124.

## Reason

- 1: Node refuses type stripping for a file below `node_modules`
  (`ERR_UNSUPPORTED_NODE_MODULES_TYPE_STRIPPING`). With `--preserve-symlinks` the path of a linked package stays
  below `node_modules`. The supervisor checked it with Node v26.13.1 in `skellycam-ui/`:
  `node --experimental-strip-types --preserve-symlinks -e "import('@skellycam/player')"` fails with this code, and
  the same command without the flag loads 10 exports.
- 2: the splash rule is shared style that FreeMoCap also takes. A move of the rule or the image changes the package
  for both apps, so it waits for its own change.
- 4: the brief of step 2 makes T-PLAY-35 a part of the package tests, so its checks stay.

## Alternatives rejected

- Move `.splash-image-container` from `style/styles/components.css` into the app CSS now: it changes the shared
  style that FreeMoCap takes, in a step that only moves the player.
