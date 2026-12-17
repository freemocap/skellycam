# T34V — Choices of the spec of auto focus that stays on at the open

**Status:** accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md); commit to dom/answers-q1462; was proposed, 2026-12-09 (agent; spec lane of [ADR-GXE9](GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md); revised after the design review and Q1424 to Q1427)). It stays accepted: no absorb document states the rule of item 12 that a source gives 5 values or None for each control of `control_ranges()`. The last bullet of `specs/windows-capture.md` 11.5.4 contradicts item 16.

## Decision

The choices of the spec change of ADR-GXE9 that the user did not decide. The spec marks item n as [T34V n]. The
changed sections are `specs/windows-capture.md` 1.2, 2.3, 9.1, 11.3, 11.4, 11.5.2 to 11.5.5, 11.5.7, 16.2, 16.3,
16.6, 16.7, 16.8, 17.1, 17.3 and 20, `specs/camera-requests.md` 1.8 and 1.11, and `specs/unix-capture.md` 4.3.5, 4.4.6, 4.7
and 4.14.

1. `CameraConfig.focus` holds only a value that a user or a host asked for. With `focus: None` the open stores no
   read in it, and the config keeps None. The status gives the read. Thus the UI does not store a camera read as a
   value of the user (rule 4 of ADR-GXE9).
2. A focus write at an open that fails keeps the asked value in the config. The next open writes it again. Gain
   keeps its rule (the read from before the write).
3. `af_off_ok` is null when the config holds no focus value at the open: the product asked for no write.
4. The request value `focus: "auto"` (the user decided the button, ADR-GXE9 rule 8, Q1426; the value and the
   rules are this choice). The loop sets `{"focus": ControlSetting(auto=True, value=None)}` in one bounded call, as
   a live change with no rate check. A camera that reads auto on gets no call. At an open, the open writes auto on
   only when the read gives auto off. A camera whose focus range gives `auto_supported` false or no range, an absent
   focus, and a source with `takes_focus_gain` false get no call and one log line. In each case the config then
   holds None. The failure text is `Camera a1b2: auto focus could not be turned on: <reason>.`
5. The UI row "Focus": the text "Auto" beside the slider while the desired and the applied focus are null and the
   status gives auto on. The slider shows the value of the status. The button "Auto" shows while the status gives
   auto off and `auto_supported` true (ADR-GXE9 rule 8, Q1427). A desired 'auto' never equals an applied config,
   and each UI function passes it through unchanged. The stored settings keep null for 'auto'.
6. The marker of the one-time drop (ADR-GXE9 rule 8, Q1424) is `focusRule: 2` in each stored entry.
7. The record-start rule (ADR-GXE9 rule 8, Q1425) reads the focus of `CameraGroup.configs`. A config with a focus
   value and a camera that still reads auto on gives the item, as before.
8. The chip "Focus not set" stays. It shows for each failed focus write of the product: an open with a focus value,
   a live change, and the "Auto" button.
9. Tests: T-CAP-269 gets two cases; case (2) (`focus: 30`) is the camera of the tests that need a focus write at
   the open. T-CAP-300 moves to gain, because only gain and "auto" still give a None ask. T-CAP-287 adds one live
   focus change, so that the restore of a focus that the product wrote still runs on the real cameras. T-CAP-77
   asserts only the restore. One new fake test, T-CAP-303, for "auto".
10. The default focus of `FakeScript` stays auto off ([ADR-8KWZ](8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md)
    item 31).
11. In ADR-8KWZ: item 3 holds only for a config with a focus value; items 22 and 36 change by items 5 and 9 of
    this entry and rule 5 of ADR-GXE9.
12. The status (8.4) gives `auto_supported` for focus: the fifth value of `control_ranges()` (Media Foundation:
    the auto flag of the `GetRange` capabilities), null with no range. Linux and macOS: [NV].
    A source must give 5 values or None for each control of `control_ranges()`, because `control_range[4]`
    assumes 5 values.
13. The config never stores "auto". The camera loop gives None in each config that it publishes. `CameraGroup`
    stores a request with "auto" as None where it keeps a request with no loop (the first connect, a failed camera
    left alone, a new camera, a carried failure). A restart gives the request with "auto" to the new camera process.
14. A fixed lens (range `min` equal to `max`): the config holds `focus: None`. No write is possible, so there is no
    value to hold (item 1). Gain keeps the read.
15. After "auto" the restore keeps its design: the record holds the ask `[true, v]` as each other ask, and the close
    makes one restore call to the state found. No new record logic.
16. Reading of Q1418: the row shows "Auto" only when the camera reads auto on. A camera found with auto off and no
    value shows its read value and no "Auto".

## Reason

- Items 1, 2, 6: a camera read must never become a manual value. On the Kiyo Pro the read with auto focus on is not
  the lens position (ADR-GXE9 rule 6).
- Item 4: the call exists already (the restore), and the restore record holds an auto ask as each other ask.
- Item 14: the smaller change; the absent row stores None today.

## Alternatives rejected

- Back to auto only at the next open (the UI clears its value). The server keeps the value until the group
  closes, and a reopen writes it again. The row would show a value that the camera does not use.
- A field `focus_auto`. The config has one field for focus (ADR-8KWZ item 8).
- `af_off_ok` false with no write. A diagnostics dump would show a failure that did not occur.

## Open work

[open-work.md](../open-work.md)
