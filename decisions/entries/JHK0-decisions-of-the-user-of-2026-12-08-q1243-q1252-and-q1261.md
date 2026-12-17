# JHK0 — Decisions of the user of 2026-12-08: Q1243, Q1252 and Q1261

**Status:** accepted, 2026-12-08 (user, his answers of 2026-12-08; commit to dom/native-jpeg-next).

## Decision

The supervisor asked the user these questions. Each had a recommendation, and "yes" accepted it. This entry gives
each question in short form, not word for word.

The answers of the user, word for word:

- "Otherwise Q1243-1252 agree"
- "Q1261 yes"
- "Q1291 b" (a later answer of the same day; rule 4)
- "Q1320 - Q1322 agree"
- "Q1326 b" and "Otherwise Q1323-1329 agree" (the unattended session; rule 7)
- "Q1330-1332 agree" and "The 60fps lane is just to disable 60fps in the UI for now. We'll still want to run 60fps
  full certify tests" (rule 8)

The rules:

1. **Q1243.** The user confirms the three test changes of
   [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md). His first answer to them ended with
   a question mark.
2. **Q1252.** The branch `dom/native-jpeg` in the main folder moves by a fast-forward to the commit that holds the
   tile draw callback of [ADR-ASB7](ASB7-choices-of-the-tile-draw-callback-lane.md). FreeMoCap copies
   `skellycam-ui/src/player/` from that folder. Each later move of that branch needs a new word of the user.
3. **Q1261.** When the player is paused, stepped or moved to a frame, each camera shows row k of that frame.
   During play, the choice of the image stays by time (`specs/player.md` 7.3). The reason of the question: on a
   real take, a paused player showed row k+1 of one camera at frame k, and the 3D data of FreeMoCap for frame k
   comes from row k of each camera. This changes a rule that comes from the file format (SFF-783). It needs a
   spec change and a check against skellyfileformat before any code. Deferred on 2026-12-08 (Q1342 to Q1350),
   with the same-frame pause of the preview: the user reconsiders both when the lockstep gate is removed
   ([ADR-7HA2](7HA2-decisions-of-the-user-on-the-review-of-the-standalone-app-q1238-to-q1242.md)).

4. **Q1291.** Two tests show that the stall watch does not end a camera. The options were: (a) the two tests run
   on the test clock, (b) only F9 does, (c) neither does. The user chose (b). F9 (the watch is off in a close from
   the group flag) runs on the virtual clock, with the check that the watch makes at least 30 rounds in the close
   ([ADR-F4TX](F4TX-lane-l7-shorter-fake-waits-of-the-capture-tests.md)). The OpenCV stall-watch test that streams
   for 10 s stays in real time.

5. **Q1292.** T-PRV-43 failed one time on a loaded machine. The fake camera writer of the preview test server
   gave each frame the clock time of its wake-up, and a late wake-up moved the rate text outside 30.0 ± 0.5 fps.
   The options were: (a) keep the test and accept rare failures under load, (b) the fake writer gives each frame
   its scheduled time, as a hardware timestamp does, (c) a longer window for the rate, (d) T-PRV-43 alone under
   the exclusive lock. The user chose (b). No test, limit or tolerance changed. The user also confirmed the rule of
   [ADR-SV00](SV00-decision-of-the-user-on-docs-files-in-a-mixed-change.md) to the supervisor of the lanes.

6. **Q1320 to Q1322.** A lane made a table of the 63 proposed entries: what each decides, if it is built, and a
   recommendation. The user accepted the 41 routine entries on that table, not item by item (Q1320). FS8V, AT04, 8KWZ
   and 0XH1 stay proposed until their work is built and the user tested it (Q1321). The supervisor brings 18 entries
   to the user later, as one short question for each: Z7F3, 13D4, K9S3, 31CX, D2P6, G46F, 590X, VV21, AV1N, 241P,
   XCX0, SE4P, 5PZ6, 3SRX, FC1C, HQE5, 9GHT and 4PPS (Q1322).
   The status of an accepted entry changes in the commit that absorbs it: the read path of the log has no room
   for 41 more accepted entries.

7. **Q1323 to Q1329, an unattended session.** The supervisor goes on with the integration branch while the user is
   away: the lanes of step 3c, the 60 fps lane of [ADR-YR30](YR30-decisions-of-the-user-after-the-design-review-of-the-phase-7-spec-q1293-to-q1304.md)
   rule 10 with its design review, the camera key function for FreeMoCap, the same frame at a pause, and the
   first code lanes of phase 7 (Q1323). This replaces the place of the 60 fps lane in YR30 rule 11: the lane no
   longer waits for the real-camera tests of the user.
   - No push and no move into the main folder (Q1324).
   - The full run with no marker filter can run when the lanes of step 3c and the 60 fps lane are merged (Q1325).
   - The hardware tests of step 3c that need no hands can run: one camera at a time, the Kiyo Pro last. All
     hardware tests stop at the first wedge or the first restore that fails (Q1326 b).
   - A lane that needs a decision on camera safety, data loss or visible behaviour leaves that item unbuilt. It
     waits unmerged when it needs the item to be correct. The question waits for the user (Q1327).
   - The UI offers no 60 fps until the user tested 60 fps on his cameras (Q1328).
   - At most two build lanes run at one time (Q1329).

8. **Q1330 to Q1332, and 60 fps.** The hardware tests start only when the two last lanes of step 3c are merged
   after their reviews, the quick set passes on the merged head, and the FreeMoCap session does not use the
   cameras (Q1330). After a restore that fails on a camera that still answers, the supervisor makes one more
   restore with the restore call of the product, reads back, records both results, and stops all hardware tests.
   A wedged camera gets no call (Q1331). The cameras are the C930e, the c922 and the Kiyo Pro, in that order
   (Q1332). For now the 60 fps lane only keeps 60 fps off in the UI. The full run of certify still tests 60 fps.
   The change of the fall back (YR30 rule 10) is not built now.

## Reason

These are the answers of the user.

## Open work

[open-work.md](../open-work.md)
