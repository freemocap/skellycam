# 2BWG — Decisions of the user of 2026-12-09: Q1382 to Q1403

**Status:** accepted, 2026-12-09 (user).

## Decision

The supervisor asked Q1382 to Q1403. Each question had a recommendation, and "agree" accepted it. The answers of
the user, word for word:

- "Q1383 - Linux and macOS have no focus or gain control until phase 7 is built"
- "Q1384 - yes, but do not ever suggest raising the limit. It is a hard limit. If it keeps being hit, then new rules
  are needed for absorbing/moving out items. Re-wording existing items to get lower character limits is also
  forbidden unless it is a major consolidation of entries. This should be a kit change to clarify it."
- "Q1395 - do not convert name change only takes, just open them without complaining."
- "Q1398 - what local wording was lost?"
- "Q1399 - when would a camera have no sequence numbers and what's the difference between <label>:time-gaps
  and<label>:sequence?"
- "Otherwise Q1382-1403 agree"

The rules:

1. **Q1382.** `tools/check_line_ends.py` does not clear the `GIT_*` variables, because the commit hook needs
   `GIT_INDEX_FILE`. The plan to clear them is dropped. There is no kit proposal for it.
2. **Q1383.** Rule 6 of [ADR-AP5N](AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md)
   replaces answer V5 of [ADR-8MTY](8MTY-answers-v1-to-v7-of-the-user-to-the-3b-and-3c-tests.md) for focus and gain:
   the OpenCV source gets no focus write and no gain write. Thus Linux and macOS have no focus control and no gain
   control until phase 7 is built. The supervisor reads the answer as an agreement, with that result known. 8MTY is
   absorbed.
3. **Q1384.** One docs lane moves the text of the open-work items into the spec that owns the work, and deletes the
   finished items. The size limit of an `open-work.md` is a hard limit:
   - An agent must not propose to raise it.
   - When a file reaches its limit again and again, new rules to absorb items or to move items out are necessary.
   - An edit that only rewords an existing item to make it shorter is forbidden. The one exception is a major
     consolidation of entries.

   The kit text must state these three rules. A later lane makes that kit change through
   `uv run python tools/kit_sync.py propose`.
4. **Q1403.** The compare of the state of a camera before the open and after the close records the gain value. When
   auto exposure is on before and after, the compare does not compare the gain value. It compares the gain value
   only when auto exposure is off. The read-back of a gain that T-CAP-78 sets gets no tolerance now. Another lane
   changes the test and the spec row.
5. **The accepted entries.** The user accepts these proposed entries:
   - Q1385, [ADR-Z7F3](Z7F3-choices-of-fix-lane-3.md): each item, also item 3 (camera safety). FreeMoCap must send
     `retry_camera_ids`.
   - Q1386, [ADR-13D4](13D4-choices-of-the-hot-plug-lane.md). A test by hand is still owed.
   - Q1387, [ADR-K9S3](K9S3-choices-of-the-hung-camera-design-lane.md); Q1388,
     [ADR-31CX](31CX-choices-of-the-first-build-review-of-the-hung-camera.md).
   - Q1389, [ADR-D2P6](D2P6-choices-of-the-tile-controls-lane.md): items 1, 2 and 4 of G46F replace its items 4, 5
     and 7. Q1390, [ADR-G46F](G46F-choices-of-the-tile-style-lane.md).
   - Q1391, [ADR-590X](590X-choices-of-the-ui-messages-lane.md): items 1 to 9 and the answers (a) to (e).
   - Q1392, [ADR-VV21](VV21-choices-of-the-ring-warning-and-bundled-font-lane.md); Q1393,
     [ADR-AV1N](AV1N-choices-of-the-preview-group-frame-lane.md); Q1394,
     [ADR-241P](241P-choices-of-the-design-of-the-first-public-api-lane.md); Q1396,
     [ADR-SE4P](SE4P-choices-of-the-upstream-development-merge-lane.md); Q1397,
     [ADR-5PZ6](5PZ6-choices-of-the-design-of-the-unseen-camera-processes.md).
   - Q1400, [ADR-HQE5](HQE5-choices-of-fix-lane-4.md) items 1 to 3. FreeMoCap on Linux must set `spawn`.
   - Q1401, [ADR-9GHT](9GHT-choices-of-the-answers-lane-of-q929-to-q955.md). Item 1: the check of `ready` and the
     check of more than 30 passes move into the `pace` test, and a blocking check of at least one pass stays. This
     test change is not built. Item 2: a tolerance of 1.5 s for "same process". Items 3 and 4 are overtaken: K907 is
     rejected, and VTW3 and KXQ9 are absorbed.
   - Q1402, [ADR-4PPS](4PPS-choices-of-the-answers-lane-of-q842-to-q856.md) items 5 and 7.
6. **Not decided here.** Q1395: the user changed the proposal of
   [ADR-XCX0](XCX0-choices-of-the-format-sync-to-skellyspecs.md) (his words above). XCX0 records the result. Q1398
   ([ADR-3SRX](3SRX-choices-of-the-kit-sync-pilot.md)) and Q1399
   ([ADR-FC1C](FC1C-choices-of-the-spec-integration.md) item 13): the user asked questions back. These stay open.

## Reason

These are the answers of the user.

## Open work

[open-work.md](../open-work.md)
