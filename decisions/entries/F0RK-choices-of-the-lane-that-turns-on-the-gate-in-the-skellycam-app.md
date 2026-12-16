# F0RK — Choices of the lane that turns on the gate in the SkellyCam app

**Status:** proposed, 2026-12-15 (agent, lane `dom/certify-gate-on`; the design review of the supervisor). Q1628 and
Q1629 are decisions of the user. Each item below is a choice of the agent. Items 11 to 17 are visible behaviour: the
user answers them before the switch merges.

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
5. `unchecked_cameras` is `unchecked_models()`. `cameras_checked` has the rule of FreeMoCap, except that it holds
   before `refresh_checked`, so a fault of the mark does not lose the hold.
6. The pop-up glue is SkellyCam code (`UncheckedCameraPrompt.tsx`, `unchecked-gate.ts`). No copied file changes, and
   no request to FreeMoCap is needed.
7. The apply thunk keeps the models of a refusal of the gate in its error (`serializeRefusal`, as FreeMoCap) with the
   code `camera-unchecked`. It announces the refusal only when no close and no lost server came since the request.
8. A refusal of the gate of a tick request puts back each sent camera but the refused ones (`pendingAfterReject`).
9. `errorDetail` shows the `message` of an object detail.
10. The switch merges in its own last commit, after the glue.
11. **Q-C (visible).** A refused tick stays ticked and closed. Proposed answer: yes. Alternative: untick it.
12. **Q-D (visible).** "Not now" and the end of "Check now" send a new Connect of each selected camera with the current
    settings, as FreeMoCap. Proposed answer: yes.
13. **Q-G (visible).** After a crash of "Check all cameras again", each camera stays held until a replug or a restart
    (rule (a) of Q1604 with no selection). Proposed answer: keep, as FreeMoCap.
14. **Q-H (visible).** The error line shows the sentence of the gate under the pop-up. Proposed answer: yes; it also
    shows the sentence of the other 409 answers of the copy in place of JSON.
15. **Q-I (visible).** Rule 1 of 22.6: the 409 of the turn-on is the question to the server; the screen does not read
    the unchecked list first. Proposed answer: yes, as FreeMoCap.
16. **Rule 2 of 22.6 (visible).** The old words "unless the request says "checked" or "not now"" contradict 2.5.1 item
    5 and Q1603 (the request field takes only "not-now"; the server decides what is checked). Proposed words: "unless
    the request says "not now" or the model is checked".
17. **M2 (visible).** With no unchecked model, "Run quick checks" sends `cameras: []` and checks no camera. The start
    check record then has no `pass` row of skellycam, so the full benchmark stays refused (`start-check-not-passed`)
    until "Check all cameras again" passes. Built as Q1629 says. Proposed fix: with no unchecked model, the quick job
    gives `cameras` `None` when the record of this platform has no `pass` row of skellycam. Cost: about 30 s of camera
    checks on such a run, and one read of the start check record in the job.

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
