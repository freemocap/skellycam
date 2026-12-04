# Y80S — Decisions of the user on the tree rule, Q1183 to Q1188, Q1190, Q1193

**Status:** absorbed into
[`specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557`](../../specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557),
[`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u),
2026-12-04 (commit to dom/certify-identity; was accepted, 2026-12-04 (user, relayed by the supervisor)).

## Decision

The words of the user, 2026-12-04, for Q1183 to Q1185, Q1187 and Q1190: "Otherwise agree to Q1183-1190". Each
recommendation below is word for word as the supervisor relayed it.

1. Q1183: "Do all repos use one allow-list rule, where an unknown untracked file makes the tree `modified-tree`?"
   Recommendation: "Yes." Accepted.
2. Q1184: "Does a git-ignored file inside a code folder count as a change, except `__pycache__`, logs and the
   repo's own build file?" Recommendation: "Yes." Accepted.
3. Q1185: "Are `uv.lock` and each UI `package-lock.json` class A, so a changed lockfile gives `modified-tree`?
   Tester steps then say `uv run --locked` and `npm ci`." Recommendation: "Yes." Accepted.
4. Q1186. The recommendation was to keep a counted class C. His words: "Q1186 - just keep A and B. Items under C go
   into B". The rule: there are two classes only. Class A gives `modified-tree`. Class B is allowed and not
   counted. The items of the old class C (editor folders, docs, `decisions/`, `specs/`, `research/`, CI and hook
   configuration) are class B. The report has no count for each class.
5. Q1187: "Does the shared list go in the kit as a block of a root file `certify-tree-rule.toml`, plus a kit file
   of shared test cases? Each repo adds its own code folders in a `[repo]` table. The skellycertify contract cites
   the rule version." Recommendation: "Yes." Accepted.
6. Q1188. The supervisor's summary of the question: mode bits never count; the other repos take the kit
   line-ends block. His words: "Q1188 - I want linux line endings everywhere so hash checks on file (specifically
   model files and sidecars in skellytracker) stay consistent." The rule: each repository that takes the tree rule
   takes the kit line-ends block, so each file has LF line ends on each system. His words do not speak about mode
   bits; Q1198 decides them
   ([ADR-3WYP](3WYP-decisions-of-the-user-on-the-review-of-the-tree-rule.md)).
7. Q1190: defer skellyforge, skellysync, skellylogs and the Blender add-on to open work. Recommendation: "Yes,
   defer." Accepted.
8. Q1193, the question, word for word: "Rule version in the report: Does each report record the version of the
   allow-list that judged its tree, as one field?" The recommendation, word for word: "Yes. It is one small field,
   and without it a later change of the list silently changes what "clean" meant in old reports." His words: "Q1139
   agree". The supervisor reads "Q1139" as a typo for Q1193, the only open question; that reading is the
   supervisor's. The rule: each report has one field with the rule version, and no counts of a class.

Q1191 and Q1192 are decisions for skellytracker (git before `_build_info.py`; its in-tree `.onnx` files are class
B with a guard test). His words: "Q1191 -1192 agree". The skellytracker log records them. Here they only need the
`[repo]` table to accept extra patterns. The supervisor did not relay Q1189 to this lane.

## Reason

The user decided. An allow-list fails safe: a new kind of file gives `modified-tree`, and the fix is clear (move
the file out, or add a pattern with a decision). `.gitignore` decides what git shows, not what Python imports.

## Consequences

- A CRLF copy of a tracked file is not a change: Q1194 decides it
  ([ADR-3WYP](3WYP-decisions-of-the-user-on-the-review-of-the-tree-rule.md)).
- The contract needs a field for the rule version; until then the field is in `details`
  ([ADR-QW2Z](QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md)).

## Open work

See [open-work.md](../open-work.md).
