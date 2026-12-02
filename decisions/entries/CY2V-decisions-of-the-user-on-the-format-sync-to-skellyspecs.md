# CY2V — Decisions of the user on the format sync to skellyspecs, Q1123 and Q1124

**Status:** absorbed into [`specs/recorder.md#0-how-to-read-this-spec`](../../specs/recorder.md#0-how-to-read-this-spec), [`specs/recorder.md#65-the-timing-sidecar-csv`](../../specs/recorder.md#65-the-timing-sidecar-csv), [`specs/recorder.md#66-the-manifest`](../../specs/recorder.md#66-the-manifest), [`specs/recorder.md#67-the-capture-info-json`](../../specs/recorder.md#67-the-capture-info-json), [`specs/recorder.md#610-a-take-with-the-old-in-file-name-the-converter`](../../specs/recorder.md#610-a-take-with-the-old-in-file-name-the-converter), [`specs/recorder.md#123-conformance-check-against-skellyspecs`](../../specs/recorder.md#123-conformance-check-against-skellyspecs), [`specs/player.md#0-how-to-read-this-spec`](../../specs/player.md#0-how-to-read-this-spec), [`specs/player.md#64-device-pairs-takes-and-counts`](../../specs/player.md#64-device-pairs-takes-and-counts), [`specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31`](../../specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31), 2026-12-02 (commit to dom/format-sync-2; was accepted, 2026-12-02 (user, Q1123 and Q1124, relayed by the supervisor)).

## Decision

The user wrote: "Agree to Q1119-Q1124". Each question was worded so that "yes" accepts it.

1. **Q1123.** A format-sync lane in skellycam: the new pin, skellyspecs commit
   `cf6dcc23b87952e7bdb1ed3be785b93f7b8dd8bd`; the in-file name `skellyspecs` in the writer and in
   the reader; the spec links moved to `skellyspecs`. It comes before the FreeMoCap work.
2. **Q1124.** The takes on the machine of the user that have the old in-file name are converted (a
   one-off rewrite of the field), not read as they are. The user gave his word for this change of his
   recordings here.

The format decision is skellyspecs ADR-6PNN
([permalink](https://github.com/domisjustanumber/skellyspecs/blob/cf6dcc23b87952e7bdb1ed3be785b93f7b8dd8bd/recording-files/decisions/entries/6PNN-format-field-skellyspecs.md)),
accepted by the user on 2026-11-23: the first field of each file is `skellyspecs`, and a reader does
not accept `skellyfileformat`. The choices of the lane are in
[ADR-XCX0](XCX0-choices-of-the-format-sync-to-skellyspecs.md).

## Reason

The decisions of the user of 2026-12-02. The format repository was renamed, and its files moved;
skellycam did not follow.
