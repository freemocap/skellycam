# Shared packages specification: the UI packages that SkellyCam owns and FreeMoCap imports

Status: draft 2, 2026-12-16. Steps 1 and 2 are built; steps 3 to 5 are not. The decisions of the user are in
[ADR-8YD2](../decisions/entries/8YD2-decisions-of-the-user-on-the-shared-packages.md) (marked **[U n]**, item n).
The choices of the agent are in
[ADR-7K7K](../decisions/entries/7K7K-choices-of-the-design-of-the-shared-packages.md) (marked **[P n]**). They are
proposed. The choices of the spec step of step 4 are in
[ADR-H3MQ](../decisions/entries/H3MQ-choices-of-the-spec-step-of-step-4-certify.md) (marked **[S4 n]**), also
proposed. The choices of the spec step of step 3 are in
[ADR-AZ3J](../decisions/entries/AZ3J-choices-of-the-spec-step-of-step-3-cameras.md) (marked **[S3 n]**), also
proposed; its item 13 holds decisions of the user. Base of steps 1 and 2: `dom/native-jpeg-next` at `1c0cdd808`. Base of the spec of step 3: `391655f96`,
with the camera behaviour of `dom/review-fixes` at `3d8440bfb`.

## 1. Purpose and scope

- SkellyCam holds the source of four UI packages: `@skellycam/style`, `@skellycam/player`, `@skellycam/cameras` and
  `@skellycam/certify` [U 1]. FreeMoCap imports them in place of its copies. Other repositories can take only some of
  them [U 1].
- SkellyCam also holds the original of the certify server code `skellycam/certify_app/` [U 8].
- The last step lists the SkellyCam Python modules that FreeMoCap product code imports [U 11].
- The steps come in this order: style, player, cameras, certify, Python list [U order]. FreeMoCap switches after each
  step. This spec covers the SkellyCam side. The FreeMoCap side is the work of the FreeMoCap session.

## 2. Folders [U 1] [P 1]

| Path | Package |
|---|---|
| `skellycam-ui/packages/style/` | `@skellycam/style` |
| `skellycam-ui/packages/player/` | `@skellycam/player` |
| `skellycam-ui/packages/cameras/` | `@skellycam/cameras` |
| `skellycam-ui/packages/certify/` | `@skellycam/certify` |

- The source files are at the top of the package folder, with no `src/` level. The player keeps its subfolders
  (`clock/`, `files/`, `reader/`, `tile/`, `main/`, `tests/`). Thus each move is a `git mv` of a folder [P 1].
- Each package keeps its tests in its own `tests/` folder (`unit/`, `browser/`, and the support folders). The tests
  of the rules of section 3, 4 and 6, which read each package, are in `skellycam-ui/packages/tests/unit/`. The npm
  script `test:cameras` runs them.
- `skellycam-ui/package.json` gets `"workspaces": ["packages/*"]`. `npm install` then links each package into
  `skellycam-ui/node_modules/@skellycam/`.
- The root `.gitignore` ignores each `index.ts` and `tsconfig.json`. An exception for `skellycam-ui/packages/`
  replaces the exception for `skellycam-ui/src/player/`.

## 3. The package file [U 2] [U 5] [P 2]

Each package has a `package.json` of this form:

```json
{
  "name": "@skellycam/cameras",
  "version": "2.0.0-alpha.6",
  "private": true,
  "type": "module",
  "exports": { ".": "./index.ts", "./camera.css": "./camera.css" },
  "dependencies": { "@skellycam/style": "file:../style", "@skellycam/player": "file:../player" },
  "peerDependencies": {
    "@reduxjs/toolkit": "2.14.0", "clsx": "2.1.1", "i18next": "27.1.5", "react": "19.3.1", "react-dom": "19.3.1",
    "react-grid-layout": "2.3.0", "react-i18next": "18.0.2", "react-redux": "9.3.1", "react-resizable": "3.2.0",
    "zod": "4.6.7"
  }
}
```

The peer dependencies of `cameras` are each third-party package that its files import today [S3 8].
`CameraViewsGrid.tsx` imports the CSS of `react-resizable`, a dependency of `react-grid-layout`. The user decided on
2026-12-16 that `react-resizable` is a peer of `cameras` and an exact dependency of each host [S3 8]. A package file
resolves its imports from the folder of the link in the host, so each of them must be in the host anyway. FreeMoCap
`27e14cb8` has the same versions of each of them.

- `exports` is the public surface [U 2]. A name that an exported file does not export is not public.
- `private: true`: npm never publishes the package [U 2].
- `version` is the version of `skellycam-ui/package.json` for each of the four packages [U 5]. `[tool.bumpver.file_patterns]`
  of `pyproject.toml` gets the four `packages/<name>/package.json` files, with the pattern of
  `skellycam-ui/package.json`. After `bumpver update`, `npm install --package-lock-only` in `skellycam-ui/` writes the
  new versions into `package-lock.json`. T-PKG-2 fails when the five versions, or the versions of the four packages in
  `package-lock.json`, are not equal.
- `dependencies` holds only other `@skellycam/*` packages, each as `file:../<name>`. The scope `@skellycam` is not
  registered on npm, so a version number could make npm fetch a package of another owner when a link is missing.
  T-PKG-2 also fails on a `@skellycam/*` dependency that is not a `file:` path [P 3].
- Each third-party package is a peer dependency, pinned to the exact version of `skellycam-ui/package.json`
  (AGENTS.md section 4) [P 3]. FreeMoCap uses the same exact versions, so the two apps change a shared version
  together.
- The allowed dependencies [U 3]: `style` has none; `player` has none and no peer dependency (no React);
  `cameras` has `style` and `player`; `certify` has `style`.
- No build step: the exports name `.ts`, `.tsx` and `.css` files. The bundler of the host reads them [U 2].

## 4. How a host links a package [P 4]

- SkellyCam: the npm workspace link of section 2, with each package in `devDependencies` of `skellycam-ui/package.json`
  as `file:packages/<name>`.
- FreeMoCap: a `file:` entry in `devDependencies` of `freemocap-ui/package.json`, for example
  `"@skellycam/player": "file:../../skellycam/skellycam-ui/packages/player"`. npm makes a symbolic link to the
  folder of the `../skellycam` checkout. FreeMoCap pins the commit of that checkout [U 5]. FreeMoCap also sets
  `allowImportingTsExtensions` (FreeMoCap work).
- A host lists the packages in `devDependencies`, not `dependencies`: Vite bundles them into each output, so
  electron-builder packs no link, and the `external` list of `vite.config.ts` (the keys of `dependencies`) needs no
  change.
- The host imports a package only by its name (`@skellycam/player`, `@skellycam/player/main`). The resolver then
  refuses a path that `exports` does not list.
- One copy of React: a peer dependency must resolve from the host, not from `skellycam-ui/node_modules`. The host
  sets `resolve.preserveSymlinks: true` in Vite, `preserveSymlinks: true` in its `tsconfig.json`, and
  `--preserve-symlinks` for the Node test runner. In FreeMoCap CI, `skellycam-ui/node_modules` does not exist, so a
  resolve from the real path cannot find React. [NV: Vite 8.3.8 and TypeScript 7.0.2 with these settings. T-PKG-5 of
  step 1 checks it.]
- Node refuses type stripping for a file below `node_modules`. With `--preserve-symlinks` the path of a linked package
  stays below `node_modules`, so Node cannot load a `.ts` file of the package. A host runs a Node test that loads
  `@skellycam/player` without `--preserve-symlinks`: the player has no peer dependency
  ([ADR-GHX0](../decisions/entries/GHX0-choices-of-step-2-of-the-shared-packages.md) item 1).
- SkellyCam runs the Node unit tests of a package by the real path of each test file, without `--preserve-symlinks`
  [S3 9]. A package unit test loads only `.ts` files, no `.tsx` and no React. A runtime import of a peer dependency
  (for example `zod`) then resolves from `skellycam-ui/node_modules`, an upper folder of `skellycam-ui/packages/`.
- A host that bundles its tests with esbuild (FreeMoCap) sets `preserveSymlinks: true` and `jsx: 'automatic'` in
  each bundle, because esbuild reads no `tsconfig.json` below `node_modules`. Without `preserveSymlinks`, a second React
  loads with no error when `../skellycam/skellycam-ui/node_modules` exists. A bundle with no output path needs the
  loader `.css: 'empty'`, because a package component can import a CSS file (`ModalWindowControls.tsx`).
- The Vite dev server of a host needs `server.fs.allow` for `skellycam-ui/packages` of the SkellyCam checkout.
- T-PKG-5 makes a throwaway second host in a test folder, with no `node_modules` in `skellycam-ui/`. It links
  `@skellycam/style` with `file:`, then runs a Vite build, a `tsc` and a render of one component.

## 5. Exports of each package

### 5.1 `@skellycam/style` [P 5]

| Export | File | For |
|---|---|---|
| `.` | `index.ts` | The shared components of `components/` and the public names of `components/states.ts` and `components/ui-component-types.ts` |
| `./styles.css` | `styles.css` | One file that imports the 10 shared CSS files of `styles/` (`reset`, `icons`, `color`, `animation`, `checkbox`, `components`, `tooltips`, `toggle`, `button-sm`, `utilities`) |
| `./styles/*` | `styles/*.css` | One shared CSS file, for a host that keeps its own cascade order |
| `./icons/*` | `assets/icons/*.svg` | The shared icons |
| `./stylelint.config.mjs`, `./eslint.ui-style.mjs` | the two lint files | The lint rules of the style. Each app config imports them [U 14]. |

- The package folder keeps the layout of the app: `styles/`, `assets/icons/` and `components/`. Thus the `url()`
  paths of `styles/icons.css` did not change at the move.
- A host imports `./styles.css` one time, or each file of `./styles/*` in its own order. SkellyCam imports each file
  in the order of its `App.css` before the move, between its own CSS files, so that the cascade does not change.
- `components/ModalWindowControls.tsx` imports its own `modal-window.css`. `styles.css` does not import it.
- Until step 4, the certify copy imports five shared components by their old app path
  (`@/components/ui-components/{ButtonSm,Callout,Checkbox,Modal,SubactionHeader}`). The app keeps five one-line files
  at these paths that re-export `@skellycam/style`, and `tools/certify_copy.py` allows only these five. Step 4 removes
  them with the copy.
- `font.css`, `App.css`, `camera.css`, `playback.css`, `framerate.css` and `log-terminal.css` stay in the app
  (`camera.css` goes to `cameras` in step 3).
- The app-only files of `ui-components/` stay in the app: `UpdateBanner`, `VersionChip`, `WelcomeModal`, `Footer`,
  `LeftSidePanelContent`, `BottomPanelContent`, `RecordingInterruptionModal`, `camerasEmptyState`.
- `ValueSelector.tsx` imports `IconButton` by relative path, not by `@/`.
- The class `.primary` of `styles/button-sm.css` draws its label and its icon in `--color-on-primary`, as `.accent`
  does, because its fill is light ([ADR-B56B](../decisions/entries/B56B-dark-label-and-icon-on-the-primary-button.md)).
- `NameDropdownSelector` takes each option as a `string` or as `{value, label, iconClass?, iconLabel?}` [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md). A
  string is its own value and label. `initialValue` and `onChange` use the `value`; the button and the list show the
  `label`. `iconClass` shows an icon at the right of the label in the list, with `iconLabel` as its accessible name;
  with no `iconLabel` the icon is hidden from assistive technology.
- `NameDropdownSelector` has the keyboard use of a native select: ArrowDown and ArrowUp open the list and move the
  active option, Home and End go to the first and the last option, Enter and Space open the list or pick the active
  option, and Tab closes the list. Its list is a portal on `document.body` with fixed coordinates, so a scrolling
  dialog body cannot cut it off. A scroll outside the list, or a resize of the window, closes it. Escape closes only the list, not the
  dialog around it [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md).

### 5.2 `@skellycam/player` [P 6]

| Export | File | For |
|---|---|---|
| `.` | `index.ts` | The page. The names of `index.ts` today. |
| `./main` | `main/take-scheme.ts` | The Electron main process |
| `./bridge` | `main/bridge.ts` | The preload script |
| `./tests/*` | `tests/*` | Test code only: the harness and fixtures that the camera and playback tests use today |

- **The drawn signal** [U 10]: `TileOptions` gets `onDrawn?: (update: TileUpdate) => void`. The tile calls it after
  `update()` resolves `'drawn'` for an update with `jpeg`, `mark` or `blank`. This is the condition of the runtime
  patch in FreeMoCap `TakeTile.tsx`, which then goes away. The return value of `update()` does not change. The commit
  that adds `onDrawn` also replaces the patch of `tile.update` in SkellyCam `CanvasTakePlayer.tsx` (about lines 91 to
  99), so that the option has a user in SkellyCam.
- The entry rules of [ADR-TTE0](../decisions/entries/TTE0-entry-files-of-the-player-module.md) stay with these names: a host imports only an export, and a name leaves an
  export only after a notice to the host.

### 5.3 `@skellycam/cameras` [U 4] [U 9] [P 7]

The module that moves [U 9] [S3 1]: `src/store/slices/cameras/` (16 files), `components/camera-config-panel/`,
`components/camera-config-tree-view/`, `components/camera-views/`, `components/camera-view-settings-overlay/`,
`components/ui-components/camerasEmptyState.tsx`, `components/playback/tile-grid.ts`, `styles/camera.css`,
`previewStateTexts` of `services/server/preview/server-messages.ts`, `store/slices/error-detail.ts`, and the camera
texts of the locale files. The `ui` slice goes: it holds only the open state of the settings pop-out, which moves into
`cameras`. The preview cell is `CameraGridCell.tsx`. The rotation selector is the "Rotate" row of
`CameraGridSettingsModal.tsx`, the settings pop-out of the cell; it moves with it [U 9]. After the move commits, the
FreeMoCap file `hooks/useZoomTransform.ts` comes into the package (7, "Zoom and pan").

| Export | For |
|---|---|
| `.` (`index.ts`) | The screens: `CameraConfigSidebarPanel`, `CameraViewsGrid`, `CameraGridCell`, `CamerasViewSettingsOverlay`. The store and the host: `createCamerasReducer`, `startCameraListeners`, `startCameraRequests`, `CamerasHostProvider`, the types `CamerasHost`, `CamerasServer`, `CamerasResponse`, `CamerasLive`, `CamerasPreview`, `CamerasRoot`, `CamerasExtra`, `CamerasDispatch`, `CamerasMatchers`, `CamerasAppState`, `CamerasGroup`, `CamerasState`, `Camera`, `CameraConfig`. The actions and thunks: `detectCameras`, `camerasConnectOrUpdate`, `applyCameraSettings`, `searchExposure`, `closeCameras`, `resetCameraSettings`, `displayPauseToggled`, `cameraErrorCleared`, `cameraDesiredConfigUpdated`, `AUTO_DETECT`, `USER_DETECT`, and with the filter commit `filterVirtualCamerasToggled`. The selectors: `selectCameras`, `selectConnectedCameras`, `selectSelectedCameraConfigs`, `selectIsLoading`, `selectIsPaused`, `selectError`, `anyAdjusting`, and with the filter commit `selectFilterVirtualCameras`. With the zoom commit, the hook `useZoomTransform`. The labels: `cameraLabel`, `shortCameraLabel`, `labelText`. The gate: `CAMERA_UNCHECKED_EVENT`, `CameraUncheckedDetail`, `promptAfterEvent`, `promptClosed`, `PromptState`, `turnOnRequest`, `UncheckedModel`, `NotNowModel`. The helpers: `previewStateTexts`, `errorDetail`, `areConfigsEqual`, `createDefaultCameraConfig`, `buildPersistedEntry`, `loadPersistedCameraSettings`, and of `tile-grid.ts` `autoLayout`, `computeTiling`, `dropTile`, `GRID_COLS`, `rowHeightFor`, `Tiling`. The texts: `CAMERAS_LOCALES` |
| `./camera.css` | The CSS of the module, for the cascade of the host (8.2) |
| `./locales`, `./locales/en-english.json` | `CAMERAS_LOCALES` alone, and the `en` texts for the i18n init of the host (8.1). `./locales` does not load the screens and the grid CSS of `.` |
| `./labels` | `cameraLabel`, `shortCameraLabel`, `labelText` (`store/camera-labels.ts`), for an app file that a Node unit test loads: Node cannot load the `.tsx` files of `.` |

- The list above is the list that step 3 made again at its start: the names that the app code of SkellyCam (also its
  harness pages, which are app code) and FreeMoCap `fdf95892` import, and the names of the host contract. Before
  that, the list was the names that the app code of SkellyCam imports at `391655f96` [S3 2]. Step 3 makes it again from
  both apps at its start, as step 4 does (5.4). FreeMoCap `27e14cb8` also needs, by its names of today:
  `cameraErrorCleared` and a selector of the camera error (`OperationErrorBanner`), `selectIsLoading`,
  `selectConnectedCameras` (`ServerContextProvider`) and `selectSelectedCameraConfigs` (`realtime-thunks`). The list
  gets each of them, or the SkellyCam name of the same thing.
- `ServerContextProvider.tsx` reads `store.getState().cameras.cameras` today. It uses `selectCameras` after the move.
- The unit tests of the module go to `packages/cameras/tests/unit/` and import the package files by relative path.
  A part of a unit test that reads an app file stays in an app test: `unchecked-gate.test.ts` reads `AppContent.tsx`
  and `UncheckedCameraPrompt.tsx`, and `ui-texts.test.ts` reads the app locale (it then reads the package locale).
- The browser tests, their harness pages and the bench stay in the app, in the `tests/` folders of today. A harness
  page is a host app: it imports the store, the i18n and the server context of the app.

### 5.4 `@skellycam/certify` [U 8] [P 8] [S4 1] [S4 2] [S4 7] [S4 8]

| Export | For |
|---|---|
| `.` (`index.ts`) | The screens: `CertificationDialog`, `CertificationButton`, `UncheckedCameraDialog`. The host values: `CertifyAppProvider`, `CertifyAppValues`. The helpers: `appLocked`, `isLocalHost`, `megabytes`, `requestQuickCheckCancel`. The texts: `CERTIFICATION_TEXT`, `QUICK_CHECK_TEXT`, `COMMON_REASON_TEXT`, `certifyTexts`, `quickCheckProgressText`, `quickCheckResultText`, `reasonText`, `withReason`. The types: `NotNowModel`, `CertifyState`, `HandInList`, `PackagePlan`, `ReportFile`, `SendOutcome` |

- The list is the names that the app code of the two apps imports, and no more. A name joins the list only when the
  code of an app imports it. Step 4 made the list again from FreeMoCap `0766df7b` and SkellyCam `362454ad1`: the
  same names as before. `beforeStartCheck` (the slot of FreeMoCap ADR-F46B) is a member of `CertifyAppValues`, and
  `reporting_enabled` is a member of `CertifyState`, so a host needs no other name for them.
- The tests of the shared screens are in `packages/certify/tests/unit/`. They came from FreeMoCap
  `freemocap-ui/src/certify-app-tests/` at `0766df7b`, with its `clean-note-cases.json`, and import the files of the
  package by relative path, so the list holds no name that only a test uses. A FreeMoCap name of a test (its
  `Certification` type, its `pairLabel`) is in `tests/unit/freemocap-values.ts`.
- **The test runner** [S4 8]. `npm run test:certify` runs the `.test.ts` files with the Node test runner by their real
  path (4). Node cannot load a `.tsx` file, so `vite.certify-tests.config.ts` first bundles each `.test.tsx` file into
  `dist-certify-tests/` (an SSR build: the `@skellycam` packages go into the bundle, React stays external), and the
  Node test runner runs the bundles. FreeMoCap bundles the same tests with esbuild. The `Player` workflow runs the script.
- `certify-app-values.tsx` and `UncheckedCameraPrompt.tsx` stay in each app [U 8] [U 13].
- **One `plural`.** Before step 4, `certification-hand-in.ts`, `full-benchmark.ts`, `start-check.ts` and `texts.ts`
  each held the same private `plural`.
- **One place for the result texts, with no import cycle.** Before step 4, `texts.ts` imported the text tables of
  `certification-hand-in.ts`, `start-check.ts` and `full-benchmark.ts`, and the last two imported `texts.ts`: two
  cycles. The plain tables (`CERTIFICATION_TEXT`, `CAMERA_NOT_CHECKED`, `START_CHECK_TEXT`, `CAMERA_REASON_TEXT`,
  `STATUS_TEXT`, `FULL_BENCHMARK_TEXT`, `QUICK_CHECK_TEXT`, `COMMON_REASON_TEXT`, `REASON_TEXT`) and the one `plural`
  go to one leaf file `text-tables.ts` that imports only `types.ts`. The other files import the tables from it.
- The five `@/components/ui-components/*` imports become imports of `@skellycam/style`. The five re-export files of
  the app go (5.1).
- `CheckWatch` (`useCheckWatch.ts`) and `CheckNowFlow` (`unchecked-camera.ts`) set their fields in the constructor
  body, because a type stripper refuses a parameter property (6, rule 4).
- The wire types: 8.4.
- The shared files hold some FreeMoCap words and values, for example the EP and GPU reason texts and
  `package === 'freemocap'` in `full-benchmark.ts`. They are texts and wire values, not imports, and they stay as
  today (11.3).
- `check_ui_style.py` reads the package. Without the exclude, the 17 files of `src/certify-app/` give 0 findings
  (measured at `f6cf06fb2`).
- **The reporting switch** [S4 7]. The user decided it
  ([ADR-H30H](../decisions/entries/H30H-decisions-of-the-user-on-the-certify-reporting-switch.md), FreeMoCap
  ADR-3H7Y). [`certify.md`](certify.md) gives the server part. The package reads `reporting_enabled` of the current
  `certification` state. Reporting is on only when the value is `true`. With `false`, with no field or with no state,
  reporting is off. When reporting is off:
  - The dialog shows no reports section: no pending reports, no "View reports", no note, no send, no issue form, no
    kept file and no hand-in. It shows no full benchmark and no report pop-up. Its footer is only "Continue".
  - The package sends no request to `/certify/hand_in`, to a route below it, to `/certify/full_benchmark` or to a
    route below it: not when the dialog opens, not when it closes, and not at the start of the app. The server
    answers these routes with 409 `reporting-off` then.
  - `CertificationButton` renders nothing, so the app shows no Certification button. This is also true before the
    first state arrives, so the button does not show for a moment. With no relay address, certify is off
    ([`certify.md`](certify.md) 22.7 item 9) [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md).
  - The server refuses the start of the start check, also of "Check now" of an unchecked camera model, with 409
    `reporting-off`, and the start check locks nothing ([`certify.md`](certify.md) 22.7 item 9) [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md). The plan
    of the start check, its cancel and the quick check of one pair do not change.

  When reporting is on, each part shows as before. The value comes from the current state, so a new snapshot changes
  the dialog at once, with no new page.
- **The size of the dialog.** `CertifyAppValues.dialogSize` sets the size of the `Modal` of `CertificationDialog`:
  `'md'` (the default) or `'lg'`. A host gives `'lg'` while it shows a wide section, for example downloads
  [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md).
- **A row of dialog buttons.** The action or next button is at the right, and the less important buttons are at its
  left ([`skellycam-ui/AGENTS.md`](../skellycam-ui/AGENTS.md#ui-rules)). `FullBenchmarkConsent` shows Cancel, then
  the start button [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md).

### 5.5 The certify server code [U 8] [U 11] [S4 3] [S4 4] [S4 6]

- `skellycam/certify_app/` keeps its place and its name. SkellyCam holds the original. FreeMoCap imports
  `skellycam.certify_app` in place of its `freemocap/certify_app/` at its switch (FreeMoCap work).
- The last `pull` brought the folder of FreeMoCap `0766df7b`, with the reporting switch ([`certify.md`](certify.md)
  22.7). Then `tools/certify_copy.py`, its tests and `certify-copy.toml` went (built).
- **The reporting switch** ([`certify.md`](certify.md) 22.7). The relay address left `skellycam/certify_values.py`
  for the git-ignored file `skellycam/certify_relay_url.txt`, as in FreeMoCap. With no file and no
  `SKELLYCAM_CERTIFY_RELAY_URL`, reporting is off (built; T-CERT-413 to T-CERT-416).
- **The values of the host.** `current()` takes the module of the values from the environment variable
  `SKELLYCAM_CERTIFY_VALUES` when it is set, and else from `<root>.certify_values` as today. FreeMoCap sets it to
  `freemocap.certify_values` in `freemocap/__init__.py`: `freemocap.certify()` and the report functions also run from
  a script with no server, and each spawn child that loads a FreeMoCap job imports that file. A spawn child also gets
  the environment of its parent. `configure()` stays for the tests. Without the variable, FreeMoCap would get the
  values of SkellyCam, because the root package of the folder is then `skellycam`. Built: T-CERT-411.
- When the variable names a module that does not import, `current()` raises. It does not fall back to
  `<root>.certify_values`. Built: T-CERT-412.
- A frozen build holds the values module as a hidden import, because `current()` imports it by name. `skellycam.spec`
  has `skellycam.certify_values`. The FreeMoCap build has `freemocap.certify_values` (FreeMoCap `b690b3af`).
- `INTERFACE_VERSION` becomes 4, because `current()` changes (built).
- **The tests of the folder** go with it [S4 6]. A test comes to `skellycam/tests/certify/` when it needs only
  the folder, the standard library, the test packages and `skellycam`, with a fake second app in place of
  `freemocap.certify_values`. A test of the values, the checks or the routes of FreeMoCap stays in FreeMoCap.
  FreeMoCap deletes its copy of a test only after SkellyCam has it. The files of FreeMoCap `freemocap/tests/` at
  `0766df7b` (built: T-CERT-417 to T-CERT-541 of [`certify.md`](certify.md) 17; the "Tests" column counts the test
  functions):

  | File | Tests | Came | Plan and SkellyCam file |
  |---|---|---|---|
  | `test_certify_app_second_app.py` | 8 | 7 | comes: the folder with a fake second app; the test of the FreeMoCap message model stays (`test_certify_app_second_app.py`) |
  | `test_certify_relay.py` | 26 | 26 | comes (`test_certify_app_relay.py`): the store of the other package is a stand-in |
  | `test_certify_report_file.py` | 45 | 36 | split: the tests of `report_file.py` come (`test_certify_app_report_file.py`); the tests of `freemocap.certification` and the build identity of FreeMoCap stay |
  | `test_crash_record.py` | 7 | 6 | split: the tests of `crash_record.py` come (`test_certify_app_crash_record.py`); the test of the failed EP pair stays |
  | `test_quick_check.py` | 24 | 12 | split: the tests of the shared `CheckManager` come (`test_certify_app_quick_check.py`); the tests of the FreeMoCap routes, app, message model and EP stay |
  | `test_start_check.py` | 42 | 26 | split: the tests of `start_check.py` come (`test_certify_app_start_check.py`); the tests of the FreeMoCap packages, values and app stay |
  | `test_unchecked_cameras.py` | 26 | 12 | split: the tests of `state.py` and the gate of the folder come (`test_certify_app_unchecked.py`); the tests of the FreeMoCap values, routes, app and tools stay |
  | `test_full_benchmark.py`, `test_ep_packs.py`, `test_recording_benchmark.py` | 16, 12, 8 | 0 | stay: the FreeMoCap packages, EP and recording benchmark |
  | `conftest.py`, `quick_check_stand_ins.py` | – | – | the fixture `camapp` and the values of the fake second app (`camapp_values.py`); the stand-ins in `certify_app_*_stand_ins.py` and the samples in `certify_app_report_file_samples.py` |

  `tools/tests/test_product_imports_no_other_app.py` fails on a moved test that still imports `freemocap`.
- The boundary of the folder stays: a relative import, the standard library, `fastapi`, `pydantic`, `httpx`,
  `psutil` or `skellycam`. A new `tools/tests/test_certify_app_boundary.py` checks it with `ast`, as the FreeMoCap test
  does, and imports no product (built; T-CERT-333).

## 6. The boundary rule [U 3] [P 9]

This rule replaces [`player.md`](player.md) 4.2 and T-PLAY-35. T-PKG-1 checks it for each package.

1. A file of a package imports only:
   - a file of its own package, by relative path inside the package folder, with the file extension;
   - another `@skellycam/*` package of its `dependencies`, by an export;
   - a peer dependency of its `package.json`;
   - in `player/main/` and in `tests/`: `electron` and `node:` modules; in `tests/`: `@playwright/test`.
2. No file of a package uses the `@/` alias or imports a file of an app.
3. The player outside `main/` and `tests/` imports no package at all (no React).
4. The files that the Node test runner loads (each `.ts` file of `player`, and the pure `.ts` files of `cameras` and
   `certify`) use only syntax that a type stripper removes (no `enum`, no `namespace`, no parameter properties), and
   use `import type` for a type.
5. App code (`skellycam-ui/src/`, `skellycam-ui/electron/`) imports a package only by its name. It never imports a
   path into `skellycam-ui/packages/`.

## 7. The cameras host interface [U 9] [P 10]

The package owns the camera state and logic. One object `CamerasHost` carries what the host gives [S3 3]. The host
gives it to the components with `<CamerasHostProvider host={...}>`, and to the thunks and listeners as the
`extraArgument` of the thunk middleware of Redux Toolkit (`configureStore({ middleware: g => g({ thunk: {
extraArgument: { cameras: host } } }) })`).

```text
CamerasHost {
  server: { detect(query, request), apply(body, signal), searchExposure(cameraIds), closeAll() }
                         // detect: the query text of POST /camera/detect, and the request as the JSON body
                         // each gives { ok, status, statusText, json() }, as a fetch Response does
  live(root): { cameraGroups, isRecording, serverPid, detectBlocked? }   // read-only host state (below)
  usePreview(): { setTile(cameraId, tile | null, canvas | null), tileTimings(), connectedCameraIds, gridCameraIds,
                  isConnected }
                         // a React hook; SkellyCam gives the values of useServer()
  useGuard(): { requestGuardedAction(label, action) }       // a React hook; SkellyCam gives useRecordingGuard()
  storageKeys: { settings: string, filterVirtual: string }   // the localStorage keys of the host (below)
  bottomLeft?(cameraId): ReactNode    // the slot of the preview tile: a layer over the image
  beforeSettings?(cameraId): ReactNode  // the slot of the camera row: first on its settings line
}
createCamerasReducer({ isServerState, isServerGone, isRecordingStopped }, storageKeys)
                         // three action matchers of the host, and its storage keys (the stored filter loads at once)
```

- **Store.** The host mounts `createCamerasReducer(...)` under the key `cameras`. The reducer reacts to three actions
  of the host in the same dispatch as today [S3 4]: the app_state message (`serverStateReceived` in SkellyCam; the
  reducer reads `state.camera_groups`, `device_changes` and `detected_changes` of its payload), the loss of the
  server (`serverDisconnected`) and the end of a recording (`stopRecording.fulfilled`). The host gives a matcher for
  each. The open state of the settings pop-out moves from the `ui` slice into `cameras`, and the `ui` slice goes. The
  package reads other host state only through `live(root)`.
- **Absent fields** [S3 15]. The app_state message of FreeMoCap `27e14cb8` has no `device_changes` and no
  `detected_changes`. When a field is absent, the reducer takes it as null: no automatic detect and no error. FreeMoCap
  adds the two fields to its message at its switch (FreeMoCap work). T-PKG-6 checks the absent fields with the fake
  host of the FreeMoCap form.
- **A blocked detect**. `detectBlocked` is true while the server of the host refuses a detect (FreeMoCap:
  while a camera check runs). The automatic rescan and the turn-off detect of the filter then wait, as they wait for a
  recording, and the end of the block sends the waiting one one time. A host with no field (SkellyCam) behaves as
  today. A block that starts between the last app_state and the request gets a refusal; the user can press Detect.
  `cameraGroups` and `camera_groups` have a type of only the fields that the module reads, so that the compiler
  checks a host with no cast.
- **Listeners.** `startCameraListeners(startListening)` starts the listeners of today (the saved settings, the
  automatic detect) on the listener middleware of the host. `startCameraRequests` stays a thunk that the camera list
  starts at its mount.
- **Types.** The package types its thunks with its own state `{ cameras: CamerasState }` and its `extraArgument`. It
  imports no `RootState` of a host.
- **Server.** SkellyCam builds `server` from `backendFetch` and `serverUrls` (the four routes `/skellycam/camera/detect`,
  `/group/apply`, `/group/exposure/auto`, `/group/close/all`). FreeMoCap builds it from its SDK. The wire types are in
  8.4.
- **Preview and guard.** These are React hooks of the host, because the values come from React contexts of the host
  (`ServerContextProvider`, `RecordingGuardProvider`) today. `setTile` also gets the canvas of the tile [S3 14]: FreeMoCap
  reads its `clientWidth` and `clientHeight` to tell the server the display size of each camera
  (`live-tiles.ts:38`, `attach(cameraId, tile, canvas)`).
- **Overlay drawing.** The skeleton overlay stays in the live transport of FreeMoCap (`live-tiles.ts`) [U 9]. The
  host gets each tile through `setTile` and sets its own `draw` option on it, as it does today. The package draws
  nothing of it.
- **The slot** [S3 5]. FreeMoCap shows the camera label, the display rate, the keypoint count and the charuco line at
  the bottom left of the image today. `CameraGridCell` renders one slot, `bottomLeft` of the host, as an absolute layer
  over the image. A slot is a member of `CamerasHost`, so that no prop goes through `CameraViewsGrid`. A cell of a
  camera with no row renders no slot, as today. A host with no `bottomLeft` gets no layer.
- **The row slot** [S3 13] [S3 17]. `CameraTreeItem` renders one slot, `beforeSettings` of the host, as the first item of
  the settings line of the camera row (the second line), before the settings, in a box that does not change the height of
  the line. A click in the slot does not open the settings of the camera. Dom asked on 2026-12-17 that the realtime icon
  goes back to the left, as upstream ([ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md)); this replaces
  the place by the gear of the retest of 2026-12-16. FreeMoCap puts its switch "use in realtime" there
  (`CameraTreeItem.tsx:63-79` of FreeMoCap `27e14cb8`) and keeps its `realtimeEnabled` state and its storage. SkellyCam
  gives no `beforeSettings`, so its row has no slot.
- **Pause** [U 9] [S3 6]. The display-only pause of
  [ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md) holds in both apps, also during live
  tracking. The package holds `isPaused` and its button, and exports `displayPauseToggled` and `selectIsPaused`. The
  host stops the stream of the preview from `selectIsPaused`, as `MainTabPanel.tsx` does today. Thus the host keeps
  the call of `setStreamPaused`. In FreeMoCap this changes the rule of FreeMoCap ADR-SF47 ("No pause"). Its item 5
  names this case: "A freeze of the display only, as skellycam ADR-V8RS describes pause, can come back as a new
  feature. It needs a new decision of the owner." 8YD2 item 9 is that decision. FreeMoCap writes its entry and changes
  its `AGENTS.md` at its switch (FreeMoCap work).
- **Saved settings.** The stored form of SkellyCam holds in both apps, under the key `storageKeys.settings` of the
  host [U 9]: `skellycam-camera-settings` and `freemocap-camera-settings`, the keys of today. FreeMoCap converts its
  old stored entries one time at its switch (FreeMoCap work).
- **Virtual-camera filter** [S3 13] [S3 18]. The package holds `filterVirtualCameras`. Its default is true: virtual
  cameras are not in the list, as in FreeMoCap today. The package stores it as a JSON boolean under
  `storageKeys.filterVirtual`: `skellycam-filter-virtual-cameras`, and `freemocap:cameras.filterVirtualCameras` (the
  FreeMoCap key and form of today, so a saved choice carries over). `detectCameras` reads the setting from the state,
  so each detect uses it: the automatic detect, the Detect button, the menu detect and the rescan after a plug-in.
  `AUTO_DETECT`, `USER_DETECT` and the rescan lose their fixed `filterVirtual: true`. The server filters by default
  (`filter_virtual: bool = True` of `POST /camera/detect`), and `detectQuery` sends no `filter_virtual` today, so the
  query adds `filter_virtual=false` when the filter is off. With the filter off, a virtual camera is a row as today:
  grey, with no tick and no settings
  ([ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md) G9).
  A change of the setting shows in the list with no press of Detect [S3 21], in both apps:
  - Turned on: the reducer removes the virtual rows at once. They have no tick and no settings, so no request goes.
  - Turned off: one detect, in the form of the automatic detect (no `user_act`, so the server holds each held camera,
    [`windows-capture.md`](windows-capture.md) 7.6 item 17). It has the locks of the Detect button: a recording or a
    running request delays it, and the camera-request listener sends it when both end, as it sends the rescan.

  The host shows
  the switch, with `selectFilterVirtualCameras` and `filterVirtualCamerasToggled`: FreeMoCap in its `SettingsModal`,
  as today; SkellyCam below the camera list in the left sidebar (`LeftSidePanelContent.tsx`), with the label "Show
  virtual cameras" (app text). Only the package writes the stored value: FreeMoCap removes its own listener of that
  key at its switch (FreeMoCap work).
- **Reset and Reset all** [S3 13] [S3 19]. The "Clear saved settings" of FreeMoCap is the "Reset all" of SkellyCam
  today, in the settings pop-out ([`camera-requests.md`](camera-requests.md) 1.8a). The user decided on 2026-12-16
  that both apps have two buttons, as SkellyCam has them today: "Reset all" asks first, then sets the defaults of each
  listed camera, applies them at once with one request, and keeps the ticks; "Reset" in the footer of the pop-out of
  one camera sets the defaults of that camera only and applies them (`resetCameraSettings([camera.id])`). The listener
  of the saved settings then writes the defaults over the stored values. This needs no new code. "Reset all" differs
  from FreeMoCap `savedSettingsCleared` in three points: it keeps the ticks (FreeMoCap ticks each camera that is not
  virtual), it sends the apply (FreeMoCap only marks a change), and it keeps a stored
  entry for each listed camera, with the defaults (FreeMoCap deletes the key). FreeMoCap can set its realtime switches
  on in a matcher of `resetCameraSettings` (FreeMoCap work).
- **Zoom and pan** [S3 13] [S3 20]. `CameraView` uses `useZoomTransform` (from FreeMoCap `27e14cb8`) on the live tile in
  both apps: the wheel zooms at the cursor (1 to 100 times), a drag pans while zoomed, two fingers pinch, a double
  click resets. The hook gives its transform as the CSS custom properties `--zoom`, `--pan-x` and `--pan-y`, and a
  class of `camera.css` applies them, because `check_ui_style.py` refuses an inline style that sets other properties.
  The hook returns `{ zoomStyle, isZoomed, cursor, containerHandlers }`: `zoomStyle` holds only the three custom
  properties, the class `camera-zoom-content` (with `zoomed` while `isZoomed`) goes on the element that zooms, and the
  classes `camera-zoom-grab` and `camera-zoom-grabbing` give the cursor. A pinch that ends at zoom 1 also sets the pan
  to 0, as the wheel does. The package exports the hook: the tiles of the FreeMoCap player (`TakeTile.tsx`,
  `ZoomableVideoTile.tsx`) import it and change to this form. At zoom 1 a drag moves the tile in the grid, as today.
  While zoomed, a drag pans and does not move the tile: the hook calls `preventDefault` on a mouse `pointerdown`, so
  Chromium sends no `mousedown` and `react-grid-layout` starts no drag. For touch, the hook does not stop the
  `pointerdown`, so the grid has `dragConfig.cancel: '.camera-zoomed'` while zoomed. T-PKG-12 checks the mouse path.
  The zoomed element holds the canvas only [S3 22]. The close and settings buttons, the search box, the error text
  with its buttons, the pause icon and the `bottomLeft` slot stay outside it, so a zoom does not scale or move them.
  The tile draws its label, its rate text, its state text and its mark on the canvas, so these zoom with the image
  (11.3). FreeMoCap shows its label in the `bottomLeft` slot, so that a zoomed tile still tells which camera it is.
  It turns off the label of the tile in `setTile`, with `tile.setOptions({ showLabel: false })` (an option of the
  player, `tile.ts`), as it sets its `draw` option there. Thus the label does not show two times.
- **The gate** [U 13]. `unchecked-gate.ts` and the window event `CAMERA_UNCHECKED_EVENT` stay as today. The gate
  declares its own types of an unchecked model and a "Not now" model, so that `cameras` imports nothing of
  `certify` [S3 7]. The host passes the models between the two packages.
- **Removed in FreeMoCap.** The auto-apply switch and "Recommend" [U 9]. SkellyCam has neither today. Section 10
  item 5 lists the other FreeMoCap camera features and the answers of the user.

## 8. Texts, CSS, tsconfig, wire types

### 8.1 Texts [U 9] [P 11]

- `cameras` owns its texts in `packages/cameras/locales/<code>-<name>.json`, one file for each of the 41 languages,
  in the i18next namespace `cameras`. The keys and their translations move out of the app locale files.
- Each language keeps the translations that it has today, and no more [S3 16]. `en` has each key of the module. Of
  the 40 other languages, 37 have 10 of the keys today and `ar`, `es` and `zh-CN` have 11. A missing key shows its
  `en` text, as today.
- The package exports `CAMERAS_LOCALES`: a loader for each language, also on `./locales` alone. The host imports
  `./locales/en-english.json` at its start and gives it to the `resources` of its i18n init, as it does its own `en`
  texts, so that the first render has them. When it loads a language, it adds the bundle of that language with
  `i18n.addResourceBundle(lang, 'cameras', texts)`. Without the `en` bundle, a missing key would show as its key name.
  The components call `useTranslation('cameras')`. i18next and react-i18next are peer dependencies.
- A key moves when a file of the module uses it, also through a key that a pure helper gives (`t(key)`): 99 keys at
  `391655f96`, 60 of them literal. A key that app code also uses moves too, and the app reads it with
  `{ ns: 'cameras' }` [S3 10]. Today that is only `settingExposure` (`RecordingInfoPanel.tsx`,
  `LeftSidePanelContent.tsx`). Step 3 counts the keys again at its start.
- Step 3 moves only the keys of the module. It deletes no other key of the app locale files, also when no file uses
  it: the keys of the English texts in code (next item) are such keys.
- The English texts in code (for example "Camera settings", "Rotate", "Resolution", "Exposure") stay in code, as
  today (11.1).
- No key of the module has a translation that only FreeMoCap has (a compare of the 41 locale files of both apps).
- `style` has no texts: its components take texts as props. `player` has no i18n (its tile takes `TileTexts`).
  `certify` keeps its English texts in code, as today.

### 8.2 CSS [P 12]

- `style`: the host imports `./styles.css` one time (5.1).
- `certify`: each component imports its own CSS file, as the certify screens do today. The host imports no CSS file
  of this package.
- `cameras`: of its own CSS, no component imports a file. `CameraViewsGrid.tsx` imports the CSS of two third-party
  packages, `react-grid-layout/css/styles.css` and `react-resizable/css/styles.css`, as it does today. Both are peers
  of `cameras` (3).
  `camera.css` loads through `App.css` (`@import './camera.css';`), in the cascade of the app. The package exports it as `./camera.css`, and the host imports it at the same place of its
  cascade, so that no rule changes its order [S3 11]. Step 3 moves the classes of `camera.css` that no module file
  uses to an app CSS file: 66 rules, now in `src/styles/camera-app.css`, which `App.css` imports right after
  `camera.css`.
- `tools/check_ui_style.py`: `[check_ui_style]` of `kit.toml` adds `skellycam-ui/packages` to `ui_roots`, changes
  `token_files`, `component_dir`, `literal_paths` and `exclude` to the new paths, and loses `copy_record`. The rules
  of the check do not change.

### 8.3 tsconfig [P 13]

- `skellycam-ui/tsconfig.json` includes `src` and `packages`. `paths` keeps `@/*` for `src` only.
- Each package has a `tsconfig.json` that extends the root file and sets `verbatimModuleSyntax`, as the player does
  today. `tsc -p packages/<name>` reports a missing `import type`.
- `tsconfig.tests.json` includes `packages/*/tests`.

### 8.4 Wire types [U 8] [P 14]

- The types of the server bodies come from the OpenAPI of the SkellyCam server, generated with the generator that
  the UI store lane of `dom/review-fixes` adds (`server-contract.ts`). No second generator.
- `certify/types.ts` becomes aliases of the generated types. A FreeMoCap-only route (EP, GPU) keeps its FreeMoCap
  type.
- A package file cannot import the generated `skellycam-ui/src/services/server/server-contract.ts`, an app file
  (section 6). Five files of `cameras` import it today. The generator `src/services/server/server-contract-gen.ts`
  (it reads `server-contract.schema.json`, which `skellycam/api/server_contract.py` gives) thus also writes the same
  text to `packages/cameras/server-contract.ts` (and at step 4 to `packages/certify/`) [S3 12]. T-PRV-76, which
  compares the generated files with the output of the generator, compares each copy. The app file stays where it is
  for the other app code.

## 9. Steps and their tests

Each step: the moves in a commit that changes no content (`git mv`), then the content changes in later commits, so
that git carries over the lines of other lanes [P 15]. Each step runs the rows of the "When to run" table that its
files match, and its new tests. Each move also changes, in the same step, each path that names a moved file: the path
filters of `.github/workflows/*.yml`, the globs of the npm test scripts, `testMatch` of the Playwright configs, the
includes of the tsconfig files, and `[check_ui_style]` of `kit.toml`. A path filter that no longer matches skips its CI
job with no error.

The UI store lane of `dom/review-fixes` adds one pure module with the grid math (tiling and drag-swap), first as
`components/playback/tile-grid.ts`. The app and `cameras` both use it. It goes to `cameras`, and the playback code of
the app (`CanvasTakePlayer.tsx`, `SyncedVideoPlayer.tsx`) imports it from there [S3 1]. The player is not its place:
the player has no dependency, and `tile-grid.ts` takes a type of `react-grid-layout`.

| Step | Moves | Waits for | New and changed tests |
|---|---|---|---|
| 1 style | the shared CSS files, `modal-window.css`, the 22 files of `ui-components/`, the icons, the two lint files → `packages/style/`; `style-copy.toml` goes; `AGENTS.md` "UI style" text and the skill `ui-style-system` name SkellyCam as the source; the two unused icons `close_icon_icon.svg` and `reset_icon.svg` go, and the Q1508 item of `open-work.md` with them; ADR-8YD2 supersedes [ADR-M8NG](../decisions/entries/M8NG-take-the-ui-style-system-from-freemocap.md) | nothing | T-PKG-1 (boundary, style part), T-PKG-2 (one version), T-PKG-3 (each export names a file that exists), T-PKG-4 (no app import into `packages/`), T-PKG-5 (a peer dependency resolves from the host with `preserveSymlinks`); the `ui-components` unit and browser tests from the new folder; `check_ui_style.py --all` gives no new finding |
| 2 player | `src/player/` → `packages/player/` | the 4 lines of `dom/review-fixes` in `tile/tile.ts` carry over (no wait) | T-PLAY-35 becomes T-PKG-1 (player part); T-PLAY-new: `onDrawn` is called once for each drawn image, mark or blank, and not for a superseded update; the `player.yml` path filter, the npm scripts and `playwright.player.config.ts` name the new folder |
| 3 cameras | the files of 5.3 → `packages/cameras/`, with their unit tests → `packages/cameras/tests/unit/`; the camera keys of the 41 locale files → `packages/cameras/locales/`; the `ui` slice goes; the browser tests, the harness pages and the bench stay in the app; the moves and the host interface first, with no change of behaviour; then one commit for each new feature of section 10 item 5, with its tests: the row slot, the virtual-camera filter, zoom and pan | the UI store lane of `dom/review-fixes` and `dom/certify-gate-on` in `dom/native-jpeg-next` (done at `391655f96`); `dom/review-fixes` `3d8440bfb` in `dom/native-jpeg-next` (it changes `CameraView.tsx` and two camera tests) | the export list made again from both apps (5.3); the camera unit tests run from the new folder by their real path (4); the camera browser tests and the bench pass with no change of behaviour; T-PKG-1 (cameras part); T-PKG-6: the components run with a fake host of the FreeMoCap form (SDK server, other storage key, other action matchers, an app_state with no `device_changes` and no `detected_changes`); T-PKG-7: `en` of the package has each key that a file of the module uses, no other locale of the package has a key that `en` does not have, and no app locale has a key of the package; T-PKG-8: the stored settings load under each storage key; T-PKG-9: the `bottomLeft` slot renders over the image, and not for a camera with no row, and the `beforeSettings` slot renders first on the settings line, and nothing with no `beforeSettings`; T-PKG-11: the filter is on with no stored value, each of the four detect paths sends the setting (`filter_virtual=false` when off), the setting loads under each `storageKeys.filterVirtual`, also the stored FreeMoCap form, a turn-on removes the virtual rows at once with no request, and a turn-off sends one detect with no `user_act`, which a recording or a running request delays until it ends; T-PKG-12: the wheel zooms at the cursor, a double click resets, a drag pans while zoomed and does not move the tile, a drag at zoom 1 moves the tile, the buttons, the search box, the error text, the pause icon and the `bottomLeft` slot keep their place and size while zoomed, and a tile with `showLabel: false` draws no label; T-REQ-197 tests the two reset buttons of the package (Reset all asks first, changes each listed camera with one request, and keeps the ticks), with one check more: after "Reset" of one camera, the desired configs of the other cameras are unchanged; T-PRV-74 and T-PRV-76 compare the package copy of `server-contract.ts` (8.4); the paths of `player.yml`, the npm scripts and the Playwright configs |
| 4 certify | **Built**: the moves, the clean-ups, the tests from FreeMoCap, the reporting switch (5.4, 5.5) and the Python tests of the folder. First one last `pull` of the two certify folders from FreeMoCap `dom/sidecars-pipelines-jpegs` (commit `e0c2dc5e` or later, not the pin `4b566483`); then `src/certify-app/` → `packages/certify/`, and FreeMoCap `freemocap-ui/src/certify-app-tests/` → `packages/certify/tests/`; `tools/certify_copy.py`, `certify-copy.toml`, the `exclude` line of `src/certify-app` in `kit.toml`, the "Certify screens" text of `AGENTS.md` and [`certify.md`](certify.md) 22.1 go | step 3 (the order of 8YD2 item 12); the generator of `dom/review-fixes` (8.4); `dom/certify-gate-on` in `dom/native-jpeg-next`, because it changes [`certify.md`](certify.md) 22 and the certify files of the app | the export list made again from both apps (5.4); the clean-ups first (5.4): one `plural`, the leaf `text-tables.ts`, the generated types; the Python tests of the folder from FreeMoCap, file by file as the table of 5.5 says (built: T-CERT-417 to T-CERT-541); T-PKG-1 (certify part) replaces T-CERT-334; T-PKG-10: no import cycle among the files of a package; the 66 tests from FreeMoCap (42 unit, 24 component) run with `npm run test:certify`; T-PKG-13: the reporting switch in the unit and component tests: with `reporting_enabled` not `true`, the button has no count of reports to file and keeps its progress, its camera mark and its host, and the dialog has no reports section, no full benchmark, no report pop-up and only "Continue"; with `true`, each part shows as before; T-PKG-14: the browser tests of the switch in the SkellyCam app (its `SkellycamCertifyApp`, its store and the snapshot of its connection slice) and in a host of the FreeMoCap form (three packages, `startOptions`, `pairLabel`, `beforeStartCheck`, `extraSections`): off: the hidden parts are absent, no request goes to `/certify/hand_in*` or `/certify/full_benchmark*`, and "Run quick checks" and "Check now" send their requests; on: the parts show and the dialog reads the hand-in list and the plan of the full benchmark; the new `tools/tests/test_certify_app_boundary.py` replaces T-CERT-333 (built); T-CERT-330 to T-CERT-332 and T-CERT-335 to T-CERT-337 go with the copy tool; T-CERT-338 names `skellycam.certify_app` in place of the copy; T-CERT-411 and T-CERT-412 (built): with `SKELLYCAM_CERTIFY_VALUES` set to a test module, `current()` returns the app of that module, also in a spawn child, and with a module that does not import, `current()` raises (5.5) |
| 5 Python | nothing moves or changes name [U 11] | step 4 | a list in [`host-api.md`](host-api.md) of the modules that FreeMoCap product code imports, and a test (section 10 item 3) |

## 10. Answers of the user that shape the steps

1. The unchecked-camera pop-up [U 13]: `UncheckedCameraDialog` runs a certify check (`requestStartCheck`,
   `useCheckWatch`, `useCertifyApp`), and `cameras` may depend only on `style` and `player` [U 3]. Thus `cameras`
   keeps the gate (the refusal, "Not now", the event), `certify` keeps the dialog, and the host mounts it.
2. The two lint files [U 14]: `style` exports them (5.1), and each app config imports them.
3. The Python list [U 15]: a SkellyCam test cannot read the FreeMoCap code
   ([ADR-VE43](../decisions/entries/VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md), "Alternatives
   rejected"). Thus the list is one fenced block in `host-api.md` that a program can read. SkellyCam checks that each
   listed module imports. FreeMoCap checks that each `skellycam` import of its product code is in the list of its
   pinned SkellyCam checkout.
4. The baseline lane [U 16]: after step 1, one lane adds the five missing colour tokens to `style` and removes the 14
   findings of the baseline. It also fixes the 6 findings of the four app files that `exclude` of `[check_ui_style]`
   names as a shortcut since step 1, and removes those four lines [P 16].
5. The camera module [U 9]. The whole module moves, with the SkellyCam build as the base and the same look. FreeMoCap
   switches in one step. The display-only pause holds in both apps, also during live tracking (7). A change applies at
   once: the auto-apply switch and "Recommend" of FreeMoCap go. The package owns its texts and translations (8.1).
   The preview cell is in `cameras` [U 4]. FreeMoCap keeps the skeleton overlay and the charuco line, through the
   slot of the cell (7). The rotation selector goes in the package (5.3).

   FreeMoCap `27e14cb8` has camera features that SkellyCam does not have. The answers of 8YD2 do not name them. The
   user answered on 2026-12-16 [S3 13]: each stays, and the ones that SkellyCam does not have go in the package for
   both apps.

   | FreeMoCap feature | SkellyCam today | Where in FreeMoCap | Answer of the user | In the package |
   |---|---|---|---|---|
   | A per-camera switch "use in realtime"; the realtime pipeline takes only those cameras | none | `CameraTreeItem.tsx:63-79`, `realtime-thunks.ts:43` | keep it, with one more slot in the camera row and its state in FreeMoCap (FreeMoCap `freemocap-ui` ADR-XAK5) | the `beforeSettings` slot (7) |
   | A setting "filter virtual cameras" | none: detect always filters virtual cameras | `SettingsModal.tsx:198`, `cameras-slice.ts:34` | keep it, and SkellyCam gets it too: "I want to be able to exclude virtual cameras from the list" | the filter (7) |
   | "Clear saved settings" | "Reset all" in the settings pop-out | `savedSettingsCleared`, `clearPersistedCameraSettings` | keep it, and SkellyCam gets it too | "Reset all" (7) |
   | Zoom and pan on the live tile | none, in `camera-views` and in the player | `CameraView.tsx:35`, `hooks/useZoomTransform.ts` | keep it in the package, and SkellyCam gets it too | `useZoomTransform` (7) |

   "Copy settings to all cameras" is in both apps (SkellyCam `CameraGridSettingsModal.tsx:181`, `configCopiedToAll`).
   The capture format is a text of the camera row in both apps, not a setting.

   The menu actions, the keyboard shortcuts, the welcome tutorial and the error banner of FreeMoCap stay in FreeMoCap.
   They call the exports of the package.

## 11. Not built, not verified, weak points

### 11.1 Not built

- The wire types of `@skellycam/certify` (8.4). `types.ts` is still written by hand: the contract of
  `skellycam/api/server_contract.py` gives `certification` as `dict[str, Any]` and has no body of a certify route.
  The generator can write `packages/certify/server-contract.ts` only after `ServerContract` names the shapes of the
  certify state and routes.
- No CI job runs `tsc -p packages/player` (no job ran it for `src/player` either). A CI change adds it to
  `frontend-typecheck.yml`.
- The English texts in the code of the camera module (for example "Resolution", "Exposure", "Rotate", "Camera
  settings"). FreeMoCap shows its camera texts translated in 40 languages today (for example `resolution`,
  `exposure`, `framerate`, `connectCameras`, `cameras`, `manual`, `width`, `height`). The SkellyCam locale files have
  the same keys with 40 translations. After the switch, a FreeMoCap user in another language sees English in these
  places. The fix uses the keys that exist. It changes what SkellyCam shows, so it is a change of its own after step
  3, not a part of the move commits (8.1).
- `TRANSLATING.md` and the page `translating.mdx` of `skellycam-docs` (in `en`, `ar`, `es` and `zh-CN`) say that all
  UI texts are in `skellycam-ui/src/i18n/locales/`. Since step 3, the camera texts are in
  `skellycam-ui/packages/cameras/locales/`. A docs change adds that folder.

### 11.2 Not verified

- [NV] Touch pinch and touch pan on the live tile, and the `cancel` selector of the grid drag for touch: no test runs
  a touch path.

- [NV] Linux and macOS CI with the linked packages.
- [NV] An electron-builder package with the linked packages. In dev, Vite pre-bundles a linked package, so an edit of
  a package needs a restart of the dev server.
- The Vite dev server, the Vite build, `tsc` and the esbuild test bundles of FreeMoCap with `@skellycam/style` and
  `@skellycam/player`, with one React: verified on Windows by FreeMoCap at its switch (its commits `42b161cc` and
  `84d997cc`). [NV] on Linux and macOS.

### 11.3 Weak points

- The turn-off detect of the virtual-camera filter and the rescan run only while the camera list is shown, because
  `startCameraRequests` starts at its mount. A host that shows the switch on another screen gets the detect when the
  list shows again.
- A rescan (`new_only`) can get the cached list of the server when another client already covered the change
  (`camera_router.py`). That list follows the filter of the other detect. This is the server of today.


- The tile draws its texts (label, rate text, state text, mark) on the canvas, so a zoom scales them with the image and
  can move them out of the view. FreeMoCap has its texts as DOM over the image today (FreeMoCap `freemocap-ui`
  ADR-PKC9), so they do not zoom. A move of the tile texts out of the canvas would remove this; no step does it.
- Zoom scales the drawn image with CSS. The display size that FreeMoCap sends to the server comes from `clientWidth`
  and `clientHeight` of the canvas (7), and a CSS transform does not change them. Thus a zoomed tile shows an image of
  the unzoomed size, scaled up, as in FreeMoCap today.

- T-PKG-1 lets one CSS url through: `../images/splashmodal_art.webp` in `style/styles/components.css`. The host serves
  the file from its `public/images/` folder, so the package does not hold all of its files
  ([ADR-GHX0](../decisions/entries/GHX0-choices-of-step-2-of-the-shared-packages.md) item 2).
- `undefined-token` of `tools/check_ui_style.py` takes its definitions from the UI files that are not excluded, plus
  the files of the run. A token that only an excluded file defines thus passes or fails by the batch of files that
  pre-commit gives to one run. The tool is staged as the kit unit "UI style", and FreeMoCap has the same tool, so a
  fix goes to both.
- The certify package holds FreeMoCap words and values (the EP and GPU reason texts, the `blender` label and
  `package === 'freemocap'` in `full-benchmark.ts`), as the shared folder does today (5.4). A host value in
  `CertifyAppValues` would remove them. No step does this.
- `SKELLYCAM_CERTIFY_VALUES` is read only when `current()` first runs in a process. A host that sets it after the first
  use keeps the old values in that process (5.5).
- A host that forgets `SKELLYCAM_CERTIFY_VALUES` gets no error: its reports go to the data folder of SkellyCam, under
  the name of SkellyCam. `current()` cannot see this. At its switch, FreeMoCap adds a test that `current().name` is
  `freemocap` in the process and in a spawn child (5.5).
- Two copies of `server-contract.ts` (the app and `cameras`, and at step 4 `certify`) are the same generated text
  (8.4). Only T-PRV-76 keeps them equal.
- `errorDetail` reads the error body of the SkellyCam server. It moves into `cameras`, so the recording thunks and
  the error boundary of the app import it from `@skellycam/cameras` (5.3), although they are not camera code.
