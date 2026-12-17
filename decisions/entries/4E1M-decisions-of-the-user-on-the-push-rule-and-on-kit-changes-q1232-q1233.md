# 4E1M — Decisions of the user on the push rule and on kit changes, Q1232 and Q1233

**Status:** absorbed into [`.claude/skills/supervise-lanes/SKILL.md#merge-and-push`](../../.claude/skills/supervise-lanes/SKILL.md#merge-and-push), [`.claude/skills/supervise-lanes/SKILL.md#kit-text`](../../.claude/skills/supervise-lanes/SKILL.md#kit-text), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-08 (user, Q1232 and Q1233 of 2026-12-08)).

## Decision

Q1232 is Q1227 again, with the true text
([ADR-16ZV](16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md) rule 3). The
question that the user saw, word for word:

> **Push after each yes (the corrected Q1227)**: Item 15 of 88HQ says "The supervisor pushes after each yes of the
> user." Rule 1 of your speed rules (S1RR) says that after the one full run the supervisor pushes the product
> branch to the fork "with no question each time: no PR, never a force-push". Does the speed rule replace item 15?

Recommendation: "Yes. It is how I have pushed since 2026-12-07, including last night."

The answer of the user, his words, 2026-12-08: "Q1232 yes".

Q1233, the question that the user saw, word for word:

> **Who may write into the kit**: An accepted entry of 2026-11-23 (0AMX, your Q657 answer) says a skellycam agent
> only runs `propose` into the kit checkout, the kit session reviews and commits, and "A skellycam agent makes no
> other change there." On 2026-12-04 you told me: "you can write into the project kit and push to my fork, but
> don't open any PRs." I have worked under the later words (I committed kit changes by hand on 2026-12-07 when
> `propose` could not handle them), but no entry records them. Do your 2026-12-04 words replace the 0AMX rule for
> me, the supervisor: I may commit in the kit checkout and push to your kit fork, with a review of each kit change
> and no pull request?

Recommendation: "Yes. I record it in a new entry that supersedes 0AMX. This also covers the kit work for moving
the proposed table (Q1231)."

The answer of the user, his words, 2026-12-08: "Q1233 - no, that was a temporary exemption - proposals must be
the only way to make kit changes".

The rules:

1. Rule 1 of [ADR-S1RR](S1RR-decisions-of-the-user-on-the-speed-rules-q1213-to-q1216.md) replaces item 15 (Q856)
   of [ADR-88HQ](88HQ-decisions-of-the-user-on-q842-to-q856.md): after the one full run, the supervisor pushes the
   product branch to the fork with no question each time.
2. A change of kit text goes only through `tools/kit_sync.py propose`. The session of the kit repository reviews
   and commits it. [ADR-0AMX](0AMX-propose-from-skellycam-and-review-in-the-kit.md) does not change. The words of
   the user of 2026-12-04 were an exemption for a limited time, and it is over.

## Reason

The user decided.

## Consequences

Under the exemption, on 2026-12-07, the supervisor made two commits in the kit checkout and pushed them to the
kit fork of the user: 5d041d8 (made with `propose --new`) and f143f41 (a copy by hand, because `propose` could not
do it: the kit commit that `kit.toml` of this repository names is older than the changed units). The kit session
did not review them.

The move of the Proposed table (ADR-16ZV rule 7) is a kit change. It goes through `propose`. Before that,
`tools/kit_sync.py pull` must take the newer kit.

## Open work

[open-work.md](../open-work.md)
