# J0T5 — Decisions of the user on the test speed review

**Status:** accepted, 2026-12-08 (user, his answers of 2026-12-08; commit to dom/speed-l1-docs).

## Decision

On 2026-12-08 a review examined the time of the test suite. The supervisor asked the user the questions below.
Rule Q912 says that no test is skipped, loosened or dropped without an answer of the user. The answers below are
those answers. Only the text in quotation marks is the words of the user, word for word. The item lists, the
"Meaning" columns and the proposal are the descriptions of the supervisor.

### 1. Six coverage trade-offs

The supervisor gave the user a list of six coverage trade-offs. The answer of the user, word for word:

- "add items 1, 3 and 4 as described, and leave items 2, 5 and 6 out?"

The items, as the supervisor describes them:

1. **In.** The 1108-frame sample recording (marker `sample_data`) leaves the CI push runs. Line 62 of
   `.github/workflows/test.yml` gets `and not sample_data`. The full run before a push still runs it. The 222-frame
   clip still runs on each CI OS.
2. **Out.** The forced-exit test of `test_second_ctrl_c.py` uses Ctrl-C only.
3. **In.** Only `test_session_child_runs_the_product_path[quick]` (`skellycam/tests/certify/test_certify.py`) is
   dropped. The `[full]` case stays. T-CERT-151 and T-CERT-01 keep both levels.
4. **In.** T-CAP-80 gets a short first-frame limit and a check that `FIRST_FRAME_TIMEOUT_S == 5.0`. This is an edit
   of its row in `specs/windows-capture.md`. T-CAP-110 gets a 2 s take only after a check that the take end does
   not depend on the take length. If it does, T-CAP-110 keeps the 10 s take, and the lane reports it.
5. **Out.** `test_review_1` runs on THREAD workers.
6. **Out.** An environment override of the 10 s heartbeat timeout.

### 2. Q912 answers

The user ticked options in a question tool. Unticked options stay out.

Question 1, word for word:

> Rule Q912 (no test skipped, loosened or dropped without your answer): which of these SHORTER-WAIT changes may the
> Phase 2 test lanes make? Each keeps every assert; it shortens a wait that the fake camera or the test itself
> makes, not a product limit. Unticked items stay out.

The "Meaning" column is the description of the supervisor.

| Option | Ticked | Meaning |
|---|---|---|
| "Shorter fake hangs" | yes | The fake camera hangs for a shorter time than the 5 s `BOUNDED_CALL_LIMIT_S`, through a field of `FakeSourceFactory` or `FakeScript`. The tests of the product limit keep the 5 s hang. |
| "20-frame warm-up" | yes | The `capture_app` fixture uses a warm-up of 20 frames, not 90. |
| "Shorter no-trip windows" | no | Shorter waits in which a test shows that a watch does not trip, for example the window cuts of the stall watch tests. |
| "T-CERT-165 faster fake" | no | The fake of T-CERT-165 runs at a rate of 300. |

Question 2, word for word:

> Rule Q912: which of these REPLACE-OR-MOVE changes may the Phase 2 test lanes make? Unticked items stay out.

The "Meaning" column is the description of the supervisor.

| Option | Ticked | Meaning |
|---|---|---|
| "T-CERT-164 stand-in" | yes | T-CERT-164 uses a stand-in session that sends the `hung` row and the release fact, as T-CERT-172 does. It does not run a real-time session. |
| "recorder_slow markers" | yes | The recorder tests that run longer than 10 s, also the slow tests of `test_second_ctrl_c.py`, get the marker `recorder_slow`. The quick command leaves them out. |
| "Merge review2 N6 into N3" | yes | The N6 check (the camera processes log in the work folder) moves into the progress callback of N3. One child run serves the two checks. |

### 3. Phase 3

The answer of the user, word for word:

- "Agree with your proposal for phase 3"

The proposal, as the supervisor describes it:

1. A small test classifier in `tools/`, with a tool test. It is built beside step 3c. It maps a change to the tests
   that the change must run.
2. An import graph of the tests only if an audit shows waste.
3. A pre-push stamp, CI job filters and a study of `pytest-xdist` wait until after the full run after step 3c.

### 4. Q1282: three shorter product waits in the certify tests

On 2026-12-08 the supervisor asked Q1282 about three patches of the certify test lane. Each patch gives a product
constant a shorter value in a test only. The options were: (a) accept all three, (b) accept 2 and 3, (c) accept
none. The answer of the user, word for word:

- "Q1282 b"

1. **Out.** A heartbeat limit of 5 s in the camera processes of T-CERT-15. The limit stays at 10 s there.
2. **In.** `PROGRESS_GAP_S` is 0 in the certify tests. T-CERT-17 keeps the real gap and checks it.
3. **In.** `GRACE_S` is 0.5 in review2 N4 and in T-CERT-218.

### 5. Q1283 to Q1290: what the speed lanes did not build

On 2026-12-08 the supervisor asked Q1283 to Q1290, with the descriptions of the lanes. The answers of the user,
word for word:

- "Q1286 no - leave them as they are."
- "Otherwise Q1283-1290 agree"

1. **Q1283.** The certify thread-session tests keep the real wait of 1.1 s between two control reads.
2. **Q1284.** T-CERT-15 keeps the real exit limit of 5 s.
3. **Q1285.** The fake camera close of review2 N3 stays at 2.0 s.
4. **Q1286.** The fixed waits of the recorder tests stay as they are.
5. **Q1287.** The two other recorder tests over 10 s get the marker `recorder_slow`: the slow-stop signal test of
   `test_take_end_cancel.py` and T-REC-31.
6. **Q1288.** A small test lane adds a test that the control thread ends a hung camera process.
7. **Q1289.** A small test lane adds a test that the video file writes each frame to disk at once.
8. **Q1290.** T-CERT-151 keeps its real hang of 5 s.

## Reason

These are the answers of the user. Rule Q912 needs them before a lane skips, loosens or drops a test. The merger
of the Phase 2 lanes checks each test change against this entry. The reading of these answers as lane rules is in
[ADR-SE6K](SE6K-when-to-run-table-in-agents-md.md) (proposed).
