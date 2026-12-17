# EQY4 — Base the work on upstream sfn26 without Rust

**Status:** absorbed into [`AGENTS.md#6-git-rules`](../../AGENTS.md#6-git-rules), [`specs/windows-capture.md#13-non-goals`](../../specs/windows-capture.md#13-non-goals), [`specs/recorder.md#82-the-stop-response-r5`](../../specs/recorder.md#82-the-stop-response-r5), [`specs/recorder.md#83-what-is-no-longer-written-and-the-code-that-goes`](../../specs/recorder.md#83-what-is-no-longer-written-and-the-code-that-goes), [`specs/windows-capture.md#94-wait-for-the-others-d21`](../../specs/windows-capture.md#94-wait-for-the-others-d21), 2026-12-07 (commit to dom/housekeeping-5; was accepted, 2026-11-20 (user)).

## Decision

The user decided these items on 2026-11-20:

- The work is based on upstream `sfn26`. Merge it. Keep our side for the camera layer and the
  recorder.
- Remove every Rust part in one follow-up commit. The Rust commits stay in the history.
- Pull requests go against upstream `development`.
- Port these items from `sfn26`: the USB link of each camera, the start-failure explanation, the
  `PUT` pause and `POST` record-stop contract, and the restore of the settings when the exposure
  search fails.
- Drop these items of `sfn26`: the old-loop fixes, one timestamps file per camera, and MJPEG modes
  through Rust.

## Reason

The user does not keep any part of the Rust implementation on this branch.
