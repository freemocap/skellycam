# YJB5 — Decisions of the user of 2026-12-09: Q1464 to Q1467 and Q1472 to Q1474

**Status:** absorbed into
[`.claude/skills/change-decision-log/SKILL.md#rules`](../../.claude/skills/change-decision-log/SKILL.md#rules),
[`AGENTS.md#lists-of-the-open-work-move-out`](../../AGENTS.md#lists-of-the-open-work-move-out),
2026-12-10 (commit to dom/kit-pull-29cd542; rules 1, 2 and 4 are complete actions, and rules 5, 6 and 7 are
one-off or time-bound permissions; was accepted, 2026-12-09 (user; commit to dom/answers-q1462)).

## Decision

The supervisor asked numbered questions on 2026-12-09. Each question had a recommendation, and "yes" accepted it.
The answers of the user, word for word: "Q1473 no you can push and move - coordinate with the freemocap session /
Q1474 lights will be on while I'm away, so you can run hardware tests / Otherwise yes to Q1464-Q1474". Q1463 is in
[ADR-ZP56](ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md). Another
entry records Q1468 to Q1471 (the certify focus check).

The rules:

1. **Q1464.** The 13 entries FC1C, Q2NY, XCX0, HS5Q, Y1NP, 9H8G, BRH4, T34V, 01TC, SW0V, M90G, YA3T and TGD0 are
   accepted. Item 1 of [ADR-Q2NY](Q2NY-choices-of-code-step-2.md) stays replaced by the 2 s rule of the user (the
   entry says so).
2. **Q1465.** [ADR-8KWZ](8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md) is accepted, with the note "items 3,
   22 and 36 as changed by T34V". It is not rejected.
3. **Q1466.** The rule for a full open-work file. At 90 % of the limit, items move out by kind, and nothing is
   reworded:
   - later-phase work goes to the "not built" section of its spec;
   - a not-verified fact goes to the not-verified list of its spec;
   - work of another repository becomes a request to its owner;
   - a low review finding goes to the "weak points" of its spec;
   - a question for the user stays.

   The rule goes to the kit. Until the kit takes it, this entry holds it.
4. **Q1467.** The two places that said that nothing is decided for FreeMoCap and `spawn` now give the answer of
   Q1400: FreeMoCap on Linux must set `spawn` ([`specs/unix-capture.md`](../../specs/unix-capture.md) 4.12 and
   [open-work.md](../open-work.md)). This was a false fact, not a reword.
5. **Q1472.** One permission: the supervisor can make the full test run with no marker filter (about 31 minutes,
   the whole machine) on the final integration head, before 23:00 or after 04:00. The supervisor tells the other
   sessions first.
6. **Q1473.** One approval: after a green full run, the supervisor can push `dom/native-jpeg-next` and move the main
   `skellycam` folder to it, with no wait for the user. The supervisor coordinates with the freemocap session. This
   is not a standing rule.
7. **Q1474.** While the user is away, the supervisor can start the lanes already placed "after the push" on their
   own branches, spec and tests first: the cleanup lane, the certify audit fixes, and the annotated-video reader
   with the public writer call. No lane merges into integration until the user is back. The lights stay on, so
   hardware runs are allowed. The permission ends when the user is back.

## Reason

These are the answers of the user.

## Evidence

The questions, word for word as far as they matter:

- Q1464: "Accept 13 built proposed entries: FC1C, Q2NY, XCX0, HS5Q, Y1NP, 9H8G, BRH4, T34V, 01TC, SW0V, M90G, YA3T
  and TGD0 are built and merged, and your later answers rest on them. Change each to accepted?"
- Q1465: "Entry 8KWZ (focus and gain spec): Accept it with the note 'items 3, 22 and 36 as changed by T34V', and do
  not reject it?"
- Q1466: "Rule for a full open-work file: At 90 % of the limit, items move out by kind and nothing is reworded:
  later-phase work goes to the 'not built' section of its spec, a not-verified fact goes to the not-verified list of
  its spec, work of another repository becomes a request to its owner, a low review finding goes to 'weak points' of
  its spec, and a question for you stays. Send this to the kit?"
- Q1467: "Stale text on FreeMoCap and `spawn`: Correct the two places that still say 'nothing is decided', to your
  Q1400 answer?"
- Q1472: "Full test run tonight: May I run the full test run with no marker filter (about 31 minutes, whole machine)
  on the final integration head, before 23:00 or after 04:00, and tell the other sessions first?"
- Q1473: "Push and main folder: After a green full run, do I wait for you before the push of `dom/native-jpeg-next`
  and before the main `skellycam` folder moves to it?" The recommendation was "Yes, wait".
- Q1474: "Work while you are away: May I start the lanes you already placed 'after the push' on their own branches,
  spec and tests first, with no merge into integration until you are back? That is: the cleanup lane, the certify
  audit fixes, and the annotated-video reader with the public writer call." The recommendation added "Hardware runs
  stay off: they need you and the lights."
