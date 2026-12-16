# F915 — Decisions of the user on a cancelled check, the skellyspecs citation of 3.10 and T-CERT-86

**Status:** absorbed into
[`specs/certify.md#25-checked-camera-models-and-the-local-record-u-a`](../../specs/certify.md#25-checked-camera-models-and-the-local-record-u-a),
[`specs/certify.md#355-addition-4-the-camera-inventory-u-q557`](../../specs/certify.md#355-addition-4-the-camera-inventory-u-q557),
[`specs/certify.md#3511-the-logs-of-the-last-run-u-q559-q572`](../../specs/certify.md#3511-the-logs-of-the-last-run-u-q559-q572),
[`specs/certify.md#310-the-new-certification-checks-format-1130-alpha3-u-new-checks-q2-to-q10-p`](../../specs/certify.md#310-the-new-certification-checks-format-1130-alpha3-u-new-checks-q2-to-q10-p),
[`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code),
2026-12-16 (commit to dom/shared-ui-package; was accepted, 2026-12-16 (user, Q1702 to Q1704)).

## Decision

1. Q1702. A camera check that the person cancels does not count as checked, so the pop-up of an unchecked model
   comes again for that model. A cancel by the person (`cancelled`) and an abandon (`abandoned`: the app or the
   caller closes during the check) write no row of the record of checked models for any model of the run. Each model
   that the check opened stays unchecked. The end of the quick budget (`over-budget`) and each check that ends with
   no cancel still write their rows, also `partial`, and count as checked, as before. An earlier row of the same
   model stays valid after a later cancelled check. This replaces the rule of U CR33
   ([ADR-BE76](BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)) that a cancel in the open
   step writes the row.
2. Q1703. `specs/certify.md` 3.10 and [ADR-7HHJ](7HHJ-choices-of-the-new-certification-checks.md) cite the format
   as skellyspecs ADR-26W6 and ADR-9BCA at commit 1e971bf9a5eb1920d55557f20016cc67285690be on `main`, with
   full-SHA permalinks to the fork `domisjustanumber/skellyspecs`, not as a branch.
3. Q1704. The test row T-CERT-86 tests the log windows of 3.10 item 9: a failed check writes its window file under
   `<data folder>/certify/logs/<report id>/skellycam/<check>.log`; only the windows of the 5 newest reports stay;
   the camera names and the device paths are scrubbed; nothing goes into the report. `details.logs_kept` is deleted
   from the spec: the skellyspecs report format has no such field.

## Reason

- Item 1: a person who cancels a check did not see the check end, so the model must not count as checked. A
  time-out or a finished check with a partial result is a real result of the check.
- Item 2: skellyspecs has only the branch `main` after the rewrite of its history. A branch name that no longer
  exists is no source.
- Item 3: the windows replace the folder `certify_logs/` (3.10 item 9), and `details.logs_kept` was never built and
  is not in the format.

## Consequences

- T-CERT-16 and T-CERT-409 now expect no record row after a cancel. T-CERT-410 tests item 1.
- A full run that ends `timed-out` stays an interrupted run that writes nothing (2.5, C 1.6.0 2.4).
