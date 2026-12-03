# QT8V — Decisions of the user on Quick Sync out of live capture (Q1140, Q1143 to Q1147)

**Status:** absorbed into
[`specs/windows-capture.md#132-frames`](../../specs/windows-capture.md#132-frames),
[`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list),
[`specs/windows-capture.md#222-rules-of-step-3b`](../../specs/windows-capture.md#222-rules-of-step-3b),
[`specs/windows-capture.md#223-test-list-of-the-encode-at-capture`](../../specs/windows-capture.md#223-test-list-of-the-encode-at-capture),
[`specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879`](../../specs/windows-capture.md#227-the-quick-sync-check-in-a-child-process-q879),
[`specs/certify.md#362-the-check-catalogue-for-each-level`](../../specs/certify.md#362-the-check-catalogue-for-each-level),
[`specs/capture-timings.md#102-test-list`](../../specs/capture-timings.md#102-test-list),
2026-12-02 (commit to dom/qsv-out; was accepted, 2026-12-02 (user, Q1140, Q1143 to Q1147; relayed by the
supervisor)).

## Decision

The words of the user, 2026-12-02:

- Q1140: "take the QSV path out of live code for now, and put re-introduction of it into the lockstep gate removal
  stage. Keep QSV testing in certify as we still want to know if it works on other machines." Later: "just use the
  same software route every other encode does."
- Q1143 to Q1147: "Q1146 - no. Full certify must run a throughput check / Otherwise agree to Q1143 - 1147".

What the answers accept:

1. Q1140, Q1143. The existing software encoder (`capture.encoder.cv2_jpeg`: quality 90, the chroma of the source,
   the full-range rule) is the only live encoder. The Quick Sync code stays in `capture.encoder`, used only by
   certify and its tests. Its re-introduction belongs to the stage that removes the lockstep gate (phase 8).
2. Q1144. The tests of the removed behaviour go: T-CAP-64, T-CAP-156 (two tests), T-CAP-157, T-CAP-158,
   T-CAP-159, T-CAP-161 (two tests), T-CAP-172, T-CAP-174, and the Quick Sync cases of T-CAP-63, T-CAP-66,
   T-CAP-152 and T-CAP-153. T-CAP-63, T-CAP-67, T-CAP-150, T-CAP-171 and the raw case of T-TIM-23 change meaning.
3. Q1145. The status field `jpeg_encoder` stays; its value is `cv2` for now.
4. Q1146, not the offered option. Full certify must run a throughput check of Quick Sync, not only the one-frame
   check `system:quick-sync`.
5. Q1147. This lane is built before the first public-API lane (`dom/host-api-1`) merges.

[ADR-E30T](E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md) (proposed) holds the choices of the lane,
and the items of older entries that these answers change for live capture.

## Reason

- The user, Q1140: "Keep QSV testing in certify as we still want to know if it works on other machines."
- The user, Q1146: "Full certify must run a throughput check".

## Open work

See [open-work.md](../open-work.md).
