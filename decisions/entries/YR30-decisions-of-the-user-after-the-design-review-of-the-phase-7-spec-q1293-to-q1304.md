# YR30 — Decisions of the user after the design reviews of the phase 7 spec: Q1293 to Q1319

**Status:** absorbed into [`specs/unix-capture.md#45-exposure-the-source-parts`](../../specs/unix-capture.md#45-exposure-the-source-parts), [`specs/unix-capture.md#49-source-selection-u`](../../specs/unix-capture.md#49-source-selection-u), [`specs/unix-capture.md#415-build-order-and-code-lanes-j83m-12-yr30-6-fs8v-14`](../../specs/unix-capture.md#415-build-order-and-code-lanes-j83m-12-yr30-6-fs8v-14), [`specs/certify.md#107-macos-the-approach-probes-for-exposure-and-for-the-cameras-jpeg-u-a`](../../specs/certify.md#107-macos-the-approach-probes-for-exposure-and-for-the-cameras-jpeg-u-a), [`specs/certify.md#109-the-full-run-on-the-machines-of-the-owner-the-alternatives-j83m-9-to-11`](../../specs/certify.md#109-the-full-run-on-the-machines-of-the-owner-the-alternatives-j83m-9-to-11), [`specs/certify.md#113-how-the-product-uses-it-u`](../../specs/certify.md#113-how-the-product-uses-it-u), [`specs/camera-requests.md#24-the-real-60-fps-check-and-the-fall-back`](../../specs/camera-requests.md#24-the-real-60-fps-check-and-the-fall-back), 2026-12-08 (commit to dom/speed-f8-near; was accepted, 2026-12-08 (user, his answers of 2026-12-08; commit to dom/native-jpeg-next)).

## Decision

Three design reviews of the phase 7 spec update found points that only the user can decide. The supervisor asked
Q1293 to Q1319 in six rounds. Each question had a recommendation, and "yes" accepted it. The later answers
replace some earlier ones. This entry gives only the rules that stay, in short form. The answers of the user that
were not a plain agreement, word for word:

- "Q1296 - a quick test that runs with a single camera and fails is not conclusive for general testing purposes,
  but it proves that system with that camera will fail when running native capture, so should switch that system
  back to OpenCV until things change (different camera, new software version, or OS update)."
- "Q1304 if you get to that scenario, the issue is the camera model, not the native vs opencv path, so just fail
  the camera"
- "Q1305 & 1306 - a failing camera should not force a fallback to OpenCV. Only a complete lack of native capture
  working forces a fallback to OpenCV."
- "Q1308 - agree, but "At 60 fps the group already falls back to 30 fps by itself" must not be true. If the group
  can't start at the selected frame rate, it must fail loudly and say so, not silently fall back to a lower frame
  rate."
- "Q1314 - for now, all alternatives run, because we need to gather as much data as possible with the minimum
  number of certify runs. This may be relaxed later."
- "Q1316-1317 - a wedge specifically means the camera no longer responds to any future calls and needs a replug."

These rules add to [ADR-J83M](J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md).
Rules 1 and 2 replace the step back to OpenCV of its rule 8. Rule 6 replaces the two turn-on steps of its rule 12.

1. **Q1310, Q1318.** A machine uses native capture when its system checks pass and at least one tested camera
   model passes on it. It uses OpenCV for all cameras only when native capture does not work at all: a system check
   fails, or no tested camera passes. A quick run with one camera that fails, on a machine with no other passing
   camera, is this case. A quick pass of a model that a failed full run did not include turns native capture on,
   on a system with a verified row. A person can put the whole machine on OpenCV with a setting.
2. **Q1304, Q1305, Q1306.** On a machine with native capture, a camera that fails on it fails with its error.
   SkellyCam never opens it with OpenCV, and it never changes the source of another camera. Thus a group never
   has two sources (Q1302).
3. **Q1316, Q1319 (a).** A wedge is the state of the words above: the camera answers no call and needs a replug.
   It can come at an open or while the camera streams. No first frame alone is not a wedge. Linux and macOS
   treat a wedge as Windows does: the camera is dead until its replug, SkellyCam makes no call to it, and a
   message asks for the replug. After the replug the camera opens again on native capture. No failure of a
   camera is recorded across a replug or a restart. This replaces the wedge record of Q1294 and Q1311, and Q1317.
4. **Q1295, Q1309.** Not enough USB bandwidth and no matching mode give the error of today. A failed set of the
   exposure at an open fails the camera, as on Windows. A failed set of focus or gain gives only a warning.
5. **Q1293, Q1314, Q1315.** In the full run, the probes of alternatives run after all the gate checks. The Kiyo
   Pro runs last. Each probe runs in each full run, of each person. This can change later. A probe that hangs a
   camera after its model passed the gate gives only a fact in the report: the model keeps its pass.
6. **Q1298.** The product turns native capture on in one step. All code is written before the first visit. The
   full run tests the frames and the controls on the machines of the user. No native source runs without its
   exposure control.
7. **Q1299, Q1308.** A rate failure in the app never records a camera model, in `MANUAL` and in `AUTO`. A slow
   camera behaves as on Windows, with the text "Camera is slow. Try adding more light". The rate check of certify
   finds a native route that is slow by itself.
8. **Q1300, Q1307.** A quick run never overrules a full run. A model that failed the gate of a full run, and a
   system that a full run turned off, return only by a full run that passes on that machine. Rule 1 has the one
   exception.
9. **Q1301.** One certify probe on Linux reads the clock data of the camera (PTS and SCR) from the metadata
   node. It only reads. The product stays at tier 0.
10. **Q1312.** On each system, a request for 60 fps never changes the rate by itself. A camera that cannot hold
    60 fps fails with the text "This camera cannot hold 60 fps. Pick 30 fps or add light." The other cameras of
    the group run at 60 fps. This replaces the fall back to 30 fps of `specs/camera-requests.md` 2.4.
11. **Q1313.** The change of rule 10 is its own lane with a design review. It comes after the lanes of step 3c
    and the real-camera tests of the user, before the first full run and push.

A model that failed the gate of a full run still gets its try at an open. The app shows that it failed the
camera check. This is the reading of the supervisor of rules 2 and 3.

## Reason

These are the answers of the user. The reviews showed that a blend of sources puts two kinds of exposure and of
frame time in one recording, and that a record of a failure needs many rules. The facts about Linux and macOS
in these rules are not verified [NV] until a certify report gives them.

## Open work

[open-work.md](../open-work.md)
