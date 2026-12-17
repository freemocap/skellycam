# E30T — Choices of the lane that takes Quick Sync out of live capture

**Status:** absorbed into [`specs/windows-capture.md#132-frames`](../../specs/windows-capture.md#132-frames), [`specs/windows-capture.md#222-rules-of-step-3b`](../../specs/windows-capture.md#222-rules-of-step-3b), [`specs/windows-capture.md#226-python-api-and-rules-of-the-port`](../../specs/windows-capture.md#226-python-api-and-rules-of-the-port), [`specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879`](../../specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879), [`specs/certify.md#362-the-check-catalogue-for-each-level`](../../specs/certify.md#362-the-check-catalogue-for-each-level), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

**A. Live capture** ([`windows-capture.md`](../../specs/windows-capture.md) 13.2, 22.2, 22.6 item 7).

1. `FrameEncoder(format, width, height, full_range)` has no `quick_sync` argument. `feed(frame)` gives
   `[(frame, JPEG, BGR)]`, the frame of that call only; `name` is always `"cv2"`; `close()` does nothing. The list
   form and `close()` stay, so that the re-introduction changes no loop code.
2. Out of live code: `quick_sync_works`, `FrameEncoder._fall_back`, the tables `TO_FULL_Y` and `TO_FULL_C` (only
   the Quick Sync branch used them), the manager fields `quick_sync`, `_quick_sync_lock`, `encoder_failed` and
   `_last_statuses`, `_check_quick_sync_once`, `_opens_raw`, the status flags `quick_sync` and `encoder_failed`,
   the loop's `fallbacks`, `had_encoder` and `_encoder_fell_back`, the `encoder_fallback` item and the stop line
   `encoder fallbacks`.
3. The log lines of `check_quick_sync` keep their text ("cv2.imencode is used"): T-CAP-168 and T-CAP-169 check it,
   and Q1144 does not change them.
4. For live capture, QT8V replaces until phase 8 the Quick Sync rules of
   [ADR-3WCA](3WCA-python-api-of-capture-as-the-3b-and-3c-tests-assume-it.md) item 6,
   [ADR-ZEK6](ZEK6-choices-of-the-jpeg-encode-at-capture-code.md) items 2, 3, 7, 11 and 16,
   [ADR-4TBY](4TBY-decisions-of-the-user-on-the-review-of-the-3b-code.md) Q878 and Q881,
   [ADR-25VS](25VS-decisions-of-the-user-on-the-later-opens-and-the-size-floor.md) and
   [ADR-AR6Z](AR6Z-decisions-of-the-user-on-the-last-choices-of-the-size-floor.md) Q886,
   [ADR-YQN1](YQN1-choices-of-the-size-floor.md) items 8 and 10, and
   [ADR-VTW3](VTW3-choices-of-the-quick-sync-check-in-a-child-process.md) items 6 to 8 and 17. Each is absorbed, so
   the specs state the change next to the rule, with QT8V, and the status of each stays (a status line changes
   only when a whole entry goes). V3 of [ADR-8MTY](8MTY-answers-v1-to-v7-of-the-user-to-the-3b-and-3c-tests.md)
   stays accepted: its value `"quick_sync"` and its fallback reports only do not occur while the path is out, and
   they come back with it.

**B. The throughput check of certify** ([`certify.md`](../../specs/certify.md) 3.6.2, windows-capture.md 22.7
item 10).

5. Twelve rows `system:quick-sync-rate:<format>:<w>x<h>@30`, `@60` and `:max`, for YUY2 and NV12 at 1280x720 and
   1920x1080, in `full` only, on each system, after `system:quick-sync` or `detect`. 60 frames at 30 fps, 60 at
   60 fps, 120 unpaced; a new encoder for each row.
6. A frame is late when its JPEG comes out later than two periods after it was due, or never. The paced rows pass
   with at most 1 late frame (`quick_sync_late_max`, not calibrated), else `fail` `frames-late`. `:max` is
   `record-only`. One condition for each row (3.3): a hold of more than one frame, a slow call and a lost frame
   all make frames late.
7. An open that raises gives `not-run` `no-quick-sync` (a new code) on the rows of the case: no Intel GPU, no
   driver and macOS are not failures. An `encode` that raises gives `fail` with its class name.
8. One bounded child for each case (`in_child`), hard limit 15 s (`RATE_LIMIT_S`). A hang or a crash gives `fail`
   `timed-out` or `crashed` on `@30` and `@60` and `not-run` on `:max`; the rows of the earlier cases keep their
   results. The wait watches the cancel and the abandon only, as `system:quick-sync` does.
9. The rows are "no verdict" checks with no `module`, also when `fail`: the product does not use Quick Sync now.
10. No driver or adapter text: PyAV gives none, and the codec name is free text, which `numbers` cannot hold
    (3.2). The version of PyAV is the pin of the package.
11. The plan adds 25 s (`QUICK_SYNC_RATE_SECONDS`): one run of the twelve rows through `run._quick_sync_rate` on the development
    machine took 22.1 s (2026-12-02; each row `pass` or `record-only`, encode p99 under 4 ms on each paced row).
12. T-CAP-240 to T-CAP-244 and T-CERT-175 to T-CERT-178. The fake self-tests stay: `QuickSyncFake` counts a call
    of `check_quick_sync` and of `quick_sync_works` (set with `raising=False`, so the stand-in module of the
    self-tests keeps working).

13. The rate check has limits that the user should know (no change now): a slow Quick Sync that works gives
    `timed-out`, not `frames-late`; see the [evidence](../evidence/E30T-quick-sync-rate-evidence.md).

14. Open question for the user: T-CAP-68 (windows-capture.md 16.2, a hardware test that is not built and not in
    Q1144) has the pass condition "Quick Sync is used on the development machine". That condition does not apply
    while Quick Sync is out of live capture [U Q1140]. What must the test assert in its place? The lane did not
    change the meaning of the test.

## Reason

- 5, 6: the paced rows measure what the user named, the frame within its period with the one-frame hold; the
  unpaced row gives the headroom. One open per row, because an FFmpeg encoder after a flush is not reused.
- 7: "know if it works on other machines" [U Q1140]: a machine with no Quick Sync is a fact, not a failure.
- 8: a child for each case keeps the results before a hang, and a hang costs at most 15 s.
- Research bench of 2026-11-18 (`dom/research`, `research/frame_ring_buffer/encode_qsv_bench/FINDINGS.md`): at
  depth 2, 1080p YUY2 at 60 fps p99 2.04 ms, and 8 processes at 1080p30 missed no period, so 1 late frame of 60
  is a wide limit.

## Evidence

- The run of the twelve real rows here (22.1 s, each paced row `pass`), phase 8 numbers, the limits of item
  13: [evidence](../evidence/E30T-quick-sync-rate-evidence.md).

## Alternatives rejected

- One child for all cases: a hang loses all results.
- A count of `late_frames` of 0: one pause of the system would fail the row.
- Rows on Windows only, as `system:quick-sync`: the re-introduction can also serve the native sources of Linux.

## Open work

See [open-work.md](../open-work.md).
