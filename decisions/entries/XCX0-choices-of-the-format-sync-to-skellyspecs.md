# XCX0 — Choices of the format sync to skellyspecs

**Status:** accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md); commit to dom/answers-q1462; was proposed, 2026-12-09 (agent; waits for the user. Items 1 to 3 and 7 are the choices of the lane of Q1123 and Q1124 of [ADR-CY2V](CY2V-decisions-of-the-user-on-the-format-sync-to-skellyspecs.md), branch `dom/format-sync-2`, 2026-12-02. Item 6 is a choice of the lane that built the rule of [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md), branch `dom/old-name-takes`.)). It stays accepted: no absorb document states item 7 for section 18 of `recorder.md` (its sentences keep the old name). Items 4 and 5 are void, and item 6 is complete.

## Decision

1. **The pin and the checkout.** T-REC-37 finds the format in `SKELLYSPECS_DIR` or `../skellyspecs`,
   and exports `pyproject.toml` and `recording-files/tests/conformance/`. `recorder.yml` checks out
   `domisjustanumber/skellyspecs` at `SKELLYSPECS_COMMIT`. T-REC-37 also checks that the workflow
   pin is the pin of `sff_expected.py`.
2. **The expected results of T-REC-37.** One new row: `test_sft_712_jpeg_bytes[raw_source_nv12]`
   fails, as `[raw_source]` does: the recorder takes JPEG only. skellyspecs ADR-KJ91 (`NV12` in
   `capture_format`) needs no code: the writer writes `NV12` since Q808.
3. **One name.** `FORMAT_FIELD` of `folder_files.py` holds `skellyspecs`. The manifest, the capture
   info and the sidecar header use it. (Void after
   [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md): the tests that wrote a take with the old name are deleted.)
4. **Void.** The choices of the reader that accepted the old name (what "differs only by the name" is
   in the bytes, file by file, only the first line of a sidecar) are void: no code knows the old name
   (Q1409, Q1410, [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md)).
5. **Void.** See item 4.
6. **Deleted.** The converter `convert_old_name.py` and its tests, the `open_error` member of the
   playback list, `RENAMED_TAKE` and `openRoute`. T-REC-54 to T-REC-58 and T-PLAY-100 are retired. (Void after
   [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md): the backend no longer lists a take with the old name as a take.)
7. **Not changed.** The pin of `specs/player-legacy.md` stays `fd41818e4`: that commit is on the
   format branch `dom/v1-player-rules`, not in `cf6dcc2`. The example path `../skellyfileformat/spec/`
   of `AGENTS.md` and `kit.toml` stays: it is kit text, and a change of its value needs a kit pull.
   The sentences of section 18 of `recorder.md` keep the old name: they record decisions of that time.

## Reason

- Items 1 and 2: T-REC-37 must run the tests of the pinned commit through the paths of that commit.
- Item 3: one constant holds the name for the writer and its tests.
- Items 4 and 5: void ([ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md)).
- Item 6: after [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md) nothing
  uses them. The converter changed the files of the user in place.

## Alternatives rejected

- A reader that refuses the old name, with a message that names a one-line converter, and a converter
  that rewrites the names and the manifest `sha256` in place (the first form of this entry): the user
  rejected it (Q1395, [ADR-H606](H606-decision-of-the-user-on-takes-with-the-old-name-q1395.md)).
- A converter that writes the JSON again with `json.dumps`: it can change bytes other than the name.
