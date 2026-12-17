# QT64 — Choices of the stop-answer lane: null statistics of a stop in the UI, and no state text for `adjusting`

**Status:** absorbed into [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/preview-4b.md#510-the-server-contract`](../../specs/preview-4b.md#510-the-server-contract), 2026-12-16 (commit to dom/review-fixes; was accepted, 2026-12-16 (user, CR37); was proposed, 2026-12-16 (lane `stop-answer`, CR20 answer a) and CR21 of the user)).

## Decision

1. The stop response keeps its JSON and the router model `StopRecordingResponse` keeps `float`, so `/openapi.json`
   keeps each byte. `skellycam/api/server_contract.py` gets its own closed `StopRecordingResponse` and `StatsSummary`
   with `float | None` for each statistic that the server can send as null: `total_duration_sec`, `mean_framerate`,
   `mean_inter_camera_sync_ms` and the five values of `framerate_stats`, `frame_duration_stats` and
   `inter_camera_grab_range_ms_stats`. The other four fields stay not null.
2. The zod `StopRecordingResponseSchema` accepts null for these fields only. A missing field, a text or a null in
   another field is still refused, and an HTTP error of the stop is still a rejected request.
3. The dialog "Recording Complete!" shows a null statistic blank: an empty cell of the timing table, and no value
   and no unit in the summary line ("2 cameras · 12 frames"). It never shows "NaN", "null" or 0 for it.
4. `previewStateTexts` gives `adjusting` the empty text, also while the UI pause is on. `CameraView` no longer passes
   `settingExposure`. The search box "Auto setting exposure..." of `CameraGridCell` is the one text of the search.
   `packages/player/` keeps `adjusting` and its default text; the "N Streaming" count and the tooltips that use
   `settingExposure` do not change.

## Reason

- `stop_stats.py` gives NaN for each statistic with no data (no row with a time, fewer than two timed rows, or a
  sidecar that could not be read), and pydantic writes NaN as null. The UI schema refused the whole answer, so the
  UI showed "Failed to stop recording" after a stop that worked, and the summary of an ended take was lost.
- The contract types the JSON, not the Python object. A `float | None` field in the router model would change
  `/openapi.json`, which FreeMoCap commits ([ADR-48PY](48PY-choices-of-the-server-contract-lane.md) item 1).
- A blank is the honest value of an unknown statistic. "0" would read as a measurement.
- CR20 a): the tile showed two texts for one search. Before this review work, `adjusting` had no state text, also
  while paused. An empty text while paused keeps that; the pause icon still shows in the middle, under the box.

## Consequences

- A tile whose camera has no row in the camera list (`CameraGridCell` returns only `CameraView`) now shows no text
  during a search: it has no box. This case is short: the camera leaves at the next detection.
- FreeMoCap has its own recording dialog and zod schema of the stop response. They are not changed here.

## Evidence

- `stop_response_fields([None, None], ...)` through the router model and `TestClient` gives null for the 18 values
  of item 1 and for no other field (T-PRV-75).
- Each new test failed before its fix: T-PRV-75 (18 validation errors), T-PRV-77 (ZodError), T-PRV-78 (the thunk
  rejected with the ZodError; with only the old dialog, no dialog showed, because `toFixed` of null threw),
  T-PRV-66 and T-PRV-59 (the state text was "Setting exposure…").

## Alternatives rejected

- `float | None` in the router model: it changes `/openapi.json` (T-PRV-74).
- "Paused" for `adjusting` while the pause is on, as for `ready`: "only the middle box" of CR20, and the text that
  the tile had before this review work.
- A dash for a null statistic: the user asked for a blank.
