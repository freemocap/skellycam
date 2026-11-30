# JT9R — Decisions of the user on Q979 to Q982: the kit rule that no file in `tools/` imports the product

**Status:** accepted, 2026-11-30 (user, Q979 to Q982, relayed by the supervisor; commit to dom/kit-rule-answers).

## Decision

The user wrote on 2026-11-30: "Agree to Q979-Q982". A "yes" accepts the question as the supervisor put it.
Later the same day he changed Q982: "Q982 - this should be a rule change and skellytracker should update to
match it." His second answer replaces his first "yes" to Q982.

1. **Q979.** "the tools-rule lane committed the kit proposal itself (kit rule ADR-0AMX says the kit session
   commits a proposal): let that commit stand? YES." The kit commit of the lane stands, as an exception to
   [ADR-0AMX](0AMX-propose-from-skellycam-and-review-in-the-kit.md).
2. **Q980.** "the kit test treats each folder with `__init__.py` in the repo root or in `src/` as the product (no
   per-repo setting)? YES."
3. **Q981.** "accept the tools-rule lane's other choices (ADR-6MMJ)? YES."
   [ADR-6MMJ](6MMJ-choices-of-the-move-of-t-prv-25-and-of-the-kit-proposal.md) is accepted.
4. **Q982.** His words above. The rule "no file in `tools/` or `tools/tests` imports the product" is a normal kit
   rule that each repo takes. It is not an optional kit unit. skellytracker changes to match it. This answers
   item 10 of ADR-6MMJ. Who changes skellytracker, and when, is not decided (Q1005).

The push of the kit commit and the PR to freemocap/project are not agreed. The supervisor asks again.

## Reason

The words of the user, above.

## Open work

See [open-work.md](../open-work.md).
