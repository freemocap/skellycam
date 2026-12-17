---
name: change-decision-log
description: Use this skill before you add a decision entry, change the status of an entry, absorb or supersede an entry, edit a decided entry, or move a row between the tables of a decision log. Use it also when the commit hook prints a decision log reminder.
---

# Change the decision log

This skill uses ASD-STE100 Simplified Technical English.

The [Rules](../../../decisions/README.md#rules) of the index give the rules for reading the log. This skill gives
the rules for a change to a log.
[Section 5](../../../AGENTS.md#5-decision-log) of `AGENTS.md` tells you which log takes an entry.

## Steps

<!-- kit:log-change-steps -->
1. Scan the tables for an entry that already decides the question or holds the measurement.
2. Get the ID of a new entry from `uv run python tools/check_decision_log.py --new`.
3. Write the entry from [template.md](../../../decisions/template.md) in `entries/` of its log.
4. Add its row to the table of its status. An `accepted` entry goes in the Active table of
   `README.md`. An `evidence` entry goes in `evidence.md`. A `proposed` entry goes in the Proposed
   table of `README.md`. Each other status goes in `historical.md`.
5. Apply the [Rules](#rules) to each status change, absorb and edit.
6. Run `uv run python tools/check_decision_log.py`. It must print no error.
<!-- /kit -->

## Rules

<!-- kit:log-change-rules -->
- The body of an entry that is not `proposed` changes only by four edits: a link or anchor repair, a
  typo that does not change the meaning, the redaction of private data, and a change of ID with the
  repair of its citations. Each edit adds `_Edited YYYY-MM-DD (#PR): <kind>._` at the end of the
  entry, for example `re-ID from XXXX`. For a
  change of ID, the renamed entry gets `re-ID from XXXX`, and each repaired entry gets
  `citation repair`. Add these two lines only to an entry that is on upstream `development`. A plain-text
  old path in a decided entry or a script stays, and means the same file at
  its new path.
- An entry in a commit that is not pushed to a remote can change in that commit, in each part. Make
  the correction and report it to the user. Do not write a new entry for it, and do not ask. The
  four edits apply from the first push.
- An absorb document is one of these: the root or a nested `AGENTS.md`, the skills, the normative
  documents, the Rules of the index with [template.md](../../../decisions/template.md), and the
  docstring of a tool in `tools/` for the rules that it checks, or the header comment of a tool or a
  test in a language with no docstrings. The normative documents of this
  repository are these: the specs in `specs/`. A test in `tools/tests/` or in the
  tests of the package is a tool here: its docstring states the rules that it checks.
  `pyproject.toml` is an absorb document for a rule that a test checks. Its `absorbed into` link
  stands beside the link of that test. An accepted entry is absorbed when the absorb
  documents together state all of its rules. Open work of the entry does not stop the absorb when
  `open-work.md` states that work in full. A link to the entry is not
  enough. A complete one-off action, or a rule with an end date that has passed, needs no absorb
  text. An entry that holds such an item and also lasting rules is absorbed when the absorb
  documents state its lasting rules.
- A normative document is binding text. Read each normative document that applies to your task.
  Absorb an accepted entry into a heading of a normative document only after you check, entry by
  entry, that the document states each rule of that entry.
- Absorb at landing. The commit group that lands an accepted entry writes each of its rules into an
  absorb document. Its last commit absorbs the entry. This applies to each landing, with a skill or
  without one. Do not ask the user. The entry stays `accepted` only when a rule has no absorb
  document in this repository. Its status paragraph then names that rule.
- The status `absorbed into` has one link for each heading that states a rule of the entry. Link a
  heading one time, also when it states two or more rules. Link a file with no anchor only when the
  rule is not under a heading, for example in a tool docstring or a YAML file. When the status
  paragraph is longer than `STATUS_EXEMPTION_LIMIT`, replace the headings of one file with the title
  heading of that file. Start with the file that has the most links. If the paragraph is still too
  long, replace the files of one document with the title heading of its
  main file. A commit that renames a heading repairs each status link to that heading. A change from
  a file link to heading links is a link repair.
- The entry that supersedes an old entry restates each rule of the old entry that stays. A link can
  restate a rule. The link must go to a heading of an absorb document, and that heading must state
  the rule. Link the heading of each kept rule that a heading states. Write text only for a changed
  rule and for a kept rule that no heading states. The commit that changes the text under such a heading cites its own entry next to the
  changed rule. That change does not supersede the entry that links the heading.
- Only these status changes are allowed: `proposed` to `accepted` or `rejected`; `accepted` to
  `superseded by XXXX`, `absorbed into <path>#<anchor>` or `done`; `absorbed into <path>#<anchor>`
  to `superseded by XXXX`; and `evidence` to
  `evidence; used by XXXX` or `evidence; replaced by XXXX`. Use `used by` when entry XXXX is or was
  `accepted` and cites the `evidence` entry for its decision. Use `replaced by` when the `evidence`
  entry XXXX repeats the measurement and its numbers replace the old numbers.
  `done` is for an accepted entry that records a one-off action, with no rule that stays, when the
  action is complete. Each status change adds its date and the PR that made it. In the same PR,
  change the status in the index and move the row to the table for the new status.
- `tools/check_decision_log.py` checks the tables, the status forms, the Section cell, the ID
  alphabet and the size limits. Its docstring states them. `tools/check_links.py` checks the links
  and the full-SHA permalinks. A tool is the source of a rule that it checks.
- A consolidation entry states the rules that stay from a group of entries, and it supersedes each
  entry of the group. It changes no decision.
- When the read path or an index is at 90% of its limit or more, first absorb each accepted entry whose rules
  the absorb documents state. Then
  write each rule that no absorb document states in the absorb document where it belongs, and
  absorb its entry.
- A commit that only makes a workflow, skill, template or tool copy agree with a landed entry
  cites that entry. It needs no entry of its own. A new rule is not a copy.
- Put long evidence in a tracked file in `evidence/` of the log folder, and link to it. A PR that raises another limit
  of `tools/check_decision_log.py`, in the tool or in `[check_decision_log]` of `kit.toml`, must add
  an entry.
- The size limit of an `open-work.md`, `OPEN_WORK_LIMIT`, is a hard limit. Do not raise it. Do not
  propose to raise it. When an `open-work.md` reaches its limit again and again, add rules that
  absorb items or move items out. Do not reword an item only to make it shorter. The one exception is
  a major consolidation of entries.
- When an `open-work.md` is at 90% of its limit or more, move items out by kind. Do not reword an
  item to save characters.
  1. Work of a later phase moves to the list of work not built in the normative document that owns
     it. The item becomes a one-line pointer to that list.
  2. A fact that is not verified on another system moves to the list of facts not verified in the
     normative document that owns it.
  3. Work that another repository owns becomes a request to that owner. Delete the item when the
     owner has the request.
  4. A low review finding moves to the list of weak points in the normative document that owns the
     code.
  5. A question for the user stays until the user answers it.

  `AGENTS.md` names these lists. When a normative document has no such list, add it.
- Do not shorten the index row of an entry that you did not write.
- An ID changes only on a `re-ID:` line of `tools/check_decision_log.py`, to the ID of a new `--new`
  run.
- Until a commit is on upstream `development`, cite its PR number and the file path, not its SHA.
  The `ADR-` prefix is for citations only: a file name, a
  heading, an index row and a status line hold the bare ID. Cite a provisional entry of another repo
  by the repo name, the PR number and the slug. Do not edit a decided entry only to add or move the
  prefix or the link.
<!-- /kit -->

In this repository, the rules "A normative document is binding text" and "Do not shorten the index
row of an entry that you did not write" come from
[ADR-N2NH](../../../decisions/entries/N2NH-index-limit-24000-no-shortened-rows-and-binding-specs.md).
The index limit is 24,000 characters (`index_limit` in `kit.toml`). The limit goes down again after
the clean-up ([open-work.md](../../../decisions/open-work.md)). Do not make one index for each module.
Do not move the Rules text or the Proposed table out of the index. These two rules stay until the
index fills again (item 4 of
[ADR-N2NH](../../../decisions/entries/N2NH-index-limit-24000-no-shortened-rows-and-binding-specs.md)).
Rule 7 of
[ADR-16ZV](../../../decisions/entries/16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md)
ends this for the Proposed table: it moves to its own file through `tools/kit_sync.py propose`. It waits until the
index fills again, or until the kit session reviews the kit commits 5d041d8 and f143f41
([ADR-F6Y6](../../../decisions/entries/F6Y6-decisions-of-the-user-on-the-counts-and-the-check-of-windows-capture-and-the-log-clean-up-q1355-to-q1363.md)).

An item of an `open-work.md` can shrink to a pointer when a section of a normative document states the same open
work in full
([ADR-F6Y6](../../../decisions/entries/F6Y6-decisions-of-the-user-on-the-counts-and-the-check-of-windows-capture-and-the-log-clean-up-q1355-to-q1363.md)).

The supervisor can write a consolidation entry for accepted entries that are long lists of API choices. It keeps
each rule that is true. It drops only an item that a later decision changed or that names a thing that the code
does not have. It is `proposed` until the user accepts it, and it replaces no entry before that (rule 6 of
[ADR-16ZV](../../../decisions/entries/16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md)).
