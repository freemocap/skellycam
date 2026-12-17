# H3MQ — Choices of the spec step of step 4 (certify) of the shared packages

**Status:** proposed, 2026-12-16 (agent of the lane `dom/shared-ui-package`, the spec step of step 4 of
[ADR-8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md); choices under the rule of the user for a choice that
the answers do not cover, FreeMoCap ADR-9KFC, Q28).

## Decision

1. The export list of `@skellycam/certify` is the names that the app code of SkellyCam and FreeMoCap imports today
   (`specs/shared-packages.md` 5.4). It adds `CertificationButton`, `appLocked`, `isLocalHost`, `megabytes`,
   `requestQuickCheckCancel`, `NotNowModel` and seven texts to the draft list. It drops `StartCheckSection`,
   `FullBenchmarkSection`, `ReportMarkdown`, `useCheckWatch`, `useHandIn`, `REASON_TEXT` and `plural`, which no app
   imports.
2. The tests of the shared screens come from FreeMoCap `freemocap-ui/src/certify-app-tests/` into
   `packages/certify/tests/`, with the source. They import the package files by relative path. The plain text tables
   and the one `plural` go to one leaf file `text-tables.ts`, which ends the two import cycles through `texts.ts`.
   T-PKG-10 fails on an import cycle among the files of a package.
3. `current()` of `skellycam/certify_app/app.py` takes the module of the values from the environment variable
   `SKELLYCAM_CERTIFY_VALUES` when it is set, and else from `<root>.certify_values` as today. FreeMoCap sets it to
   `freemocap.certify_values` in `freemocap/__init__.py`. A variable that names a module that does not import makes
   `current()` raise, with no fall back. `INTERFACE_VERSION` becomes 4. A forgotten variable is silent: this is a
   weak point (11.3), and FreeMoCap adds a test of `current().name` in the process and in a spawn child at its switch.
4. A new `tools/tests/test_certify_app_boundary.py` checks the import boundary of `skellycam/certify_app/` with `ast`.
   It replaces T-CERT-333 when the copy tool goes.
5. Step 4 waits for step 3 (the order of 8YD2 item 12), the generator of `dom/review-fixes` (8.4) and
   `dom/certify-gate-on` in `dom/native-jpeg-next`. It makes the export list again from both apps at its start.
6. The Python tests of the folder come from FreeMoCap `freemocap/tests/` with it: a test that needs only the folder,
   the standard library, the test packages and `skellycam`, with a fake second app. A test of the values, checks or
   routes of FreeMoCap stays. The table of 5.5 names each file. FreeMoCap deletes its copy only after SkellyCam has
   it.
7. An empty `SKELLYCAM_CERTIFY_VALUES` counts as no variable: `current()` then imports `<root>.certify_values`.
8. The Python lane of step 4 keeps T-CERT-333 as the ID of `tools/tests/test_certify_app_boundary.py`. T-CERT-334
   stays as a row that points to T-PKG-1. The rows of T-CERT-330 to T-CERT-332 and T-CERT-335 to T-CERT-337 go.
9. The moved tests get one ID each, T-CERT-417 to T-CERT-541, and keep their FreeMoCap names after the ID. The fake
   second app is `skellycam/tests/certify/camapp_values.py` with the fixture `camapp`, which also sets
   `SKELLYCAM_CERTIFY_VALUES` for a spawn child. The store of another package is a stand-in.
10. A FreeMoCap test whose subject is a FreeMoCap value, check, route, message model or package stays. 125 of the 178
    test functions of the seven split or moved files came (the table of 5.5).
11. The Python lane changes [ADR-VE43](VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md) to
    `superseded by 8YD2`, because it removes the copy tool and renames `specs/certify.md` 22.1.

## Reason

- 1, 2: facts read at FreeMoCap `dom/sidecars-pipelines-jpegs` `e0c2dc5e` and SkellyCam `f6cf06fb2` by a read-only
  agent of the supervisor:
  - The FreeMoCap imports are in `AppContent.tsx`, `BasePanelLayout.tsx`, `certify-app-values.tsx`,
    `UncheckedCameraPrompt.tsx`, `RecordingControlPanel.tsx`, `quick-check-panel.tsx`, `RecordingPlaybackSession.tsx`,
    `useKeyboardShortcuts.ts`, `useMenuActions.ts`, `model-files.ts` and `execution-providers.ts`.
  - The cycles are `texts.ts` → `start-check.ts` → `texts.ts` and `texts.ts` → `full-benchmark.ts` → `texts.ts`.
  - The three `plural` copies have the same text and are not exported.
- 2, 6: the owner of the code keeps its tests. With the tests in the package, the export list holds only the names of the
  apps.
- 3: `current()` reads the root package of its own module. In FreeMoCap, which imports `skellycam.certify_app`, that
  root is `skellycam`. Then the checks of FreeMoCap would use the name, the data folder and the packages of SkellyCam.
  A spawn child of a check imports the values again on its first use, and it gets the environment of its parent.
  `freemocap/__init__.py` also runs for `freemocap.certify()` from a script with no server, and in each spawn child
  that loads a FreeMoCap job. The supervisor "Skellycam test coordination" chose this place, and the rule that a bad
  module raises.
- 5: `specs/certify.md` 22, which step 4 rewrites, and the certify files of the app change in `dom/certify-gate-on`.
  Its owner agreed to a spec step that changes only `specs/shared-packages.md` and this entry until it merges.

## Alternatives rejected

- 3: FreeMoCap calls `configure()` at start. A spawn child does not run that call, so it reads the values of
  SkellyCam.
- 3: FreeMoCap keeps a copy of `skellycam/certify_app/` in `freemocap/certify_app/`, in the other direction. The
  reason of 8YD2 is to end the copies and their copy tools.
- 3: an entry point of `importlib.metadata`. A FreeMoCap environment installs both apps, so two entry points match.
- 1: export the internals that the FreeMoCap tests import. The list would grow by about 30 names that no app uses.
