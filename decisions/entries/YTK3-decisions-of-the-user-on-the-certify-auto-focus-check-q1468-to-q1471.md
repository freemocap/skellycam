# YTK3 — Decisions of the user on the certify auto focus check, Q1468 to Q1471

**Status:** absorbed into [`specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p`](../../specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p), [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#113-how-the-product-uses-it-u`](../../specs/certify.md#113-how-the-product-uses-it-u), [`specs/windows-capture.md#1153-focus-at-the-close`](../../specs/windows-capture.md#1153-focus-at-the-close), 2026-12-09 (commit to dom/certify-focus; was accepted, 2026-12-09 (user, "Otherwise yes to Q1464-Q1474")).

## Decision

The supervisor asked Q1464 to Q1474 on 2026-12-09. Each question was worded so that "yes" accepts it. The answer
of the user, word for word: "Otherwise yes to Q1464-Q1474". This entry records Q1468 to Q1471, the questions on
the certify auto focus check of [ADR-4E3A](4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md) rules 4
and 5. The Evidence section gives each question word for word. The rules say only what the questions say:

1. **Q1468.** A clear notice is enough for now: "auto focus is still off; press Auto in the Focus row, or replug".
   The restore record on disk for certify is later work.
2. **Q1469.** A cancel in that window may first switch auto focus on again (at most about 10 s), and only then
   stop. The close of a camera group already works this way. The recommendation of the question is in the
   Evidence section; it is not part of the answer.
3. **Q1470.** A hang (not a blur) at the focus write fails the no-hang gate of the model, because the UI focus
   slider makes the same call. A blur never blocks; a hang does.
4. **Q1471.** The check runs in the open session at the end of the `full` run, with no extra camera open. It
   restores auto focus at once after the measurement. After a fault or a failed restore on one camera, it writes
   focus to no later camera.

## Reason

These are the answers of the user.

## Consequences

- Each rule that goes past the words of a question is a proposed choice of the design lane in
  [ADR-C8GP](C8GP-choices-of-the-certify-auto-focus-check-spec.md). Examples: the limit of the window, the
  time-out in the window, Ctrl-C, the rule of a failed check of the step, and the `not-run` rows for a camera with
  no auto focus.

## Evidence

The questions, word for word:

- Q1468: "Is a clear notice enough for now ("auto focus is still off; press Auto in the Focus row, or replug"),
  with the restore record on disk for certify as later work?"
- Q1469: "May a cancel in that window first switch auto focus on again (at most about 10 s), and only then stop?
  The close of a camera group already works this way." Recommendation: "It bends the contract rule "stop at
  once" by a few seconds to leave the camera as found."
- Q1470: "The design makes a hang (not a blur) at the focus write fail the model's no-hang gate, because the UI
  focus slider makes the same call. Keep that: a blur never blocks, a hang does?"
- Q1471: "It runs in the open session at the end of the `full` run (no extra camera open), restores auto focus at
  once after the measurement, and after a fault or failed restore on one camera it writes focus to no later camera.
  Agree?"

## Open work

[open-work.md](../open-work.md)
