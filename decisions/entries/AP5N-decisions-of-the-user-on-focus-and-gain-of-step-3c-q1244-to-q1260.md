# AP5N — Decisions of the user on focus and gain of step 3c, Q1244 to Q1260

**Status:** superseded by [GXE9](GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md), 2026-12-09 (commit to dom/focus-auto-on; was absorbed into [`specs/windows-capture.md#1152-focus-at-the-open-item-1`](../../specs/windows-capture.md#1152-focus-at-the-open-item-1), [`specs/windows-capture.md#1153-focus-at-the-close`](../../specs/windows-capture.md#1153-focus-at-the-close), [`specs/windows-capture.md#1154-manual-focus-config-api-and-status`](../../specs/windows-capture.md#1154-manual-focus-config-api-and-status), [`specs/windows-capture.md#1155-gain-item-2`](../../specs/windows-capture.md#1155-gain-item-2), [`specs/windows-capture.md#1157-sources-systems-and-facts-not-verified`](../../specs/windows-capture.md#1157-sources-systems-and-facts-not-verified), [`specs/windows-capture.md#163-hardware-tests-of-d49`](../../specs/windows-capture.md#163-hardware-tests-of-d49), [`specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain`](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain), [`specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2`](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2), [`specs/camera-requests.md#15-api`](../../specs/camera-requests.md#15-api), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), 2026-12-09 (commit to dom/speed-f9-near2; was accepted, 2026-12-08 (user, his answers of 2026-12-08; commit to dom/native-jpeg-next))).

## Decision

The supervisor asked the user two rounds of questions on the spec of step 3c. Round 1 is Q1244 to Q1251. Round 2
is Q1253 to Q1260, from the two design reviews of the spec. Each question had a recommendation, and "yes" accepted
it. This entry gives each question in short form, not word for word.

The answers of the user, word for word:

- "Q1246 - focus shouldn't affect frame rate, so no need to do a rate check, but gain might."
- "Otherwise Q1243-1252 agree"
- "Q1253 agree"
- "Q1254 treat the kiyo pro like any other camera. What is T-CAP-287?"
- "Q1255-1260 agree"
- "Q1262 yes"

The rules:

1. **Q1244.** The close restores the focus state that the open found. A camera that had auto focus off before the
   open keeps it off after the close.
2. **Q1245.** The open turns off the auto gain of the camera. The close restores it, by the rules of focus.
3. **Q1246.** A live change of focus does not start a rate check. A live change of gain starts the rate check, as
   a live change of exposure does. This changes D31 and D32 for focus only.
4. **Q1247.** A change of focus or gain during a recording is refused, as D36 refuses each change of a setting.
   The UI disables the controls.
5. **Q1248.** The gain search stops at half of the gain range of the camera. The hardware test T-CAP-288 can tune
   that share.
6. **Q1249.** Focus and gain are built for Windows (Media Foundation) first. Linux and macOS are a later phase,
   verified through certify. The OpenCV source gets no focus write and no gain write.
7. **Q1250.** The UI remembers the manual focus and the manual gain of each camera. It sends them at the next open.
8. **Q1251.** `exposure_mode` governs exposure and gain. There is no separate gain mode.
9. **Q1253.** The user accepts these paths, after which a camera keeps auto focus and auto gain off: a kill or a
   crash of the process, a hang of a control call, a wedge, a Kiyo Pro marked dead, a certify child that is
   killed, and a failed restore set. The next open in SkellyCam repairs from the record on disk. There is no
   extra watchdog process.
10. **Q1254.** The Kiyo Pro gets the focus writes and the gain writes of each other camera, at the same times.
    The recommendation (no writes until T-CAP-287 passes on it) is not taken. The wedge rule of the Kiyo Pro
    stays: on a wedge, record the diagnostics and mark the camera dead, with no retry.
11. **Q1255.** The gain search raises the gain only when the longest exposure that keeps the rate gives a
    brightness below 64. This is the `add_light` condition. In all other light the gain stays at its floor.
12. **Q1256.** T-CAP-77 is a gate for the release of the focus item. It passes when the focus value read back
    equals the value written and the sharpness after is at least 0.8 of the sharpness before. It runs only on the
    word of the user.
13. **Q1257.** When the write that turns auto focus off fails, the open goes on with auto focus on. The UI and the
    log show a warning that names the camera.
14. **Q1258.** A reopen keeps focus and gain. It does not restore them and it does not write them again. The
    restore of focus and gain runs only at the last close. The lane recommended the opposite; the user took the
    recommendation of the supervisor.
15. **Q1259.** A focus or gain value outside the range of the camera is clamped, with a warning. A value for a
    control that the camera does not have is ignored. No HTTP 422.
16. **Q1260.** At the open, a focus or gain value that the camera rounds is stored as the camera reports it, with
    no warning. A live change needs the exact value.

17. **Q1262.** After a reopen, a camera can be back in its own auto focus or auto gain, because it reset its
    state at the new stream start. SkellyCam then turns the auto mode off again and writes the kept value, as at a
    first open. Rule 14 applies only to a camera that kept its state.

18. **Q1334 to Q1341**, on the gain search (`specs/camera-requests.md` 1.3d). The user agreed with each.
    - The search sets the lowest gain before the first exposure value.
    - A search that fails, passes its limit, or whose last set fails gives the camera the held exposure and the
      gain from before the search. The camera is never left at the lowest gain.
    - A gain failure does not stop the exposure search. The warning is `gain_search_failed`.
    - When the camera reports another gain than the search set, the config stores the reported gain, with the
      warning.
    - The gain walk has its own limit of 5 s. A search can take 25 s, and the client waits 30 s.
    - On a camera with a gain walk, `add_light` is true only when the image is dark at the chosen gain.
    - The gain search lane does not change the fall back from 60 fps.
    - T-CAP-78 and T-CAP-288 run on the real cameras after the gain search lane is merged, under rule 8 of
      [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md).
19. A request that switches `MANUAL` to `AUTO` with a new focus also applies the focus (2026-12-08).

[ADR-8KWZ](8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md) holds the choices of the spec lane. Where it
differs from a rule of this entry, this entry wins, and the lane corrects the spec.

## Reason

These are the answers of the user. For Q1246 he gave the reason: focus does not change the frame rate, and gain
can.

## Open work

[open-work.md](../open-work.md)
