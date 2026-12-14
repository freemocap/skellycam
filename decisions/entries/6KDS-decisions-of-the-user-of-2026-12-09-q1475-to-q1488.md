# 6KDS — Decisions of the user of 2026-12-09: Q1475 to Q1488

**Status:** superseded by [M778](M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md), 2026-12-14 (user, Q1509; commit to
dom/log-q1503; was accepted, 2026-12-09 (user; commit to dom/answers-q1475)).

## Decision

The supervisor asked numbered questions on 2026-12-09. Each question had a recommendation. "agree" accepted it.
The answer of the user, word for word: "Q1475 - no you can run it, if you wedge a camera let me know and I can fix it
when I'm back. / Q1476 - Q1488 agree". The questions are in the Evidence section.

The rules:

1. **Q1475.** The supervisor can run the certify focus step on real cameras while the user is away. The earlier
   rules stay: the cameras run one at a time, and each Kiyo Pro runs last
   ([ADR-NXJ2](NXJ2-decisions-of-the-user-of-2026-12-09-q1370-to-q1381.md)). At a wedge, the supervisor logs it,
   stops the hardware runs and tells the user. The user fixes the camera after the return.
2. **Q1476.** The focus check "comes before" the push means three things: the focus branch is merged, it is green
   on fake cameras, and it ran one time on real cameras. The push and the move of the main folder wait for that
   run. The reason of the user: the first write to a real camera must not be on a pushed branch that freemocap
   imports. The reading of the supervisor, not of the user: with rule 1, the run can occur while the user is away.
   Thus the push waits for the run, not for the presence of the user. The one-off push approval of Q1473
   ([ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md) rule 6) stays.
3. **Q1477.** When the `full` time limit ends while a camera has auto focus off, certify first switches auto focus
   on again, then stops. This is the same as the cancel rule of Q1469 (item 21 of entry C8GP, on the focus branch).
4. **Q1478.** A cancel waits at most 23 s for the restore. This is the hard limit. It replaces "at most about 10 s".
   The worst case is a write still in its apply, then the settle, then the restore write. A normal cancel takes
   about 3 s (item 22 of entry C8GP).
5. **Q1479.** An `open-failed` or a `timed-out` open in the focus step is a failed focus check only, with a notice.
   It does not fail the no-hang gate. A hang at the focus write still fails the no-hang gate (Q1470). The camera
   stays usable, and the row tells what occurred (item 20 of entry C8GP).
6. **Q1480.** T-CERT-153 lists the focus checks `auto-off:af` and `control:autofocus` as `full` only, in its list
   and in its spec row (Q1422, Q1423). This change of an existing test is approved.
7. **Q1481.** The entries 8HHG, SPZ0 and KK0S are accepted as they are. The entries C8GP and 6NQA wait for the
   code review. The entry W0QR waits for the next round.
8. **Q1482.** The UI clean-up branch merges now, after the focus branch, so that one full run covers both.
9. **Q1483.** The UI has no custom resolution size. The settings box offers only the sizes that the camera lists.
   The clean-up removes the code of the custom size field and its spec text.
10. **Q1484.** A second small clean-up lane comes after the push. It examines the about 12 other files that the app
    entry does not reach. It has one review round.
11. **Q1485.** No setting for the folder of the camera restore store now. The store stays in the skellycam data
    folder, under `camera_restore`. The setting that the freemocap session asked for waits until after the
    end-to-end test of the user, as a minor item.
12. **Q1486.** The kit wording of the open-work move-out rule is accepted: at 90 % of the limit, items move out by
    kind to "the normative document that owns the work". It goes after the hard-limit rule in the skill
    `change-decision-log`. The supervisor passes the words of the user to the kit session with no change.
13. **Q1487.** The kit rule "a test sends no request to a real service" goes in a new short "Tests" block of the
    kit `AGENTS.md`, because freemocap and skellytracker have the same risk.
14. **Q1488.** One docs lane after the push fixes the eight spec sentences that no longer agree with the code or a
    decision, for example in `specs/certify.md` 21.5 and `specs/windows-capture.md` 11.5.4. No decision changes.

## Reason

These are the answers of the user.

## Evidence

The questions, word for word, with the recommendation of each: [6KDS-questions-q1475-to-q1488.md](../evidence/6KDS-questions-q1475-to-q1488.md).

## Open work

[open-work.md](../open-work.md)
