# 7K7K — Choices of the design of the shared packages

**Status:** proposed, 2026-12-15 (agent of the lane `dom/shared-ui-package`, design for
[ADR-8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md)). Item 16 is a decision of the user (Q1653, in the
session "Skellycam test coordination", 2026-12-16).

## Decision

`specs/shared-packages.md` states each choice. Its marks **[P n]** are the items of this list.

1. The folders are `skellycam-ui/packages/<name>/`, with the source at the top of the folder and its tests in
   `tests/`. `skellycam-ui/package.json` declares them as npm workspaces.
2. Each `package.json` is `private`, has `type: module`, the SkellyCam version and an `exports` map of `.ts`, `.tsx`
   and `.css` files.
3. Only `@skellycam/*` packages are `dependencies`, each as a `file:../<name>` path, never a version. Each
   third-party package is a peer dependency, pinned to the exact version of `skellycam-ui/package.json`.
4. A host links each package with a `file:` entry in its `devDependencies` (SkellyCam: `file:packages/<name>`;
   FreeMoCap: the folder of its `../skellycam` checkout). Vite bundles the packages, so electron-builder packs no
   link. The host sets `preserveSymlinks` in Vite, TypeScript and the Node test runner, so that a peer dependency
   resolves from the host and there is one React. `bumpver` writes the version into the four package files.
5. The exports of `style`: the components (`.`), one stylesheet (`./styles.css`), each CSS file (`./styles/*`), the
   icons and the two lint files. The package keeps the folder layout of the app (`styles/`, `assets/icons/`,
   `components/`). SkellyCam imports each CSS file in its old order, so the cascade does not change. Until step 4, five
   re-export files keep the old paths that the certify copy imports.
6. The exports of `player`: `.`, `./main`, `./bridge` and, for test code only, `./tests/*`. The drawn signal is the
   tile option `onDrawn`.
7. The exports of `cameras`: one entry file. The spec step of step 3 fixes the list.
8. The exports of `certify`: one entry file with the names that the two apps import at step 4.
9. One boundary test for the four packages, in place of T-PLAY-35.
10. The cameras host gives one object `CamerasHost` (server calls, read-only live state, preview calls, storage key),
    to the components through a React provider and to the thunks through the thunk `extraArgument` of Redux Toolkit.
    The preview cell has three slots for host content.
11. The texts of `cameras` are in its own locale files, in the i18next namespace `cameras`. The host loads them with
    `addResourceBundle`.
12. The host imports the stylesheet of `style` one time. The components of `cameras` and `certify` import their own
    CSS files.
13. One root `tsconfig.json` includes `src` and `packages`. Each package has its own `tsconfig.json` with
    `verbatimModuleSyntax`.
14. The wire types come from the OpenAPI generator of the UI store lane of `dom/review-fixes`. There is no second
    generator.
15. Each move is a `git mv` commit with no content change, so that git carries over the changes of other lanes.
16. **Q1653, decision of the user.** The "Restart to update" button of `UpdateBanner.tsx` is a `ButtonSm`, with its
    4 px hover corners (`br-1`) in place of the square corners of the raw `<button>`. It also fixes a fault of
    reading: the raw button had black text on the dark green banner, because `reset.css` gives a button no colour;
    `ButtonSm` gives grey text (Chromium render of the supervisor). Its `exclude` line in
    `[check_ui_style]` of `kit.toml` and the `--update-progress` default in `App.css` that served only that line go.
    A square-corner prop of `ButtonSm` is rejected: a shared variant for one button.
17. The framerate legend line is a CSS gradient (`.framerate-legend-line`, dash "4 3") in place of a raw `<svg>`. The
    pixels are the same at device pixel ratio 1 and 2. At 1.25 to 1.75 the antialiasing of the dash ends differs by
    some pixels. A choice under Q28. A shared SVG line component is rejected: a new kind of part for one mark.
18. `ButtonSm` gets the optional props `children` (in place of the icon and the text) and `fitContent` (default
    `true`), and `text` becomes optional. A caller that sets neither prop renders as before, also in FreeMoCap.
    `fitContent={false}`: the language rows of `LanguageSwitcher` and `StartStopRecordingButton`.
19. The five literal colours on a camera image get four semantic tokens `--color-video-*` on four base tokens in
    `packages/style/styles/color.css`, with the same values.

## Reason

- 1, 15: a folder move with no content change keeps the history and the lines of the lanes that change the same
  files (`dom/review-fixes` changes `tile/tile.ts`).
- 2 to 4: the npm resolver then enforces the exports list. npm makes the link, so FreeMoCap needs no alias and no
  build. A peer dependency that resolved from the SkellyCam checkout would load a second React, and in FreeMoCap CI
  `skellycam-ui/node_modules` does not exist. The scope `@skellycam` is not registered on npm (the supervisor checked:
  404), so a version number in place of a `file:` path could fetch a package of another owner.
- 10: the thunk `extraArgument` and a React context are the ways that Redux Toolkit and React give for this. Neither
  app has to copy host state into the package store.
- 11: one i18next instance with one namespace for each package keeps the keys apart, and the host loads the languages
  as it does today.

## Alternatives rejected

- A Vite alias and a `tsconfig` path in FreeMoCap in place of the `file:` link: nothing enforces the exports list,
  and a peer dependency still resolves from the SkellyCam checkout.
- The package takes the host store as a whole (`RootState` of the host): the package would then depend on the shape
  of each app store.
- A factory `createCamerasModule(host)` that returns the reducer and the thunks: more code than the `extraArgument`,
  for the same result.
