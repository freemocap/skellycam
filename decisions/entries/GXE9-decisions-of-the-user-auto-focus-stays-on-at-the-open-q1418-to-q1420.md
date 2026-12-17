# GXE9 — Decisions of the user: auto focus stays on at the open, Q1418 to Q1420

**Status:** absorbed into [`specs/windows-capture.md#1152-focus-at-the-open-item-1`](../../specs/windows-capture.md#1152-focus-at-the-open-item-1), [`specs/windows-capture.md#1153-focus-at-the-close`](../../specs/windows-capture.md#1153-focus-at-the-close), [`specs/windows-capture.md#1154-manual-focus-config-api-and-status`](../../specs/windows-capture.md#1154-manual-focus-config-api-and-status), [`specs/windows-capture.md#1155-gain-item-2`](../../specs/windows-capture.md#1155-gain-item-2), [`specs/windows-capture.md#1157-sources-systems-and-facts-not-verified`](../../specs/windows-capture.md#1157-sources-systems-and-facts-not-verified), [`specs/windows-capture.md#113-auto-mode-at-record-start-d37`](../../specs/windows-capture.md#113-auto-mode-at-record-start-d37), [`specs/windows-capture.md#23-step-3c-agent-37`](../../specs/windows-capture.md#23-step-3c-agent-37), [`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list), [`specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain`](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain), [`specs/windows-capture.md#171-measurements-still-to-make`](../../specs/windows-capture.md#171-measurements-still-to-make), [`specs/windows-capture.md#12-scope`](../../specs/windows-capture.md#12-scope), [`specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8`](../../specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2`](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2), [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, his words of 2026-12-09; commit to dom/focus-auto-on)).

## Decision

On 2026-12-09 T-CAP-77 failed on the Kiyo Pro. The user then said, word for word:

> for now, I want to test only for auto focus in skellycertify full tests, and not disable auto-focus on camera open
> until we have more work. This is because we cannot reliably set the focus until a calibration run when the user
> will be in the desired capture location (and thus distance from the camera that we need to focus on). So the
> focus setting work will need to go into a calibration process.

The supervisor asked Q1418 to Q1420. The user answered "agree" to Q1418 and Q1420:

> (Q1418) (a) The row shows "Auto" until the user moves the slider. A move switches auto focus off for that camera
> and sets the value. A stored value is written again at the next open. The close gives auto focus back, as today.
> The only code that goes away is the write "auto focus off" at an open with no stored value. [...] The Q1415 note
> is then not needed as a separate lane: the row says "Auto", and no value is written back from the camera.

> (Q1420) T-CAP-77 stays as a measurement that records the result for each camera, and it is no longer a gate for a
> release. The spec records the result of today: true position on the C930e and the c922, not on the Kiyo Pro. The
> calibration work needs this fact.

On Q1419 he said: "we need to check if turning auto focus off blurs the image so we can flag that model of camera".

Then the supervisor asked Q1424 to Q1427. The user said, word for word: "Q1424-1426 agree / Q1426 - Do not show the
button if the camera does not support auto focus. The generic webcam that only supports 25fps is also manual focus
only if you need to test." His second "Q1426" answers Q1427. The questions that he agreed, word for word:

> (Q1424) the UI drops a stored focus value one time, with a marker in each stored entry, so each camera starts in
> "Auto". A value that the user sets with the slider after that is kept.
>
> (Q1425) no warning for focus when the config holds no focus value. The capture info of the recording still records
> that auto focus was on.
>
> (Q1426) a button "Auto" in the focus row. It switches auto focus on again at once, with one bounded call, the same
> call that the restore makes.

The rules:

1. An open writes focus only when the config holds a focus value. With no value the camera stays as found.
2. The row "Focus" shows "Auto" until the user moves the slider. A move turns auto focus off and sets the value. A
   stored value is written again at the next open.
3. The close restores each control that the product changed, as today.
4. The product does not store a focus read as a value of the user. No separate UI note (replaces Q1415 (a)).
5. T-CAP-77 is a measurement with its steps. It is not a gate for a release.
6. M-CAP-7: the focus read with auto on is the true position on the C930e and the C922, not on the Kiyo Pro.
7. Later work: a certify `full` check that flags a model that blurs with auto focus off (Q1419); focus in a
   calibration process.
8. Q1424 to Q1427, as quoted: one drop of each stored focus value; no record-start warning for focus with no value;
   the button "Auto" (one bounded call); no button on a camera with no auto focus.

The rules of the entries that this entry supersedes:

| Rule | Result |
|---|---|
| [ADR-4RBJ](4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md) 1 | stays: [1.2](../../specs/windows-capture.md#12-scope), [14.2](../../specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8) |
| 4RBJ 2 | changed by rules 1 to 3; the manual focus controls stay: [1.8](../../specs/camera-requests.md#18-ui) |
| 4RBJ 3, 4 | stay: [1.8](../../specs/camera-requests.md#18-ui), [1.3d](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2) |
| 4RBJ 5 | stays: [head notes](../../specs/windows-capture.md#phase-3-capture-specification-windows-native-capture-3a-3b-3c) |
| 4RBJ 6 | stays: [merge and push](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push) |
| [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) 1, 9, 14 | stay, for a focus that the product wrote: [11.5.3](../../specs/windows-capture.md#1153-focus-at-the-close) |
| AP5N 10, 13, 16 | stay, for the write of a focus value: [11.5.2](../../specs/windows-capture.md#1152-focus-at-the-open-item-1) |
| AP5N 3, 4, 15, 19 | stay: [11.5.4](../../specs/windows-capture.md#1154-manual-focus-config-api-and-status) |
| AP5N 2, 8 | stay: [11.5.5](../../specs/windows-capture.md#1155-gain-item-2) |
| AP5N 6 | stays: [11.5.7](../../specs/windows-capture.md#1157-sources-systems-and-facts-not-verified) |
| AP5N 5, 11, 18 | stay: [1.3d](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2), [16.8](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain) |
| AP5N 7 | stays, for a value that the user set: [1.8](../../specs/camera-requests.md#18-ui) |
| AP5N 12 | changed by rule 5 |
| AP5N 17 | changed for focus: a reopen writes focus again only when the config holds a focus value. Gain stays. |

No rule is void.

## Reason

These are the words of the user. Before a calibration run, the product cannot know the distance to focus on.

## Evidence

T-CAP-77 (`test_hardware_focus_gain.py`), 2026-12-09, Windows, real cameras: C930e and C922 pass; the Kiyo Pro fails 4 runs of 4 (read 65 with auto on; read-back auto off, 65;
sharpness before/after 1612/524, 1374/557, 1554/561, 1543/565; each restore ok; no wedge). Linux and macOS: not
verified.

## Consequences

- [ADR-T34V](T34V-choices-of-the-auto-focus-stays-on-spec.md) (proposed) holds the choices of the spec lane.
- The certify check `<label>:auto-off:af` must change in a later certify lane (rule 7). `open-work.md` has no room:
  `specs/windows-capture.md` 11.5.7 states the later work.

## Open work

[open-work.md](../open-work.md)
