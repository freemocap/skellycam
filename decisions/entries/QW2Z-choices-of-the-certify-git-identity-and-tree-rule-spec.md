# QW2Z — Choices of the certify git identity and tree rule spec: calls, limits, fields, rule file, tests

**Status:** proposed, 2026-12-04 (agent of the spec lane `dom/certify-identity`; the user did not decide these
choices).

## Decision

[`specs/certify.md`](../../specs/certify.md) 3.5.16 marks each item with [P]. Each item is a question; "yes"
accepts it.

1. **Calls.** Three read-only calls: `rev-parse --show-prefix HEAD`, then `status` and `ls-files` with the flags of
   3.5.16, each with `--no-optional-locks`.
2. **Time.** At run time the three calls share one deadline of 10 s. The build keeps 60 s for each call.
3. **No answer.** Each failure of git makes `commit`, `tree_modified` and `tree_rule` all `null`, also when call 1
   gave a commit.
4. **No `safe.directory` override.** A refused folder gives no answer.
5. **Environment.** Certify removes `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` and
   `GIT_COMMON_DIR` from the environment of git.
6. **No cache.** Certify reads git one time for each report.
7. **`details.tree_read`.** One word: `build-file`, `git`, `no-git`, `git-failed`, `git-timed-out`, `not-top`. No
   new check row: `package` and this word give the facts of the other systems.
8. **The rule file is always class A**, also when it allows itself. With no valid rule file, `tree_modified` is
   true and `tree_rule` is `null` (call 3 has no code roots then).
9. **Version form.** `tree_rule` is `"<version of [shared]>.<version of [repo]>"`. `version` of `[repo]` grows by 1
   with each change of `[repo]`, by an entry of this log.
10. **Place of the field.** `details.tree_rule` until the contract defines `package.tree_rule` (contract 5.5 does
    not let a writer add a field). Then `package.tree_rule`.
11. **Mode bits never count** (`-c core.fileMode=false`). The words of the user for Q1188 do not speak about them.
12. **`[repo]` of skellycam.** `code_roots` `skellycam/` and `shared/`; `allowed` and `ignored_in_code` lists; the
    build file is an item of `ignored_in_code` (no own key).
13. **Shared list.** One `allowed` list: the old groups noise, editor, docs, decisions and CI of the design;
    `ignored_in_code` holds `**/__pycache__/**` and `**/*.log`.
14. **Cases file.** `certify-tree-rule-cases.toml` in the source root, with the 27 cases of 3.5.16 and the code
    root `pkg/`.
15. **Code places.** `skellycam/core/certify/source_tree.py` with `judge(status, ignored, rule)`; the tool has its
    own `judge` in `tools/build_info.py`.
16. **Old build files.** A build file with only `commit` and `tree_modified` stays valid, with `tree_rule` `null`.
17. **Full clone.** The tester steps ask for a full clone, not a partial clone.
18. **Public repository.** Should a commit of `freemocap/skellycam` also count as public? Recommendation: yes,
    because each commit there is public; the contract owner writes it.

## Reason

Each item is the smallest rule that meets the decisions of
[ADR-9KCP](9KCP-decisions-of-the-user-on-the-commit-and-the-tree-state-from-git.md) and
[ADR-Y80S](Y80S-decisions-of-the-user-on-the-tree-rule.md). Item 3: a commit with an unknown tree state is still a
record only, so one rule for each failure is simpler. Item 6: the session child imports the files on the disk at
the run, so a cached value can be wrong. Item 8: a tester could otherwise allow a change by an edit of the rule.
Item 9: a change of `[repo]` changes what "clean" means, so the version must show it (Q1193). Item 11: a mode bit
changes no byte of a file.

## Consequences

- A hung git adds at most 10 s to a run, outside its budget.
- The rule has two copies of code (product and tool). The shared cases keep them equal.

## Evidence

On the system of the lane, git 2.43.0.windows.1, a temporary repository [O, local; not committed]:
`rev-parse --show-prefix HEAD` prints an empty line, then the commit; from a sub-folder the prefix is
`skellycam/`. `status --porcelain=v1 -z` gives paths from the work-tree top also from a sub-folder. Call 3 lists an
ignored `skellycam/lib/new.py` and `skellycam/x.pyd`. A CRLF copy of an LF file under `* text=auto eol=lf` shows
` M` with `core.autocrlf` `false`, `true` and `input`; `git diff --quiet` exits 0. Python 3.13.18:
`PurePosixPath("Thumbs.db").full_match("**/Thumbs.db")` is true, `PurePosixPath("a/b.md").full_match("*.md")` is
false, `PurePosixPath("docs").full_match("docs/**")` is false.

## Not repeated

- The design of 2026-11-27 says that a CRLF copy is not a change. On git 2.43.0.windows.1 it is a change.
- That design says "Two git calls"; with its identity check there are three.
- That design says that all three readers break contract 2.5 today; skellycam reads no git today
  (`build_values` in `run.py`).
- The first design says "Only `build_values` changes"; the tree rule also changes `tools/build_info.py` and the
  build file.

## Open work

See [open-work.md](../open-work.md).
