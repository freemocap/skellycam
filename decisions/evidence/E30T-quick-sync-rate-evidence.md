# E30T — Evidence of the Quick Sync rate check

The evidence of [ADR-E30T](../entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md).

## Measurements

- Phase 8 (the research bench of 2026-11-18 that ADR-E30T names): Quick Sync uses 3 to 4 times less CPU than
  `cv2.imencode`; at depth 1 it blocks about 17 ms for each call; the held frame keeps its own times, so a pairing
  by time absorbs the hold.
- One run of the real rows through certify's own code (`run._quick_sync_rate`, no camera;
  [`scripts/measure_quick_sync_rate_rows.py`](../scripts/measure_quick_sync_rate_rows.py)), development machine
  (i7-14700K, Windows 11), PyAV 19.0.2, 2026-12-02: 22.1 s in all; each `@30` and `@60` row `pass` with
  `late_frames` 0, `held_max` 1 and `frames_out` = `frames_in`; encode p50 / p99 0.73 to 0.95 / 1.01 to 1.67 ms at
  720p and 1.61 to 2.40 / 2.03 to 3.62 ms at 1080p; open of an encoder 427 to 516 ms; unpaced `fps` 673 (YUY2 720p),
  778 (NV12 720p), 240 (YUY2 1080p, one call of 19 ms) and 438 (NV12 1080p). A fact of this machine only; [NV]
  elsewhere.

## Limits of the rate check (review of 2026-12-02; no change now)

- A slow Intel GPU that still works (under about 22 fps at 1080p) runs past the 15 s limit of the whole child.
  Its case then gives `fail` `timed-out` with no numbers, not `frames-late`.
- After a case that timed out, the next cases still run: at worst 4 x 15 s = 60 s.
- When the open of the second or third row of a case fails, that row and the rows after it give
  `no-quick-sync`, although an earlier row of the case worked.
- The rate child feeds its frames without the limited-to-full table that live Quick Sync applied before
  2026-12-02. The encode time of that table is not in the numbers.
- T-CAP-244 accepts no `timed-out`, so it can fail on a very slow CI runner that has Quick Sync.
