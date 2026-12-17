# 16ZV — Decisions of the user on the clean-up of the decision log, Q1225 to Q1231

**Status:** absorbed into
[`.claude/skills/supervise-lanes/SKILL.md#supervise-lanes`](../../.claude/skills/supervise-lanes/SKILL.md#supervise-lanes),
[`.claude/skills/supervise-lanes/SKILL.md#test-runs`](../../.claude/skills/supervise-lanes/SKILL.md#test-runs),
[`.claude/skills/change-decision-log/SKILL.md#rules`](../../.claude/skills/change-decision-log/SKILL.md#rules),
2026-12-10 (commit to dom/kit-pull-29cd542; rule 3 gives no rule, and rule 4 is complete; was accepted, 2026-12-08
(user, Q1225 to Q1231 of 2026-12-08; commit to dom/housekeeping-6)).

## Decision

On 2026-12-08 the index was at 88 % of its limit. A study gave where its characters are: the rows of the
Proposed table hold 54 %, the rows of the Active table hold 34 %, and the Rules text and the other text hold
11 %. The supervisor then asked these questions. Each is the question that the user saw, word for word, with its
recommendation.

> **Q1225** - **A skill for your process rules**: Your rules for how I supervise lanes (speed rules, the full run
> before a push, merge order, review rules) live only in decision entries. May I add a repository skill,
> `supervise-lanes`, that states them, so those entries can be absorbed?

Recommendation: "Yes. The rules get one readable home, and five entries leave the index."

> **Q1226** - **Finished one-off actions**: Some entries mix lasting rules with a one-off action that is complete,
> for example "this one push was allowed". Is a completed one-off action, or a time-bound rule whose end has
> passed, exempt from needing text in a spec before the entry is absorbed?

Recommendation: "Yes. Otherwise such entries can never leave the index."

> **Q1227** - **Full run after each merge**: An older entry (88HQ item 15) still asks for a run after each merge.
> Does your speed rule "one full run before a push" replace it?

Recommendation: "Yes. That is how I have worked since 2026-12-07."

> **Q1228** - **A macOS entry waiting on CI**: One entry (ZEX9) waits for a CI result of two capture tests. May a
> lane read the fork's CI result and mark the entry done if both passed?

Recommendation: "Yes."

> **Q1229** - **"Tell me before performance tests"**: Does your earlier rule (Q750) still hold, that I tell you
> before I run performance tests?

Recommendation: "Yes, it stays, and it goes into the skill of Q1225."

> **Q1230** - **Consolidation of the API lists**: Several accepted entries are long lists of API choices, and the
> study found names in four of them that no longer exist in the code. May I write consolidation entries that keep
> the rules still true and drop only the overturned or stale items, for you to accept?

Recommendation: "Yes. You see each consolidation entry before it replaces anything."

> **Q1231** - **Proposed table in its own file**: Do you want the proposed table moved out of the index into its
> own file? It is a kit change, so it goes through the kit checkout and its own review.

Recommendation: "Yes. It is the largest single gain and stops the index filling again each time a lane adds a
row."

The answer of the user, his words, 2026-12-08: "Q1225-Q1231 yes to all".

The rules:

1. The repository gets a skill `supervise-lanes`. It states the rules of the user for the supervision of lanes.
   An entry whose rules that skill states can be absorbed into it (Q1225).
2. An action that was for one time and that is complete is not a rule that an absorb document must state. A rule
   with a time limit whose end has passed is not such a rule. An entry is absorbed when the absorb documents
   state each of its other rules (Q1226).
3. Q1227 gives no rule. The question stated a fact that was false: item 15 of
   [ADR-88HQ](88HQ-decisions-of-the-user-on-q842-to-q856.md) is not about a run after each merge. It says that
   the supervisor pushes to the fork after each yes of the user (Q856). The supervisor did not read the item
   before it asked. It asks the user again, with the true text.
4. A lane can read the CI result of the fork for the two capture tests of
   [ADR-ZEX9](ZEX9-decisions-of-the-user-on-the-housekeeping-of-2026-11-25.md). If the two tests passed, the lane sets that entry to
   `done` (Q1228).
5. The supervisor tells the user before it runs performance tests. This rule stays. The words of the user
   in Q750 were: "Let me know when you want to run performance tests, as I am currently connected over sunshine"
   ([ADR-N6X6](N6X6-decisions-of-the-user-on-the-build-lanes-of-2026-11-25.md) item 1). The skill of rule 1
   states it (Q1229).
6. The supervisor can write consolidation entries for the entries that are long lists of API choices. Such an
   entry keeps each rule that is true and drops only an item that a later decision changed or that names a thing
   that the code does not have. The entry is `proposed` until the user accepts it. It replaces no entry before
   that (Q1230).
7. The Proposed table moves out of the index into its own file. This is a change of the kit: it goes through the
   kit checkout and its own review (Q1231). Until it is built, the index keeps the table.

## Reason

The user decided. The limit of the index is a limit on what an agent must read before each task. The Proposed
table grows with each lane, because a lane builds on its recommended answer and records it as a `proposed` entry
(rule 4 of ADR-S1RR).

## Consequences

Rule 2 changes how the rule "an accepted entry is absorbed when the absorb documents together state all of its
rules" of the skill `change-decision-log` is read. That text is kit text. Until the kit text states rule 2, this
entry stays `accepted`, and a lane that uses rule 2 cites it.

Rule 7 ends item 4 of [ADR-N2NH](N2NH-index-limit-24000-no-shortened-rows-and-binding-specs.md) for the
Proposed table: the index filled again. The note of the skill `change-decision-log` that states that item
changes in the commit that moves the table.

The study did not check the long API lists or the proposed entries item by item.

## Open work

[open-work.md](../open-work.md)
