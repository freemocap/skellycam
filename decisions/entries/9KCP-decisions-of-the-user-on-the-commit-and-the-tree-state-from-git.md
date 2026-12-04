# 9KCP — Decisions of the user on the commit and the tree state from git, Q1178, Q1180, Q1181, Q1195, Q1196

**Status:** absorbed into
[`specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557`](../../specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557),
[`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u),
2026-12-04 (commit to dom/certify-identity; was accepted, 2026-12-04 (user, relayed by the supervisor)).

## Decision

The answer of the user, his words, 2026-12-04: "Q1178-1181 agree". "Agree" accepts each recommendation. The
supervisor did not relay Q1179 to this lane, so this entry does not record it.

1. Q1178, the question, word for word: "certify reads the commit and the clean or modified flag from git in a
   source checkout". The recommendation, word for word: "yes".
   The rule: a source checkout (a `.git` folder or file beside the package folder) ignores the build file and
   reads `commit` and `tree_modified` from git. A frozen or installed build reads only the build file and runs no
   git. With no answer from git, the values are `null`.
2. Q1180, the question, word for word: "a commit on your public forks counts as public". The recommendation, word
   for word: "yes".
   The rule: a commit on the public forks of the user is a commit of the public repository (`commit-not-public`
   does not apply to it). That "your public forks" means the one fork `domisjustanumber/skellycam`, and that each
   pushed branch of it counts, is the reading of the lane, not words of the user.
3. Q1181, the question, word for word: "propose the contract wording 'A source checkout may read git; a frozen or
   installed build must not', and name `domisjustanumber/skellycam` as SkellyCam's public repository". The
   recommendation, word for word: "yes".
   The rule: SkellyCam's public repository is `domisjustanumber/skellycam`. The contract of the skellycertify
   repository is not in this repository: the supervisor sends the proposal to its owner (open work).

4. Q1195, the question, word for word: "Git failure gives no identity: Do we take option A: any git failure
   empties all three fields and gives a reason code, with no bypass of git's ownership check?" The
   recommendation, word for word: "Yes. A report is either fully identified or clearly not. The tester steps can
   name the one `safe.directory` command for case 2." His words: "1195 agree".
   The rule: when git is missing, refuses, fails or passes its time limit, `commit`, `tree_modified` and
   `tree_rule` are `null`, and `details.tree_read` gives the reason code. Certify never passes `safe.directory`.
   The tester steps name `git config --global --add safe.directory <the folder of the clone>`.
5. Q1196, the question, word for word: "Upstream commits count as public: Does a commit on `freemocap/skellycam`
   also count as public, next to your fork?" The recommendation, word for word: "Yes." His words: "1196 agree".
   The rule: a commit on `freemocap/skellycam` is also public. The contract owner writes it (open work).

This replaces item 17 of [ADR-0Z6Q](0Z6Q-choices-of-the-certify-report-shape-build.md) (proposed): a source
checkout no longer gives `null` and `null`. The details that the user did not decide (the flags, the time limit,
the environment, the words of `details.tree_read`) are in
[ADR-QW2Z](QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) (proposed). The tree rule that gives
`tree_modified` is in [ADR-Y80S](Y80S-decisions-of-the-user-on-the-tree-rule.md).

## Reason

The user decided. Before this, each run from a clone or a worktree gave `no-commit` and `modified-tree`, so no
developer run could give evidence. The contract allows evidence from a build of a commit on a branch; a release is
not necessary (skellycertify `report-format.md` 7.1).

## Consequences

- Until the contract has the wording of Q1181, rule 1 does not agree with the letter of contract 2.5 ("The
  function must not need git at run time"). freemocap and skellytracker read git in a checkout already.
- A tester must run a pushed commit: a local commit is not public.

## Open work

See [open-work.md](../open-work.md).
