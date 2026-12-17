# 4RBJ — Decisions of the user on step 3c: focus, gain and the OpenCV stage

**Status:** superseded by [GXE9](GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md), 2026-12-09 (commit to dom/focus-auto-on; was absorbed into [`specs/windows-capture.md#12-scope`](../../specs/windows-capture.md#12-scope), [`specs/windows-capture.md#23-step-3c-agent-37`](../../specs/windows-capture.md#23-step-3c-agent-37), [`specs/windows-capture.md#115-focus-gain-white-balance-power-line-frequency-step-3c-d43-d44-adr-4rbj`](../../specs/windows-capture.md#115-focus-gain-white-balance-power-line-frequency-step-3c-d43-d44-adr-4rbj), [`specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8`](../../specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8), [`specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2`](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/windows-capture.md#phase-3-capture-specification-windows-native-capture-3a-3b-3c`](../../specs/windows-capture.md#phase-3-capture-specification-windows-native-capture-3a-3b-3c), [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), 2026-12-08 (commit to dom/speed-f6-absorb; was accepted, 2026-12-08 (user, his words of 2026-12-08; commit to dom/native-jpeg))).

## Decision

On 2026-12-08 the user asked how much of step 3c of `specs/windows-capture.md` is left. The supervisor asked
Q1237 about the order of the work of the other sessions after his review of the standalone app. The user then
said, word for word:

> After my "good", skellycam-2c can go, freemocap can start it's adoption of the player and preview elements, and
> OpenMMLab export and ONNX runs can happen.
>
> Then I want you to work on 3c of the capture plan.
>
> OpenCV goes to a later stage on it's own that may or may not ever happen.
>
> Then we break 3c down further:
> 1. Auto-focus to be disabled on camera open, and re-enabled on close, with manual focus controls added to the UI.
> Enabling our own app-controlled auto focus similar to the in-app auto exposure is a later item.
> 2. Gain controls in the UI implemented and included in the auto-exposure method.
>
> Make those changes to the plan, then oordinate with the other skellycam session to wait for it to make it's test
> changes, as that will dramatically speed up your work. Then start on the auto-focus and gain items.
>
> Only once all that work si complete do you do a full run and push.

The rules:

1. **The OpenCV stage.** The deletion of the OpenCV source on Windows and of the setting
   `SKELLYCAM_WINDOWS_CAPTURE` is not a part of step 3c. It is a later stage of its own. That stage has no date, and
   it is possible that it does not come. This replaces "The last commit of phase 3 deletes the OpenCV source on
   Windows" of D8. T-CAP-76 goes with that stage.
2. **Step 3c, item 1: focus.** The product sets the auto focus of a camera to off when it opens the camera. It
   sets the auto focus to on again when it closes the camera. The UI gets manual focus controls.
3. **Later item: auto focus of the app.** An auto focus that the app controls, as the exposure search of the app
   does for exposure, is a later item. It is not a part of item 1.
4. **Step 3c, item 2: gain.** The UI gets gain controls. The exposure search of the app
   (`specs/camera-requests.md`) uses gain.
5. **The order.** After the "good" of the user on the standalone app, the session skellycam-2c starts its work on
   the tests, FreeMoCap starts to adopt the player and the preview parts, and the OpenMMLab runs can start. The
   work on items 1 and 2 starts after the test changes of skellycam-2c are in the product branch.
6. **One full run and one push.** The supervisor does the full run and the push only when items 1 and 2 are
   complete. This is one exception to the push rule of the skill `supervise-lanes`. It ends with that push.

The user did not name these parts of the old step 3c: the read of white balance and of the power line
frequency, and the hardware test of the full mode list (T-CAP-79). They stay in step 3c, with no order.

Items 1 and 2 write to a camera. The rules of the skill `supervise-lanes` for a camera-safety lane apply: a
spec and a test list first, and a design review before the build.

## Reason

These are the words of the user. Focus that moves during a recording changes the image and the camera
calibration. The OpenCV source stays in use on Windows through the setting, and the user keeps the OpenCV checks
of certify as an option ([ADR-V87Y](V87Y-decisions-of-the-user-the-opencv-block-of-certify-runs-only-on-request-q1221-to-q1224.md)).

## Consequences

- The fork has no push until items 1 and 2 are complete. FreeMoCap and skellycam-2c work from a local hash.
- `specs/windows-capture.md` 1.2, 2.3, 11.5 and 14.2 state the old step 3c. A note of 2026-12-08 at its head
  gives the change. The spec of items 1 and 2 comes before their code.

## Open work

[open-work.md](../open-work.md)
