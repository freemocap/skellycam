# XCX0 — Choices of the format sync to skellyspecs

**Status:** proposed, 2026-12-02 (an agent made these choices to build Q1123 and Q1124 of
[ADR-CY2V](CY2V-decisions-of-the-user-on-the-format-sync-to-skellyspecs.md); branch
`dom/format-sync-2`).

## Decision

1. **The pin and the checkout.** T-REC-37 finds the format in `SKELLYSPECS_DIR` or `../skellyspecs`,
   and exports `pyproject.toml` and `recording-files/tests/conformance/`. `recorder.yml` checks out
   `domisjustanumber/skellyspecs` at `SKELLYSPECS_COMMIT`. T-REC-37 also checks that the workflow
   pin is the pin of `sff_expected.py`.
2. **The expected results of T-REC-37.** One new row: `test_sft_712_jpeg_bytes[raw_source_nv12]`
   fails, as `[raw_source]` does: the recorder takes JPEG only. skellyspecs ADR-KJ91 (`NV12` in
   `capture_format`) needs no code: the writer writes `NV12` since Q808.
3. **One name.** `FORMAT_FIELD` of `folder_files.py` holds `skellyspecs`. The manifest, the capture
   info and the sidecar header use it. The converter tests write a take with the old name through the
   old code path: they set it to `skellyfileformat`.
4. **A take with the old name in the player.** The TypeScript reader does not accept it (SFF-864).
   The backend lists it as a take (`needs_new_player: true`) with `open_error`: the text of
   `recorder.md` 10 item 14. The recording browser shows `open_error` at the click, with no route and
   no other request (`openRoute`). A folder picked in the dialog has no list entry: the route sends it
   to the player of today, and the two old video endpoints give HTTP 409 with the same text. The text
   is only in the backend (`RENAMED_TAKE`). No new i18n key, as for the "needs the new player" text.
5. **The converter** (`recorder.md` 6.10): the module `convert_old_name.py` of the take recorder, run
   with `python -m`. It changes only the member name, the first line of a sidecar and the manifest
   `sha256` of a changed file that matched before. It keeps `writer`, `state` and each warning. It
   does not read the media files. It refuses a take with any other file that holds the old name as a
   format field (a JSON member name or a header line), because a journal needs a rewrite of its own;
   the old name in a value does not count. It searches those files in parts of 1 MiB. It refuses a
   read-only file before any write. It writes the manifest last, under the lock, and makes a missing
   `.processing.lock` only when it has a change.
6. **Not changed.** The pin of `specs/player-legacy.md` stays `fd41818e4`: that commit is on the
   format branch `dom/v1-player-rules`, not in `cf6dcc2`. The example path `../skellyfileformat/spec/`
   of `AGENTS.md` and `kit.toml` stays: it is kit text, and a change of its value needs a kit pull.
   The sentences of section 18 of `recorder.md` keep the old name: they record decisions of that time.

## Reason

- Items 1 and 2: T-REC-37 must run the tests of the pinned commit through the paths of that commit.
- Item 3: one constant makes the old take with the code that wrote it, not a copy of that code.
- Item 4: one text, in one place, tells the user what to do. A generic error does not.
- Item 5: the format has a hash of the capture info in the manifest (SFF-723); the row CRCs do not
  cover the header (SFF-744). A whole-file write keeps each file old or new after a crash.

## Alternatives rejected

- A player that reads the old name: the format and Q1124 reject it.
- A converter that writes the JSON again with `json.dumps`: it can change bytes other than the name.
