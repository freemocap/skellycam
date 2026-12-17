# QW2Z — Choices of the certify git identity and tree rule spec: calls, limits, fields, rule file, tests

**Status:** absorbed into [`specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557`](../../specs/certify.md#352-addition-1-the-commit-and-the-tree-state-u-q557), [`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u), [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

[`specs/certify.md`](../../specs/certify.md) 3.5.16 and 9.3 mark each item with [P]. Each item is a question; "yes"
accepts it.

1. **Four calls**, each starting `git --no-optional-locks --no-replace-objects -c core.fsmonitor=false`:
   `rev-parse --show-prefix HEAD`; `ls-files -v` (listing); `diff HEAD --raw --numstat` (changes); `ls-files` of
   the ignored files in the code roots and of the importable files in the root.
2. **The listing replaces `git status`** and is the call of Q1199: `ls-files -v` gives untracked (`?`), unmerged
   (`M`) and marked (lower case, `S`) files. Calls 2 and 4 use `--exclude-per-directory=.gitignore` (Q1201); an untracked `.gitignore` also applies (3.5.16, a limit; Q1212 closed it,
   [ADR-1W8K](1W8K-decision-of-the-user-an-untracked-gitignore-is-a-change-q1212.md)).
3. **The comparison of Q1194**: `diff HEAD --raw --numstat -z --no-abbrev` with `diff.autoRefreshIndex=false`. A
   path counts only with a `--numstat` record. Mode-only (Q1198): status `M`, two different modes of `100644` and
   `100755`, and `0 0` or equal non-zero ids.
4. **Importable root files**: call 4 also takes `*.py`, `*.pyc`, `*.pyd`, `*.so` and `*/__init__.py` of the root;
   no `.pth`.
5. **Start and kill.** `Popen` with output in `TemporaryFile` objects; one deadline of 10 s for the four calls;
   at the deadline, kill the process tree with `psutil`, then wait at most 1 s for it. A module list `GIT` (default `["git"]`) is the
   seam of T-CERT-209.
6. **Environment.** Remove each `GIT_` variable except `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM` and
   `GIT_CONFIG_NOSYSTEM`; set `GIT_TERMINAL_PROMPT=0`.
7. **No cache, and the bound.** Read git one time for each report, outside the budget, at most 11 s more on the
   bound of 9.3; no read after a cancel or an abandon (`skipped`).
8. **The words of `details.tree_read`**: `build-file`, `git`, `no-git`, `git-failed`, `git-timed-out`,
   `not-top`, `skipped`. No new check row.
9. **The rule file is always class A.** With no valid rule file, `tree_modified` is true and `tree_rule` is
   `null`.
10. **Version form** `"<shared>.<repo>"`; `version` of `[repo]` grows by 1 with each change of `[repo]`.
11. **Place of the field**: `details.tree_rule` until the contract defines `package.tree_rule`.
12. **`[repo]` of skellycam**: code roots `skellycam/` and `shared/`; the build file in `ignored_in_code`.
13. **Shared list**: one `allowed` list of the five old groups; `ignored_in_code` is `**/__pycache__/**` and
    `**/*.log`.
14. **Cases file** `certify-tree-rule-cases.toml` in the root, with the 39 cases of 3.5.16 and the code root `pkg/`.
15. **Code places**: `skellycam/core/certify/source_tree.py` with `judge(listing, changes, ignored, rule)`; the
    tool has its own `judge`.
16. **The build tool** follows the rules of the calls, with 60 s for each call, a kill of git only (no `psutil` in
    the build environment) and its rule of today when git gives no answer.
17. **Old build files** with two keys stay valid, with `tree_rule` `null`.
18. **Full clone** in the tester steps.
19. **Test isolation**: an autouse fixture in `skellycam/tests/certify/conftest.py` points `run.BUILD_INFO` to a
    temporary folder with no `.git`.
20. **`code` of `[repo]`**: a path that matches it is class A, also under `allowed`. T-CERT-215 checks that the
    product imports and names no allowed folder.

## Reason

Each item is the smallest rule that meets the decisions of
[ADR-9KCP](9KCP-decisions-of-the-user-on-the-commit-and-the-tree-state-from-git.md),
[ADR-Y80S](Y80S-decisions-of-the-user-on-the-tree-rule.md) and
[ADR-3WYP](3WYP-decisions-of-the-user-on-the-review-of-the-tree-rule.md). Items 2 and 3 keep the read at four calls
with the two new decisions. Item 5: a child of git keeps a pipe open, so a timeout on the pipes does not hold.
Item 7: the session child imports the files on the disk at the run, so a cached value can be wrong. Item 9: a
tracked rule file is missing or broken only after a change. Item 10: a change of `[repo]` changes what "clean"
means (Q1193). Item 19: `BUILD_INFO` points into the real checkout, and only three tests patch it. Item 20: the contract owner asked for class B as a condition.

## Evidence

On the system of the lane, git 2.43.0.windows.1 and Python 3.13.18, temporary repositories in the scratch folder of
the session, not committed:

- `diff HEAD --name-only` and `--raw` list a CRLF-only copy and a touched file; `--numstat` lists neither, but
  lists a content change with CRLF, a binary change (`-\t-`), a staged mode change (`0\t0`, status `M`) and a new
  empty file (`0\t0`, status `A`), with each `core.autocrlf`. With no `.gitattributes` and `core.autocrlf=false` a
  CRLF copy is listed; `--ignore-cr-at-eol` does not change `--name-only`.
- The default `git diff` wrote `.git/index` also with `--no-optional-locks`; with `diff.autoRefreshIndex=false`
  the index stayed the same.
- `ls-files -v` tags: `?` untracked, `M` unmerged (three stages), `h` assume-unchanged, `S` skip-worktree;
  `git status` did not show an edit of the assume-unchanged file.
- `subprocess.run(["git", "slow"], timeout=2)` with an alias that sleeps 8 s returned after 8.0 s.
- A changed submodule gives `160000 160000 M` and `0 0`; a binary mode change gives `-	-` with equal ids.
  `--no-ext-diff` and `--no-textconv` change no `--raw` or `--numstat` record; a replace reference hides a change.

## Not repeated

- The design of 2026-11-27 says that a CRLF copy is not a change in `git status`. `git status` lists it as ` M`.
- `subprocess.run(timeout=...)` does not bound a git that has a child process.
- The porcelain `git diff` refreshes `.git/index` unless `diff.autoRefreshIndex` is false.

## Open work

See [open-work.md](../open-work.md).
