# NXJ2 — Decisions of the user of 2026-12-09: Q1370 to Q1381

**Status:** absorbed into [`specs/player.md#91-prefetch-during-play`](../../specs/player.md#91-prefetch-during-play), [`specs/camera-requests.md#13b-the-search-at-an-open`](../../specs/camera-requests.md#13b-the-search-at-an-open), [`specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2`](../../specs/camera-requests.md#13d-gain-in-the-search-step-3c-item-2), [`specs/camera-requests.md#15-api`](../../specs/camera-requests.md#15-api), [`specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4`](../../specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4), [`specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain`](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-09 (user)). Q1370 to Q1378 and Q1379 to Q1381: "agree". Q1374: "always try the Kiyo Pro. Log when it wedges, ask the user for a replug."

## Decision

1. **Q1370.** The full-queue repair of the player is its own small UI lane. With a full queue and play off,
   the player reads the row that a new tile needs and closes the farthest queued image
   ([`specs/player.md`](../../specs/player.md) 9.1).
2. **Q1371.** When the put-back after a failed gain search also fails, the code makes no retry. With a
   read-back, the config and the warning give the real values. After an error with no read-back, the config
   keeps the held values, and the warning says that the camera did not confirm them
   ([`specs/camera-requests.md`](../../specs/camera-requests.md) 1.3d item 8 and 1.5).
3. **Q1372.** Only the children of a certify run ignore Ctrl-C. The detection child of the server keeps the
   default handling ([BRH4](BRH4-ctrl-c-and-the-child-processes-of-a-certify-run.md)).
4. **Q1373.** The hardware tests T-CAP-77 and T-CAP-287 also run with nobody at the machine. T-CAP-287 then
   runs without its replug part.
5. **Q1374, Q1379, Q1380, Q1381.** The Kiyo Pro is in each hardware run, last in the camera order. The run
   does not leave it out. At a wedge, the run must record the diagnostics, add the event to the local wedge
   data set, and ask the user for a replug. The run makes no further call to the wedged camera. A Kiyo Pro
   whose restore failed while it still answers gets the one more restore call of rule 8 of
   [JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md), as each other camera. A wedged
   Kiyo Pro gets no call. A Kiyo Pro wedge still stops each later hardware test of the run, because a camera
   detection opens each plugged camera. The wedge data set is local research. It is not in this repository.
6. **Q1375.** After a stopped hardware run, the run writes the state before and the last known state into
   its summary, and prints a "restore by hand" block. It writes nothing into the data folder of the app.
7. **Q1377.** `SEARCH_WAIT_LIMIT_S` of the exposure search is 40 s: the search of 20 s, the gain walk of
   5 s, two bounded sets of 5 s, and 5 s of margin. The wait of the UI stays 30 s (Q1338).
8. **Q1378.** The order of work: merge the Ctrl-C lane, then the certify command lane; the hardware run; one
   full run with no marker filter; then the supervisor asks for the push and for the move into the main
   folder. The queued lanes come after: the gentle stop at a cancel in `certify()`, the Markdown report for
   skellycertify and the certify 60 fps checks.
9. **Q1376** is void. Q1379 replaced it: the proposal to unplug the Kiyo Pro for the next run does not hold.

## Reason

The user decided each point on 2026-12-09. A wedge of the Kiyo Pro needs a replug, and a data set of the
wedges lets an agent find the cause.
