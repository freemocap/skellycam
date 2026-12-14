# EK6H — Choices of the second UI clean-up lane

**Status:** proposed, 2026-12-10 (UI lane, Q1484 of [ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md)).

## Decision

1. The lane deletes the ten source files of `skellycam-ui/` that no entry reaches and that no spec keeps:
   `ConnectionSettingsModal.tsx`, `camera-view-settings-overlay/ImageScaleSlider.tsx`,
   `recording-subcomponents/BaseRecordingDirectoryInput.tsx`, `recording-subcomponents/FullRecordingPathPreview.tsx`,
   `ui-components/HeaderPanel.tsx`, `ui-components/SettingsModal.tsx`, `ui-components/ThemeToggle.tsx`,
   `demos/ipc.ts`, `demos/node.ts` and `hooks/useAppUrls.ts`.
   The app does not change: no live file renders or imports them.
2. The lane deletes the six i18n keys that only the deleted files used, in each of the 41 locale files: `appName`,
   `helpTranslate`, `languageSettings`, `switchToDark`, `switchToLight` and `toggleTheme`. No test reads them.
3. No test reaches a deleted file. The lane deletes no test.
4. These unreached files stay:
   - `camera-views/ResizableCameraView.tsx`. `specs/preview-4b.md` 5.6 says that it stays.
   - `vite-env.d.ts` (a type declaration) and `player/tsconfig.json` (a config).
   - The icons `import_icon.svg` and `importvideos_icon.svg`. `icons.css` points to them with a wrong name
     (`import-icon.svg`, `importVideos_icon.svg`). This is a fault of a live file, not dead code.
   - The icons `close_icon_icon.svg`, `reset_icon.svg` and `react.svg`. They are assets, not code.
   - `vite.config.flat.txt`. It is an old copy of a config, outside `src/`.
5. The translation indicator switch was only in the deleted `SettingsModal.tsx`. No spec states it. The reducer
   `showTranslationIndicatorToggled` stays in the live settings slice.
6. The table of `specs/preview-4b.md` 5.6 and the tree of `skellycam-ui/README.md` stop naming the deleted files as
   existing.

## Reason

The user decided the lane (Q1484). The proof by the import graph, as in
[ADR-KK0S](KK0S-choices-of-the-ui-clean-up-lane.md), keeps the deletion safe. No deleted control was mounted, so a
user loses nothing. The live `ServerConnectionStatus.tsx`, `RecordingPathTreeItem.tsx`, `WelcomeModal.tsx` and the
menu (`toggle-theme`) give the connection controls, the folder pick, the language switch and the theme toggle. No
live file gives these controls of the deleted files: the Donate button, the "Help translate" link, the switch of
the translation indicator, the image scale slider, the typed base folder and the open-folder button of the path
preview. The theme toggle is only in the Electron menu.

## Evidence

A script in the session scratchpad builds the import graph from `index.html` (`src/main.tsx`), `electron/main/index.ts`,
`electron/preload/index.ts`, the harness main, preload and four pages, the globs of the `package.json` test scripts,
the `testMatch` of the two Playwright configs and the two Vite configs. It follows `import`, `export ... from`, dynamic
`import()`, `require`, `new URL(..., import.meta.url)`, CSS `url()` and string paths of source files. Of 412 tracked
files in `src/` and `electron/`, 18 are unreached. A search of each name in the repository finds no user outside the
deleted files, other than the spec row and the README lines of decision 6.

## Open work

None.
