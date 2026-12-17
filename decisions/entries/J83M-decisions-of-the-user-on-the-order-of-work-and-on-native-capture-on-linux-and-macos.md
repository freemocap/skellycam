# J83M — Decisions of the user on the order of work and on native capture on Linux and macOS

**Status:** absorbed into [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), [`.claude/skills/supervise-lanes/SKILL.md#branches`](../../.claude/skills/supervise-lanes/SKILL.md#branches), [`specs/unix-capture.md#435-controls`](../../specs/unix-capture.md#435-controls), [`specs/unix-capture.md#446-controls-m-15`](../../specs/unix-capture.md#446-controls-m-15), [`specs/unix-capture.md#49-source-selection-u`](../../specs/unix-capture.md#49-source-selection-u), [`specs/unix-capture.md#414-features-of-the-product-after-draft-2-j83m-13-fs8v-13`](../../specs/unix-capture.md#414-features-of-the-product-after-draft-2-j83m-13-fs8v-13), [`specs/unix-capture.md#415-build-order-and-code-lanes-j83m-12-yr30-6-fs8v-14`](../../specs/unix-capture.md#415-build-order-and-code-lanes-j83m-12-yr30-6-fs8v-14), [`specs/certify.md#109-the-full-run-on-the-machines-of-the-owner-the-alternatives-j83m-9-to-11`](../../specs/certify.md#109-the-full-run-on-the-machines-of-the-owner-the-alternatives-j83m-9-to-11), [`specs/player-legacy.md#phase-6-player-specification-step-6c-part-1-playback-of-freemocap-v1-recordings`](../../specs/player-legacy.md#phase-6-player-specification-step-6c-part-1-playback-of-freemocap-v1-recordings), 2026-12-08 (commit to dom/speed-f8-near; was accepted, 2026-12-08 (user, his words and answers of 2026-12-08; commit to dom/native-jpeg-next)).

## Decision

The words of the user on the order of work, word for word:

- "After Same frame at a pause, I want you to build out Linux and macOS native capture. The goal is to end up with
  what you think is the best route, so if a quick certify test passes, that's what gets used. Ensure the full
  certify test covers everything you need to verify your plan works, tests alternatives, and provide you with
  enough information to fix or implement changes."
- "After that is phase 6."
- "from now on, the main skellycam folder is the one being imported by freemocap, so must not be actively worked
  in - only merged into after successful tests in a separate worktree."

The supervisor then asked Q1263 to Q1281 in three rounds. Each question had a recommendation, and "yes" accepted
it. This entry gives the rules in short form, not the questions word for word. The answers, word for word:

- "Q1266 - All systems stay on OpenCV until a certify report from such a system passes."
- "Otherwise Q1263-1268 agree"
- "Q1270 - no - a successful full test on a system turns on native capture, and individual camera models are then
  treated as failing/need other routes."
- "Q1274 - 45 mins for a full run on all systems is ok. Once we've run on a few machines we need to re-visit the
  tests to prune the routes we know don't work/we don't want to take to bring the overall test time down."
- "Otherwise agree to Q1269-1277"
- "Q1278-1281 agree"

The rules:

1. **The order.** Step 3c items 1 and 2 (focus and gain). Then the same frame at a pause (Q1242 and Q1261 of
   [ADR-7HA2](7HA2-decisions-of-the-user-on-the-review-of-the-standalone-app-q1238-to-q1242.md) and
   [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md)). Then phase 7, native capture on
   Linux and macOS. Then phase 6. Then step 5c (repair after a crash), then step 5d (camera identity and the full
   capture info) (Q1276).
2. **Q1263.** Each stage ends with one full run and one push, on the word of the user each time.
3. **Q1268 and the main folder.** No work, test run or app start happens in the main folder. A tested commit of
   another worktree goes into it by a merge. Each move needs the word of the user, at the end of a stage.
4. **Q1264, Q1266.** Each Linux and macOS system uses the OpenCV source until a certify report of that system
   passes. No system is supported in advance. A later failure puts the system back on OpenCV, with a message.
5. **Q1269.** A full run on a machine of the user proves the route of a system. The result ships with SkellyCam
   as a verified row. On another machine of that system, a quick pass then turns native capture on. A system with
   no verified row needs a full run first.
6. **Q1270, Q1278.** Native capture turns on for a system, not for a camera model. A system is the OS key of the
   certify record (the Linux kernel major and minor version, the macOS major version) with the ABI. A new OS
   version makes the system unchecked again. This replaces rule 1 of
   [ADR-F2KY](F2KY-rulings-of-the-user-after-the-third-consistency-check.md) (per camera model). Its rules 2 to 4
   stay.
7. **Q1279.** The full run of a system is successful when the system checks pass and the gate checks pass for at
   least one camera model. Each model that fails goes on a list of failing models of that system.
8. **Q1280.** On a system that is on, a model that no report covers uses the native route at once. When its open
   or its rate check fails, SkellyCam opens it with OpenCV, records the model as failing on that machine, and asks
   the person to run certify and to send the report. Certify itself does not test the OpenCV route of a camera
   ([ADR-22EJ](22EJ-decisions-of-the-user-for-linux-and-macos-native-capture.md) item 2), but for rule 10.
9. **Q1271.** The stage starts with the three sign-off checks of `specs/certify.md` 3.6.4 (the open and close
   cycles, the take of 30 s, all cameras together). They are built and tested on Windows first. The Kiyo Pro takes
   part as each other camera, and it runs last.
10. **Q1272.** The full run on the machines of the user tests alternatives. Linux: the memory-mapped route, a
    second buffer method, each time source of the driver. macOS: each probe of the spec, with a short recording
    through each frame route that works. Both: the OpenCV block as a baseline. The baseline stays off for other
    persons.
11. **Q1265, Q1274.** The test machines are the PC of the user started in the latest Ubuntu with the four test
    cameras, and his Apple Silicon Mac. A full run can take 45 minutes on each system. The plan is two visits for
    each machine. After reports from a few machines, the routes that do not work or that are not wanted leave the
    test, to make the run shorter.
12. **Q1267, Q1273.** The frame path and the control path of the two systems are written before the first visit,
    against fakes. The product turns on in two steps, each with its push: first frames, modes, times and the rate
    check; then the controls (exposure, focus, gain, the restore).
13. **Q1281.** `specs/unix-capture.md` (draft 2) with the choices of
    [ADR-AT04](AT04-choices-of-the-linux-and-macos-capture-spec.md) is the base. It is brought up to date with the
    product and with this entry, and it gets a design review before any code.
14. **Q1275.** Phase 6 is the reader of FreeMoCap v1 recordings (`specs/player-legacy.md`). Audio in the player
    waits for the audio recording. This ends the "later" of Q1240 (ADR-7HA2 rule 3).
15. **Q1277.** The read of white balance and of power line frequency moves from step 3c to step 5d.

## Reason

These are the words and the answers of the user.

## Open work

[open-work.md](../open-work.md)
