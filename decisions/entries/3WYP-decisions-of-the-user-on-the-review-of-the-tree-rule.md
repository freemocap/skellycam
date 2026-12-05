# 3WYP — Decisions of the user on the review of the tree rule, Q1194, Q1198, Q1199

**Status:** absorbed into
[`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u),
2026-12-04 (commit to dom/certify-identity; was accepted, 2026-12-04 (user, relayed by the supervisor, after the
independent design review of the spec)).

## Decision

1. Q1194, the question, word for word: "CRLF re-save counts: Does a tracked file that was saved again with CRLF
   line ends make the tree `modified-tree`? The alternative needs an extra git call that compares content and
   ignores line ends." The recommendation, word for word: "Yes, it counts. The rule stays simple, and it matches
   "LF everywhere"." His words: "Q1194 - no".
   The rule: a tracked file that differs from the commit only in its line ends is not a change. A file with a real
   change of content counts, also when its line ends changed too. The lane chose the call that compares the
   content ([ADR-QW2Z](QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) item 3).
2. Q1198, the question, word for word: "Mode bits never count: Does a change of only a file's permission bits
   (for example the executable flag on Linux or macOS) never make the tree modified? This was part of Q1188, but
   your answer there spoke only about line ends." The recommendation, word for word: "Yes. A mode bit does not
   change what Python runs, and file systems report it differently." His words: "Q1198, 1199 agree".
   The rule: a change of only the mode of a file, in the work tree or in the index, is not a change.
3. Q1199, the question, word for word: "Files hidden from git count: Git lets a person mark a tracked file with
   `assume-unchanged` or `skip-worktree`. Git then reports nothing when the file is edited, and the reviewer
   confirmed that the tree reads "clean" with the edit in place. Does certify make one more git call to find such
   files, and treat each one as a change? The spec would also state that the rule stops accidents and is not a
   guard against a person who cheats on purpose (a changed virtual environment or `PYTHONPATH` stays outside it)."
   The recommendation, word for word: "Yes to both. A local config edit hidden this way is a plausible accident,
   and the call is cheap." His words: "Q1198, 1199 agree".
   The rules: each file marked `assume-unchanged` or `skip-worktree` is a change, also with no edit. The spec
   states that the rule stops accidents and is not a guard against a person who cheats on purpose.

## Reason

The user decided. Q1194: the rule judges content, and the kit line-ends block keeps the committed text LF. Q1198:
a mode bit changes no byte that Python runs. Q1199: a file hidden from git is a plausible accident, and one call
finds it.

## Consequences

- The read has four git calls; the call of Q1199 also replaces `git status`
  ([ADR-QW2Z](QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) item 2).
- A sparse checkout always gives `modified-tree`.
- A repository with no line-ends block counts a CRLF copy as a change, because git sees new content.

## Open work

See [open-work.md](../open-work.md).
