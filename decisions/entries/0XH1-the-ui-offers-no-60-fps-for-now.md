# 0XH1 — The UI offers no 60 fps for now

**Status:** proposed, 2026-12-08 (agent of the lane `dom/ui-tile-style`; the request is the words of the user, the way
to build it waits for his decision).

## Decision

The user saw the text "Camera 0 · Logitech Webcam C930e has no 60 fps mode at 1280x720 Camera 5 · USB Camera has no
60 fps mode at 1280x720" under the rate selector of the camera list and asked [U]: "drop that message and disable the
60fps option for now. Tackling higher fps will come later when we remove the lockstep gate".

The lane built it as the note of 2026-12-08 in `specs/camera-requests.md` 2.5 states. These choices of the lane wait:

1. **One switch.** `OFFER_60 = false` in `rate-choice.ts`. With it, the panel disables the 60 fps option for each
   camera set and shows no reason text, no tooltip and no description for it. `true` gives back the rules of 2.5.
   `rateChoice`, `chosenRate`, `withChosenRate` and their unit tests do not change.
2. **30 fps in what the UI sends.** `offeredRate(rate)` gives 30 while the switch is off. `setRate` of the cameras
   slice uses it, and a detection sets the rate again after `withChosenRate`. So a saved config at 60 fps, a pick and
   the rate of a failed pick all end at 30 fps in the desired configs.
3. **A group that already runs at 60 fps** (for example one that FreeMoCap opened through the API) keeps its rate
   until the UI sends a request. The UI shows 30 fps. "Update Cameras" sends each camera of the group again at 30
   fps, because its desired rate differs from the rate of the group (T-REQ-95), and a tick sends each camera of the
   group at 30 fps (Q1053).
4. **The fall back note stays.** A `rate_fallback` item of the live state comes only after a request at 60 fps,
   which now only another client can send. The UI still sets 30 fps and shows its text.
5. **No tooltip** on the disabled option. A short text is possible later, for example "60 fps comes later".
6. **The server does not change.** Its 60 fps check, the fall back and their tests stay, so a client of the API can
   still ask for 60 fps.

## Reason

- One switch is easy to undo when the lockstep gate goes.
- The clamp in `setRate` covers each path that sets the rate, with no change of the pure functions.

## Alternatives rejected

- To delete `rateChoice` and its tests: harder to undo.
- To clamp in `chosenRate`: it changes a pure function and its unit tests for a UI rule.
