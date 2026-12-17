# G8ZC — Decision of the user: personal ignore files do not count, Q1201

**Status:** absorbed into
[`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u),
2026-12-04 (commit to dom/certify-identity; was accepted, 2026-12-04 (user, relayed by the supervisor, after the
second review round of the spec)).

## Decision

Q1201, the question, word for word: "Personal ignore files do not count: Does certify honour only the `.gitignore`
files committed in the repo, so that a file hidden only by a person's own ignore settings makes the tree
`modified-tree`? Common harmless patterns (editor swap files such as `*.swp`) can be added to the shared allow-list
when they come up." The recommendation, word for word: "Yes. Otherwise one line in a personal ignore file hides any
file from the rule." His words, 2026-12-04: "Q1201 agree".

The rule: calls 2 and 4 of the read use `--exclude-per-directory=.gitignore`, not `--exclude-standard`. Thus
`core.excludesFile` and `.git/info/exclude` hide no file from the rule. A file that only a personal ignore line
hides is class A, unless `allowed` names it.

## Reason

The user decided. One line in a personal ignore file must not hide a file from the rule.

## Consequences

- A file that only a personal ignore line hides, for example `*.swp` or `.env`, gives `modified-tree`.
- A harmless pattern goes into `allowed` of `[shared]` through the kit when it comes up.

## Open work

See [open-work.md](../open-work.md).
