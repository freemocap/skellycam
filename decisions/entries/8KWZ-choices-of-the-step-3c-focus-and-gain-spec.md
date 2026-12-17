# 8KWZ — Choices of the step 3c focus and gain spec

**Status:** absorbed into
[`specs/windows-capture.md#1151-the-controls`](../../specs/windows-capture.md#1151-the-controls),
[`specs/windows-capture.md#1152-focus-at-the-open-item-1`](../../specs/windows-capture.md#1152-focus-at-the-open-item-1),
[`specs/windows-capture.md#1153-focus-at-the-close`](../../specs/windows-capture.md#1153-focus-at-the-close),
[`specs/windows-capture.md#1154-manual-focus-config-api-and-status`](../../specs/windows-capture.md#1154-manual-focus-config-api-and-status),
[`specs/windows-capture.md#1155-gain-item-2`](../../specs/windows-capture.md#1155-gain-item-2),
[`specs/windows-capture.md#1156-white-balance-and-power-line-frequency-read-only`](../../specs/windows-capture.md#1156-white-balance-and-power-line-frequency-read-only),
[`specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain`](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain),
[`specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2`](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2),
[`specs/camera-requests.md#15-api`](../../specs/camera-requests.md#15-api),
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/certify.md#53-skellycam-auto-u-a-13`](../../specs/certify.md#53-skellycam-auto-u-a-13),
2026-12-09 (commit to dom/answers-q1462; items 3, 22 and 36 as changed by [ADR-T34V](T34V-choices-of-the-auto-focus-stays-on-spec.md), which also gives `focus` of item 8 the value `"auto"`; the items "Decided by the user" are rules of [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md); was accepted, 2026-12-09 (user, Q1465 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-08 (agent; spec lane of step 3c; revised after the design reviews and ADR-AP5N)).

## Decision

The choices of the spec of step 3c items 1 (focus) and 2 (gain) of
[ADR-4RBJ](4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md). The spec is
`specs/windows-capture.md` 11.5 and 16.8 (T-CAP-269 to T-CAP-299) and `specs/camera-requests.md` 1.3d, 1.5, 1.8 and
1.11 (T-REQ-161 to T-REQ-181), with notes in `specs/unix-capture.md` 4.7 and `specs/certify.md`. The spec marks
item n as [8KWZ n]. The user decided the open items in ADR-AP5N; where this entry differs from AP5N, AP5N wins.

1. The optional source call `control_ranges()`; the status gives `min`, `max`, `step`, `default`.
2. The focus write is at 9.1 step 5, after the exposure call, one bounded call.
3. Auto focus already off with `focus: None`: no call.
4. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 13.
5. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 1.
6. A kill needs no new marker: the restore record holds the state found.
7. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 14.
8. `focus: int | None`, `gain: int | None`; no `focus_auto`, no `gain_auto`; old fields load.
9. `focus: None` or `gain: None` is the same config in `same_config`.
10. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 15.
11. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 3.
12. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 4.
13. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 7.
14. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 8.
15. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 2.
16. The name `power_line` wins; white balance and power line stay read only.
17. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 6.
18. A camera with no gain control keeps the search of 1.3 bit for bit.
19. The search sets the gain floor first; the limits grow by 5 s (client 30 s, server 40 s, fall back 50 s,
    certify 30 s).
20. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 5.
21. New result fields `gain`, `gain_trials`, `gain_reason`, and the warning `gain_search_failed`.
22. The focus and gain rows of the UI (1.8); "Copy to all" leaves them out; no app auto focus.
23. The restore record holds a resolved ask (never null); "set last" changes only from a read-back; the next open
    matches the ask or "set last" (record version 2); one read resolves a None ask before `changed()`. It also
    changes the exposure restore. Note: an older build does not use a version 2 record file.
24. `takes_focus_gain`: a source can refuse the focus and gain writes; the OpenCV source does.
25. The loop keeps its focus and gain for a request with None (`_apply_change`, `_reopen`).
26. The config stores the read-back gain; a failed phase 1 or last set restores `gain_before`.
27. The take-start compare expects the auto flag of the open's read-back.
28. The restore order: focus, gain, then exposure.
29. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 16.
30. The ready limit of 15 s and `PARENT_WAIT_LIMIT_S` stay; a slow write gives `not-ready`.
31. The default focus of `FakeScript` becomes auto off, so that the existing tests do not change.
32. A last set that reads back the exposure but another gain gives `gain_search_failed`.
33. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 9.
34. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 10.
35. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 11.
36. Decided by the user: [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) rule 12.
37. The reopen keeps focus and gain through `close(keep=("focus", "gain"))`; their "before" state goes to the next
    open on `keeper.kept_before` (memory of the camera process), with no value match. Each open, also a reopen,
    writes a control only when its read differs from the wanted state ([ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md)
    rules 14, 16, 17).
38. Choices of the code lane (1.3d, 1.5): a phase 2 set holds the chosen exposure and the gain; a half rounds up; a
    failed phase 2 keeps `add_light` of phase 1; a failed floor ends with `gain_before`; no gain with no rate verdict
    or a range that is not valid.

## Reason

- Items 2, 3: a camera needs no focus to give frames, and the lens settles during the warm-up.
- Items 23, 28, 37: the product returns a camera as it found it, also after a hang, a kill, a failed restore or
  a reopen, with the record that exists.
- Items 25, 31: a missing field must not drop a value, and a fake default must not change tests that are not
  about focus.
- Item 24: the OpenCV source reads focus, but its `set_controls` refuses each name but exposure.

## Alternatives rejected

- A separate store for the state found: the restore record already holds it.
- Phase 1 at the current gain of the camera: the result would depend on the gain that another program left.
- An open only to restore after a wedge: 4.7 forbids it.

## Open work

[open-work.md](../open-work.md)
