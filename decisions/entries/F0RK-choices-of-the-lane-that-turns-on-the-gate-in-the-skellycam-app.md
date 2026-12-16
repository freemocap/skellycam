# F0RK — Choices of the lane that turns on the gate in the SkellyCam app

**Status:** proposed, 2026-12-15 (agent, lane `dom/certify-gate-on`; the design review of the supervisor). Q1628,
Q1629, Q1637 to Q1642 and Q1647 are decisions of the user (items 11 to 17). The other items are choices of the agent.

## Decision

The user decided (Q1628): turn on the gate in the SkellyCam app, pass `wedged_out` from `_camera_run`, and use
`wedged_camera_ids()`. The user decided (Q1629): once the gate is on, "Run quick checks" checks only the unchecked
models. The rules are in [`specs/certify.md`](../../specs/certify.md) 2.5.1 item 1, 22.2, 22.4 items 5 and 6 and 22.6,
in [`specs/host-api.md`](../../specs/host-api.md) 6b and in [`specs/camera-requests.md`](../../specs/camera-requests.md)
1.8. The choices of the agent:

1. **The place of the switch.** `certify_checks.start` sets `ask_unchecked` to `True` on the manager of the server, and
   `certify_checks.stop` sets it to `False`. The library default stays `False`. The switch is on only while the check
   manager exists, because "Check now" and the pop-up need it.
2. `wedged_cameras` reads only `wedged_camera_ids()` and takes its names.
3. Each job makes one new `wedged_out` set and gives it to `skellycam.certify` and to the `PackageRun`.
4. `plans` and the quick job pass `cameras` of the start route [U Q1629].
5. `unchecked_cameras` is `unchecked_models()`. `cameras_checked` has the rule of FreeMoCap, with two differences.
   It holds before `refresh_checked`, so a fault of the mark does not lose the hold. After a stop that is not clean,
   it takes a `selected` of `[]` as each camera, because "Run quick checks" with no unchecked model checks each camera
   [U Q1642]. Only a "Check now" run (`run.cameras_only`) with `[]` holds no camera extra. FreeMoCap holds no camera
   extra for each `[]` (certify.md 22.6 item 6).
6. The pop-up glue is SkellyCam code (`UncheckedCameraPrompt.tsx`, `unchecked-gate.ts`). No copied file changes, and
   no request to FreeMoCap is needed.
7. The apply thunk keeps the models of a refusal of the gate in its error (`serializeRefusal`, as FreeMoCap) with the
   code `camera-unchecked`. It announces the refusal only when no close and no lost server came since the request.
8. A refusal of the gate of a tick request puts back each sent camera but the refused ones (`pendingAfterReject`).
9. `errorDetail` shows the `message` of an object detail.
10. The switch merges in its own last commit, after the glue.
11. **Q1637 (user, "yes").** "With the gate on, when the server refuses a camera of an unchecked model, the box stays
    ticked and the camera stays closed. It is not sent again; the pop-up asks instead." Keep it ticked, not unticked.
12. **Q1638 (user, "yes").** "After 'Not now', or after a check passes, the app sends a fresh Connect of every selected
    camera, as FreeMoCap does. If a group is already open with no spare place, every camera closes and reopens, and the
    'No spare camera place' line shows."
13. **Q1639 (user, "yes").** "After a crash of 'Check all cameras again' or of the full benchmark, every camera stays
    closed with the camera_hung warning until it is replugged or the app restarts. This follows Q1604."
14. **Q1640 (user, "yes").** "The error line under the pop-up, and the other refusals of the certify screens, show the
    server's sentence instead of raw JSON."
15. **Q1641 (user, "yes").** Rule 1 of 22.6: "the server's 409 refusal counts as 'the screen asks the server'". Rule 2
    of 22.6: "Q1603 and ADR-6M27 allow only 'not now', so rule 2 changes to 'not now' only."
16. **Q1642 (user, "(a)").** "When no model is unchecked, 'Run quick checks' checks every camera, as it does today." The
    quick job and `plans` give `cameras` `None` for `[]` (not for "Check now"), so the start check record has a row of
    the cameras and the full benchmark is not refused (`start-check-not-passed`). No copied file changes.
17. **Q1647 (user, "yes").** "With the gate on, a script that applies cameras through the SkellyCam server's HTTP API
    gets a 409 `camera-unchecked` for a camera of an unchecked model on Windows. To open it anyway, the script sends
    `unchecked: "not-now"`." Accept the 409 for HTTP clients, and document it in host-api.md 6b.
18. **The hook thread (agent).** host-api.md 6b allows `refresh_checked` and `hold_hung` in another thread while the
    host refuses each apply and Detect, as the hook of the copy runs. A removal that comes during the hold can be lost
    (certify.md 23.3).

## Reason

- Items 1 and 10: the gate must not refuse a camera that no screen can let through. FreeMoCap and a library user keep
  their own switch.
- Items 2 and 3: the copy reads `wedged_camera_ids()` for its refusal texts, and the hook needs the exact IDs (Q1604).
- Item 5: a hold that comes after a raise of `refresh_checked` is lost.
- Items 7 and 8: with the HTTP code alone, a tick of an unchecked camera went again each second, and a refusal dropped
  the other ticks of the same request. The late answer of an old request must not open a pop-up (the recovery rule of
  the workspace).

## Evidence

Code facts at `10855eb42`: `cameras-slice.ts` (`pendingAfterReject`, `selectionWaitsForState`), FreeMoCap
`4b566483` `cameras-thunks.ts` (`serializeRefusal`), `freemocap_application.py` (`ask_unchecked = True`),
`certify_values.py` (`_cameras_checked`).

## Alternatives rejected

- The switch in the library default: FreeMoCap and library users would get the gate.
- The switch in `app.py`: the gate would stay on with no check manager.
- A pop-up event from the fetch layer: the slice could not tell the refused cameras.
