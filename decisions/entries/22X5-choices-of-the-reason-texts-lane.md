# 22X5 — Choices of the reason texts lane: format 1.12.0, the list column, the read path, two report facts

**Status:** absorbed into [`specs/certify.md#38-format-1120-and-the-reason-texts-u-q1512`](../../specs/certify.md#38-format-1120-and-the-reason-texts-u-q1512), [`specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p`](../../specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p), 2026-12-10 (commit to dom/native-jpeg-next; was accepted, 2026-12-10 (user, Q1512; commit to dom/reason-texts; was proposed, 2026-12-10 (agent; a relay from a FreeMoCap session))).

## Decision

The user accepted these choices and the build in Q1512, with an ASCII `x` in the text of `below-floor`. The rules are in
[`specs/certify.md`](../../specs/certify.md#38-format-1120-and-the-reason-texts-u-q1512) 3.8 and the test rows T-CERT-295
to T-CERT-299.

1. The source. A FreeMoCap session relayed on 2026-12-10 that the user decided there (its Q8) that the camera texts
   of FreeMoCap move into the list of skellycam. This entry treats it as a relay, not as a decision of the user to
   skellycam. The contract is `report-format.md` at commit `bb8f5f7` of skellycertify (format 1.12.0,
   skellycertify ADR-MC3T).
2. The list form. The table "Codes of skellycam" of `skellycam/REASON_CODES.md` gets the third column
   `Text for the person`. It is the first table of the file with the cells `Code` and `Text for the person`, as the
   reader of FreeMoCap needs (a supervisor message of 2026-12-10). A cell holds a text or exactly
   `A note for the team: no row.`, the spelling of C 5.3. The tables "Common codes" and "Notice codes" do not change.
3. The texts. Each code of that table that item 15 of the FreeMoCap plan of commit `e18cc832` has (freemocap
   ADR-3BJ7) gets that text, word for word: 65 texts. The 7 codes of the table that the relay names as notes get the
   mark. The row `<ExceptionClass>` gets `did not pass a check`. The list gives no row to a common code of C 5.3,
   also `gpu-busy`, `interrupted` and `not-selected` (T-CERT-296), because C 5.3 gives their texts. The build adds the rows `camera-wedged` and `camera-not-restored` with the texts of item 15,
   with the change of T-CERT-30 and T-CERT-67 that they need.
4. The read path for a host is the file `REASON_CODES.md` of the package folder, found with
   `importlib.util.find_spec("skellycam")`. There is no Python function. The package data and `skellycam.spec` ship
   the file. A frozen host adds `collect_data_files("skellycam", includes=["REASON_CODES.md"])`.
5. The raw mode fact. The rows `<label>:detect` and `<label>:detect:mjpg-mode` get `has_raw_720p30`: a YUY2 or
   NV12 mode of `capture_modes` at 1280x720 and 30 fps or more, or `null` when the modes were not read.
6. The focus fact. In the table "Which camera gets a write" of 5.4.1, a new row before the row of
   `focus-not-settable` gives `no-auto-focus` when `auto_supported` is false or `min` equals `max`. No write in
   either case. A range with `min` and `max` `null` is not known, so it does not match the new row.
7. The schema moves to `skellycertify.report/1.12.0` only when T-CERT-295 and T-CERT-296 pass.

## Reason

- C 5.4 asks each package to give each reason code a text or the mark of a note, and to keep one text for each
  code. A reader of FreeMoCap takes the first table with `Code` and `Text for the person`. So the column is on the
  first such table, and the table of the notices stays after it.
- C 4.2 part 8 takes the text of a common code from C 5.3, and C 5.3 gives no text to a code of
  `evidence.reasons`. So the contract owns those texts, not FreeMoCap and not skellycam.
- `import skellycam` attaches the warning pipe and starts beartype. A host that only needs the texts reads the file
  and does not import the package.
- With `camera-wedged` and `camera-not-restored` in the first table, T-CERT-30 and T-CERT-67 must read the table
  "Notice codes".
- Only Media Foundation fills `capture_modes` today, and the OpenCV detection does not read modes. `null` keeps a
  fact that is not known apart from `false`.
- `settable` is false only on a source with `takes_focus_gain` false. Such a source can still give
  `auto_supported` and a range through `control_ranges()`. The new row uses that fact before the write. On a
  source that sets focus, the old row of `no-auto-focus` already took the same cases, so the result there does not
  change.

## Evidence

Code facts at commit `8f5818ce8`: `detect_rows` in `skellycam/core/certify/session.py` reads only
`supported_modes`. `focus_camera` in the same file tests `settable` before `auto_supported`. `_publish_controls` in
`skellycam/core/camera/capture/camera_loop.py` sets `settable` from `takes_focus_gain` and `auto_supported` from
`control_ranges()`. Only `skellycam/core/camera/capture/media_foundation/detect.py` fills `capture_modes`.
`OpenCVSource` in `skellycam/core/camera/capture/opencv_source.py` has `takes_focus_gain = False` and no
`control_ranges()`. The comparison of the two lists: item 15 has 78 texts and 8 notes. Each of these 86 codes is in
the list. The list has two rows that item 15 does not have: `<ExceptionClass>` and `camera-focus-off`. At the spec
commit, the text of `below-floor` held U+00D7, which rule 18 of C 6 does not allow; it now has an ASCII `x`. `uv build`
of commit `8f5818ce8` into a temporary folder gave an sdist and a wheel whose only data files are
`known_cameras.json` and `build_info.json`. After the build they also hold the list.

## Alternatives rejected

- The texts of item 15 for the common codes: part 8 of C 4.2 takes the text of a common code from C 5.3.
- A copy of the texts of C 5.3 in the table "Common codes": it is the first table, so a reader of the first table
  would miss the codes of skellycam. It is also a copy of data that the contract owns.
- A column `Reason text` on each table: the reader of FreeMoCap looks for `Text for the person`.
- A function `skellycam.certify_reason_texts()`: a host must import skellycam to call it.
- A number for the focus case: part 8 of C 4.2 finds the text by the code, so a number cannot make the row a note.
- A reorder that moves the full row of `no-auto-focus` before `focus-not-settable`: on the OpenCV source
  `auto_supported` is always `null`, so each camera there would read as a camera with no auto focus.
- A copy of the texts in the code: two copies can differ, and C 5.4 asks for one text.
