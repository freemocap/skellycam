# 8YD2 — Decisions of the user on the shared packages that SkellyCam owns

**Status:** accepted, 2026-12-15 (user, in the FreeMoCap session; brought by the session "Skellycam test
coordination"; FreeMoCap ADR-9KFC, questions Q2 and Q10 to Q28 of that session; items 13 to 16: user, Q1648 to
Q1651).

## Decision

1. **Four packages.** SkellyCam holds the source of `@skellycam/style`, `@skellycam/player`, `@skellycam/cameras` and
   `@skellycam/certify`. Four, not one, so that another repository can take only some of them.
2. **A package** is a folder with a `package.json` and an exports list. The exports list is the public surface.
   FreeMoCap reads the TypeScript source from its `../skellycam` checkout. Nothing is published. There is no build
   step. This keeps the import by path of [ADR-KMJ3](KMJ3-player-module-for-freemocap-q1443-to-q1450.md) item 1 and
   replaces its words "no npm package".
3. **Dependencies.** `style`: none. `player`: none, and no React. `cameras`: `style` and `player`. `certify`: `style`.
   React, Redux and i18next are peer dependencies. No package imports app code (no `@/` alias). A test checks this.
   It replaces the boundary rule of `specs/player.md` 4.2 and T-PLAY-35.
4. **The preview cell and the pure camera helpers go in `cameras`**, not in the player. This replaces KMJ3 items 2
   and 5.
5. **One version** for the four packages: the version of SkellyCam. FreeMoCap pins one SkellyCam commit.
6. **No wait for the end-to-end test.** The order of KMJ3 item 6 (Q1449) ends.
7. **SkellyCam is the source of the shared style.** FreeMoCap's `tools/style_copy.py` goes at the switch. This
   replaces item 1 of [ADR-M8NG](M8NG-take-the-ui-style-system-from-freemocap.md).
8. **Certify.** The package holds the UI screens of `src/certify-app`. SkellyCam holds the original of the shared
   server code `skellycam/certify_app/`. This replaces the copy rule of
   [ADR-VE43](VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md). FreeMoCap keeps its EP and GPU checks,
   `certify-app-values.tsx` and `certification.py`. Before the move: one `plural`, one place for the result texts, a
   stated export list, and wire types generated from OpenAPI in place of the hand-written `types.ts`.
9. **Cameras.** The whole camera module moves: the list, the panel and the logic. The SkellyCam build is the base, with
   the same look. FreeMoCap switches in one step. The display-only pause of
   [ADR-V8RS](V8RS-pause-freezes-the-ui-display-only.md) holds in both apps, also during live tracking. A change applies
   at once: no auto-apply switch and no "Recommend". The rotation selector on the preview and the unchecked-camera
   pop-up go in the package. Saved settings stay. The package owns its texts and translations. FreeMoCap keeps the
   skeleton overlay and the charuco line, through host slots of the preview cell.
10. **Player.** The tile gives a "drawn" signal, so that FreeMoCap drops its runtime patch of `Tile.update`.
11. **Python.** `specs/host-api.md` lists the SkellyCam modules that FreeMoCap product code imports. A test fails on a
    module that is not in the list. No module moves or changes its name.
12. **Order.** Style, player, cameras, certify, then item 11. FreeMoCap switches after each one.

Kept rules of the superseded entries:

- KMJ3 item 3 (Q1446): FreeMoCap shows the name label "Cam <n> · <name>" in the tile.
- KMJ3 items 7 and 8 (Q1443, Q1450): the annotated videos and the allowed folders, after the push, with spec and tests
  first. `specs/player.md` 4.5 states them.
- [ADR-TTE0](TTE0-entry-files-of-the-player-module.md) items 1 and 3: a host imports only an export of a package; a
  name leaves an export only after a notice to the host. `specs/shared-packages.md` 5.2 states them.
- VE43 item 5: SkellyCam gives its own values in `skellycam/certify_values.py`. No SkellyCam file imports `freemocap`.
- M8NG items 2 to 5 (one tooltip, the status colours, the screens, the check and its hooks):
  [`skellycam-ui/AGENTS.md#ui-rules`](../../skellycam-ui/AGENTS.md#ui-rules) and
  [`AGENTS.md#ui-style`](../../AGENTS.md#ui-style) state them.

This entry supersedes KMJ3, TTE0, VE43 and M8NG.

13. **Q1648. The unchecked-camera pop-up is in two packages.** `cameras` holds the gate: the refusal of an unchecked
    model, "Not now" and the event to the host. `certify` holds the dialog, because it runs a certify check. Each app
    mounts the dialog. Item 3 stays: `cameras` does not depend on `certify`.
14. **Q1649.** `@skellycam/style` exports `stylelint.config.mjs` and `eslint.ui-style.mjs`. The lint config of each app
    imports them.
15. **Q1650. The Python list of item 11** is one fenced block in `specs/host-api.md` that a program can read. A
    SkellyCam test checks that each listed module imports. A FreeMoCap test fails on each `skellycam` import of its
    product code that the list of its pinned SkellyCam checkout does not hold.
16. **Q1651.** One lane after step 1 adds the five missing colour tokens to `@skellycam/style` and removes the 14
    findings of `skellycam-ui/ui-style-baseline.json`. It gets its own review before it merges into the branch of this
    work.

## Reason

The user decided. One source in SkellyCam keeps the two apps on the same code. The copies of today need a copy tool
in each direction and a manual step for each change.

## Consequences

- The superseded entries change status at the step that changes their absorb text: M8NG at step 1, KMJ3 and TTE0 at
  step 2 (KMJ3 items 2, 4 and 5 then also at step 3), VE43 at step 4. Until a step lands, the old absorb text is still
  the text of the code that it describes.
- `specs/shared-packages.md` holds the design of each step.

## Open work

[open-work.md](../open-work.md)
