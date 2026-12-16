# Shared packages specification: the UI packages that SkellyCam owns and FreeMoCap imports

Status: draft 1, 2026-12-15. Not built. The decisions of the user are in
[ADR-8YD2](../decisions/entries/8YD2-decisions-of-the-user-on-the-shared-packages.md) (marked **[U n]**, item n).
The choices of the agent are in
[ADR-7K7K](../decisions/entries/7K7K-choices-of-the-design-of-the-shared-packages.md) (marked **[P n]**). They are
proposed. The choices of the spec step of step 4 are in
[ADR-H3MQ](../decisions/entries/H3MQ-choices-of-the-spec-step-of-step-4-certify.md) (marked **[S4 n]**), also
proposed. Base: `dom/native-jpeg-next` at `1c0cdd808`.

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
  "exports": { ".": "./index.ts" },
  "dependencies": { "@skellycam/style": "file:../style", "@skellycam/player": "file:../player" },
  "peerDependencies": { "react": "19.3.1", "react-dom": "19.3.1" }
}
```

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
  ([ADR-GHX0](../decisions/entries/GHX0-choices-of-step-2-of-the-shared-packages.md) item 1). The form for `cameras`
  is open (11.1).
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

The final list comes with the spec step of step 3, after the UI store lane of `dom/review-fixes` and
`dom/certify-gate-on` merge (section 9). The draft:

| Export | For |
|---|---|
| `.` (`index.ts`) | The camera list (`CameraConfigSidebarPanel`), the settings panel and pop-out, the grid (`CameraViewsGrid`), the preview cell (`PreviewCell`) with the rotation selector, the settings overlay; `camerasReducer`, its actions and selectors; the thunks; the pure helpers (`camera-labels`, `camera-state`, `camera-updates` and the other pure files); `CamerasHostProvider` and the host types; `CAMERAS_LOCALES`; the wire types of the camera routes |

### 5.4 `@skellycam/certify` [U 8] [P 8] [S4 1] [S4 2]

| Export | For |
|---|---|
| `.` (`index.ts`) | The screens: `CertificationDialog`, `CertificationButton`, `UncheckedCameraDialog`. The host values: `CertifyAppProvider`, `CertifyAppValues`. The helpers: `appLocked`, `isLocalHost`, `megabytes`, `requestQuickCheckCancel`. The texts: `CERTIFICATION_TEXT`, `QUICK_CHECK_TEXT`, `COMMON_REASON_TEXT`, `certifyTexts`, `quickCheckProgressText`, `quickCheckResultText`, `reasonText`, `withReason`. The types: `NotNowModel`, `CertifyState`, `HandInList`, `PackagePlan`, `ReportFile`, `SendOutcome` |

- The list is the names that the app code of the two apps imports (FreeMoCap `dom/sidecars-pipelines-jpegs` at
  `e0c2dc5e`, SkellyCam at `f6cf06fb2`), and no more. A name joins the list only when the code of an app imports it.
  `dom/certify-gate-on` and later work can change these imports, so step 4 makes the list again from both apps at
  its start.
- The tests of the shared screens are in FreeMoCap `freemocap-ui/src/certify-app-tests/` today. SkellyCam has none.
  They come to `packages/certify/tests/` at step 4 and import the files of the package by relative path, so the list
  holds no name that only a test uses.
- `certify-app-values.tsx` and `UncheckedCameraPrompt.tsx` stay in each app [U 8] [U 13].
- **One `plural`.** Today `certification-hand-in.ts`, `full-benchmark.ts` and `start-check.ts` each hold the same
  private `plural`.
- **One place for the result texts, with no import cycle.** Today `texts.ts` imports the text tables of
  `certification-hand-in.ts`, `start-check.ts` and `full-benchmark.ts`, and the last two import `texts.ts`: two
  cycles. The plain tables (`CERTIFICATION_TEXT`, `CAMERA_NOT_CHECKED`, `START_CHECK_TEXT`, `CAMERA_REASON_TEXT`,
  `STATUS_TEXT`, `FULL_BENCHMARK_TEXT`, `QUICK_CHECK_TEXT`, `COMMON_REASON_TEXT`, `REASON_TEXT`) and the one `plural`
  go to one leaf file `text-tables.ts` that imports only `types.ts`. The other files import the tables from it.
- The five `@/components/ui-components/*` imports become imports of `@skellycam/style`. The five re-export files of
  the app go (5.1).
- The wire types: 8.4.
- The shared files hold some FreeMoCap words and values, for example the EP and GPU reason texts and
  `package === 'freemocap'` in `full-benchmark.ts`. They are texts and wire values, not imports, and they stay as
  today (11.3).
- `check_ui_style.py` reads the package. Without the exclude, the 17 files of `src/certify-app/` give 0 findings
  (measured at `f6cf06fb2`).

### 5.5 The certify server code [U 8] [U 11] [S4 3] [S4 4] [S4 6]

- `skellycam/certify_app/` keeps its place and its name. SkellyCam holds the original. FreeMoCap imports
  `skellycam.certify_app` in place of its `freemocap/certify_app/` at its switch (FreeMoCap work).
- The last `pull` brings the two changed files of FreeMoCap `e0c2dc5e`: `quick_check.py` (`StartRefused` is an
  `HTTPException`) and `quick_check_router.py` (no conversion in each route). The 17 UI files are equal at that commit.
- **The values of the host.** `current()` takes the module of the values from the environment variable
  `SKELLYCAM_CERTIFY_VALUES` when it is set, and else from `<root>.certify_values` as today. FreeMoCap sets it to
  `freemocap.certify_values` in `freemocap/__init__.py`: `freemocap.certify()` and the report functions also run from
  a script with no server, and each spawn child that loads a FreeMoCap job imports that file. A spawn child also gets
  the environment of its parent. `configure()` stays for the tests. Without the variable, FreeMoCap would get the
  values of SkellyCam, because the root package of the folder is then `skellycam`.
- When the variable names a module that does not import, `current()` raises. It does not fall back to
  `<root>.certify_values`.
- A frozen build holds the values module as a hidden import, because `current()` imports it by name. `skellycam.spec`
  has `skellycam.certify_values`. The FreeMoCap build adds `freemocap.certify_values` (FreeMoCap work).
- `INTERFACE_VERSION` becomes 4, because `current()` changes.
- **The tests of the folder** go with it [S4 6]. A test comes to `skellycam/tests/certify/` when it needs only
  the folder, the standard library, the test packages and `skellycam`, with a fake second app in place of
  `freemocap.certify_values`. A test of the values, the checks or the routes of FreeMoCap stays in FreeMoCap.
  FreeMoCap deletes its copy of a test only after SkellyCam has it. The files of FreeMoCap `freemocap/tests/` at
  `e0c2dc5e`:

  | File | Tests | Plan |
  |---|---|---|
  | `test_certify_app_second_app.py` | 8 | comes: the folder with a fake second app |
  | `test_certify_relay.py` | 26 | comes, except a test that needs the values of FreeMoCap |
  | `test_certify_report_file.py` | 45 | split: the tests of `report_file.py` come; the tests of `freemocap.system.certify` stay |
  | `test_crash_record.py` | 7 | split: the tests of `crash_record.py` come; the tests of the FreeMoCap checks stay |
  | `test_quick_check.py` | 24 | split: the tests of `quick_check.py` and `quick_check_router.py` come; the tests of the FreeMoCap routes and app stay |
  | `test_start_check.py` | 42 | split: the tests of `start_check.py` come; the tests of the FreeMoCap packages and values stay |
  | `test_unchecked_cameras.py` | 25 | split: the tests of `state.py` and the gate of the folder come; the tests of the FreeMoCap pipeline and app stay |
  | `test_full_benchmark.py`, `test_ep_packs.py`, `test_recording_benchmark.py` | 16, 12, 8 | stay: the FreeMoCap packages, EP and recording benchmark |
  | `conftest.py` | – | the fixtures that the moved tests use come with them |

  `tools/tests/test_product_imports_no_other_app.py` fails on a moved test that still imports `freemocap`.
- The boundary of the folder stays: a relative import, the standard library, `fastapi`, `pydantic`, `httpx`,
  `psutil` or `skellycam`. A new `tools/tests/test_certify_app_boundary.py` checks it with `ast`, as the FreeMoCap test
  does, and imports no product.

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

The package owns the camera state and logic. The host gives four things. One object `CamerasHost` carries them. The
host gives it to the components with `<CamerasHostProvider host={...}>`, and to the thunks as the
`extraArgument` of the thunk middleware of Redux Toolkit (`configureStore({ middleware: g => g({ thunk: {
extraArgument: { cameras: host } } }) })`).

```text
CamerasHost {
  server: { detect(request), apply(body), searchExposure(cameraIds), closeAll() }   // each gives { ok, status, json }
  live(root): { cameraGroups, isRecording }       // read-only host state, from the app_state message
  preview: { setTile(cameraId, tile | null), tileTimings(cameraId), setStreamPaused(paused) }
  storageKey: string                              // 'skellycam-camera-settings' or 'freemocap-camera-settings'
}
PreviewCell slots: topRight?, bottomLeft?, below?  // React nodes; FreeMoCap puts the charuco line and the overlay stats in `below`
```

- **Store.** The host mounts `camerasReducer` under the key `cameras`. The open state of the settings pop-out moves
  from the `ui` slice into `cameras`. The package reads host state only through `live(root)`.
- **Server.** SkellyCam builds `server` from `backendFetch` and `serverUrls`. FreeMoCap builds it from its SDK. The
  wire types come from the OpenAPI of the SkellyCam server (section 8.4).
- **Overlay drawing.** The skeleton overlay stays in the live transport of FreeMoCap (`live-tiles.ts`), which draws on
  the tile canvas today. The cell gives only the DOM slots.
- **Pause.** The display-only pause of [ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md) holds in both apps, also during live tracking [U 9]. The
  package calls `preview.setStreamPaused`.
- **Saved settings.** The stored form of SkellyCam holds in both apps, under the key of the host [U 9]. FreeMoCap
  converts its old stored entries one time at its switch (FreeMoCap work).
- **Removed in FreeMoCap.** The auto-apply switch and "Recommend" [U 9]. SkellyCam has neither today.

## 8. Texts, CSS, tsconfig, wire types

### 8.1 Texts [U 9] [P 11]

- `cameras` owns its texts in `packages/cameras/locales/<code>-<name>.json`, one file for each of the 41 languages,
  in the i18next namespace `cameras`. The keys and their translations move out of the app locale files.
- The package exports `CAMERAS_LOCALES`: a loader for each language. The i18n loader of the host calls
  `i18n.addResourceBundle(lang, 'cameras', texts)` for the language that it loads. The components call
  `useTranslation('cameras')`. i18next and react-i18next are peer dependencies.
- `style` has no texts: its components take texts as props. `player` has no i18n (its tile takes `TileTexts`).
  `certify` keeps its English texts in code, as today.

### 8.2 CSS [P 12]

- `style`: the host imports `./styles.css` one time (5.1).
- `cameras` and `certify`: each component imports its own CSS file, as the certify screens do today. The host
  imports no CSS file of these packages.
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

## 9. Steps and their tests

Each step: the moves in a commit that changes no content (`git mv`), then the content changes in later commits, so
that git carries over the lines of other lanes [P 15]. Each step runs the rows of the "When to run" table that its
files match, and its new tests. Each move also changes, in the same step, each path that names a moved file: the path
filters of `.github/workflows/*.yml`, the globs of the npm test scripts, `testMatch` of the Playwright configs, the
includes of the tsconfig files, and `[check_ui_style]` of `kit.toml`. A path filter that no longer matches skips its CI
job with no error.

The UI store lane of `dom/review-fixes` adds one pure module with the grid math (tiling and drag-swap), first as
`components/playback/tile-grid.ts`. The app and `cameras` both use it. The spec step of step 3 decides its package.

| Step | Moves | Waits for | New and changed tests |
|---|---|---|---|
| 1 style | the shared CSS files, `modal-window.css`, the 22 files of `ui-components/`, the icons, the two lint files → `packages/style/`; `style-copy.toml` goes; `AGENTS.md` "UI style" text and the skill `ui-style-system` name SkellyCam as the source; the two unused icons `close_icon_icon.svg` and `reset_icon.svg` go, and the Q1508 item of `open-work.md` with them; ADR-8YD2 supersedes [ADR-M8NG](../decisions/entries/M8NG-take-the-ui-style-system-from-freemocap.md) | nothing | T-PKG-1 (boundary, style part), T-PKG-2 (one version), T-PKG-3 (each export names a file that exists), T-PKG-4 (no app import into `packages/`), T-PKG-5 (a peer dependency resolves from the host with `preserveSymlinks`); the `ui-components` unit and browser tests from the new folder; `check_ui_style.py --all` gives no new finding |
| 2 player | `src/player/` → `packages/player/` | the 4 lines of `dom/review-fixes` in `tile/tile.ts` carry over (no wait) | T-PLAY-35 becomes T-PKG-1 (player part); T-PLAY-new: `onDrawn` is called once for each drawn image, mark or blank, and not for a superseded update; the `player.yml` path filter, the npm scripts and `playwright.player.config.ts` name the new folder |
| 3 cameras | the camera slice, the camera components, `camera.css`, the camera keys of the locale files, the unchecked gate → `packages/cameras/` | the UI store lane of `dom/review-fixes` and `dom/certify-gate-on` in `dom/native-jpeg-next` | the camera unit and browser tests from the new folder; T-PKG-6: the components run with a fake host that has the FreeMoCap form (SDK server, other storage key); T-PKG-7: each locale has the keys of `en`; T-PKG-8: the stored settings load under each key; T-PKG-9: the slots of the cell render |
| 4 certify | first one last `pull` of the two certify folders from FreeMoCap `dom/sidecars-pipelines-jpegs` (commit `e0c2dc5e` or later, not the pin `4b566483`); then `src/certify-app/` → `packages/certify/`, and FreeMoCap `freemocap-ui/src/certify-app-tests/` → `packages/certify/tests/`; `tools/certify_copy.py`, `certify-copy.toml`, the `exclude` line of `src/certify-app` in `kit.toml`, the "Certify screens" text of `AGENTS.md` and [`certify.md`](certify.md) 22.1 go | step 3 (the order of 8YD2 item 12); the generator of `dom/review-fixes` (8.4); `dom/certify-gate-on` in `dom/native-jpeg-next`, because it changes [`certify.md`](certify.md) 22 and the certify files of the app | the export list made again from both apps (5.4); the clean-ups first (5.4): one `plural`, the leaf `text-tables.ts`, the generated types; the Python tests of the folder from FreeMoCap, file by file as the table of 5.5 says; T-PKG-1 (certify part) replaces T-CERT-334; T-PKG-10: no import cycle among the files of a package; the new `tools/tests/test_certify_app_boundary.py` replaces T-CERT-333; T-CERT-330 to T-CERT-332 and T-CERT-335 to T-CERT-337 go with the copy tool; T-CERT-338 names `skellycam.certify_app` in place of the copy; T-CERT-new: with `SKELLYCAM_CERTIFY_VALUES` set to a test module, `current()` returns the app of that module, also in a spawn child, and with a module that does not import, `current()` raises (5.5) |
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

## 11. Not built, not verified, weak points

### 11.1 Not built

- The Node test runner and the pure `.ts` files of `cameras`: Node needs the real path for type stripping (4), and
  React must resolve from the host. Step 3 decides the form before its spec step. The certify tests that come from
  FreeMoCap at step 4 use the same form.
- No CI job runs `tsc -p packages/player` (no job ran it for `src/player` either). A CI change adds it to
  `frontend-typecheck.yml`.

### 11.2 Not verified

- [NV] Linux and macOS CI with the linked packages.
- [NV] The Vite dev server and an electron-builder package with the linked packages. In dev, Vite pre-bundles a
  linked package, so an edit of a package needs a restart of the dev server.

### 11.3 Weak points

- T-PKG-1 lets one CSS url through: `../images/splashmodal_art.webp` in `style/styles/components.css`. The host serves
  the file from its `public/images/` folder, so the package does not hold all of its files
  ([ADR-GHX0](../decisions/entries/GHX0-choices-of-step-2-of-the-shared-packages.md) item 2).
- `undefined-token` of `tools/check_ui_style.py` takes its definitions from the UI files that are not excluded, plus
  the files of the run. A token that only an excluded file defines thus passes or fails by the batch of files that
  pre-commit gives to one run. `App.css` gives `--update-progress` a default for this reason, while `UpdateBanner.tsx`
  is excluded ([ADR-7K7K](../decisions/entries/7K7K-choices-of-the-design-of-the-shared-packages.md) item 16). The tool
  is staged as the kit unit "UI style", and FreeMoCap has the same tool, so a fix goes to both.
- The certify package holds FreeMoCap words and values (the EP and GPU reason texts, the `blender` label and
  `package === 'freemocap'` in `full-benchmark.ts`), as the shared folder does today (5.4). A host value in
  `CertifyAppValues` would remove them. No step does this.
- `SKELLYCAM_CERTIFY_VALUES` is read only when `current()` first runs in a process. A host that sets it after the first
  use keeps the old values in that process (5.5).
- A host that forgets `SKELLYCAM_CERTIFY_VALUES` gets no error: its reports go to the data folder of SkellyCam, under
  the name of SkellyCam. `current()` cannot see this. At its switch, FreeMoCap adds a test that `current().name` is
  `freemocap` in the process and in a spawn child (5.5).
