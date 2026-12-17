# 1W8K — Decision of the user: an untracked `.gitignore` is a change, Q1212

**Status:** absorbed into
[`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u),
2026-12-07 (commit to dom/untracked-gitignore; was accepted, 2026-12-07 (user, relayed by the supervisor)).

## Decision

Q1212. The text of the question here is the summary of the supervisor, not the words that the user saw. In
substance: today certify obeys an untracked `.gitignore` file outside the allowed folders.
[ADR-G8ZC](G8ZC-decision-of-the-user-personal-ignore-files-do-not-count-q1201.md) (Q1201) said that only the
committed `.gitignore` files of the repository count, and left the untracked `.gitignore` as a known limit. Must an
untracked `.gitignore` outside the allowed folders make the tree modified (class A)? The recommendation: yes. His
words, 2026-12-07: "Q1212 yes, otherwise continue."

The rule: an untracked `.gitignore` file is class A, unless its path matches a pattern of `allowed`. This applies
also when the file ignores itself.

## Reason

The user decided. An untracked `.gitignore` with one line can hide a new module from the rule. This closes the
known limit of ADR-G8ZC and meets the words of Q1201.

## Consequences

- The choices of the build (how the read finds the file, the case of the name, the versions) are in
  [ADR-F1AB](F1AB-choices-of-the-untracked-gitignore-lane.md), proposed.

## Open work

See [open-work.md](../open-work.md).
