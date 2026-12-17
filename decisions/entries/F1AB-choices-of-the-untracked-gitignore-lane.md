# F1AB — Choices of the untracked `.gitignore` lane: the pathspec of call 4, the case of the name, `dist/.gitignore`, the versions

**Status:** absorbed into [`specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u`](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

These choices build the decision of the user Q1212
([ADR-1W8K](1W8K-decision-of-the-user-an-untracked-gitignore-is-a-change-q1212.md)) in
[`specs/certify.md`](../../specs/certify.md) 3.5.16, rule 9. Each item is a question; "yes" accepts it.

1. **No fifth call.** Call 4 gets one more pathspec, `:(top,glob,icase)**/.gitignore`. It lists each untracked
   `.gitignore` that a `.gitignore` line ignores, at each depth. Call 2 already lists an untracked `.gitignore`
   that no line ignores (tag `?`), and rule 1 already judges it with `allowed`.
2. **Judged with `allowed` in call 4.** A path of call 4 whose last name is `.gitignore` (no case) is class A
   unless it matches `allowed`. The other paths of call 4 keep `ignored_in_code`. Thus `.venv/.gitignore`,
   `.pytest_cache/.gitignore` and `.ruff_cache/.gitignore` stay class B.
3. **The hidden files need no rule.** The `.gitignore` file itself already makes the tree modified. Under an
   allowed folder it can hide only files of that folder (class B), or a file of `code`, which rule 8 covers.
4. **No case.** On Windows git obeys `tools/.GITIGNORE`. Thus the pathspec has `icase` and `judge` compares the
   name with `casefold`.
5. **No exception for an ignored folder.** An untracked `.gitignore` in a folder that a committed `.gitignore`
   already ignores (for example `lib/sub/.gitignore`) is class A too. Q1212 names no exception. The other rule,
   "such a file hides nothing new, so it does not count", is correct, but the read cannot apply it with the four
   calls: call 4 does not tell which `.gitignore` ignores a folder, and an untracked `.gitignore` higher up can be
   the cause. It needs a fifth call (`check-ignore`) or an own ignore matcher, for the one known case of item 7.
6. **Versions.** The cases file goes from version 1 to 2 (new cases, as its comment says). `version` of
   `[shared]` goes from 1 to 2, because item 7 changes the allow-list (Q1193 versions the allow-list; the change
   of `judge` alone would not change it: the commit of the report identifies the code). `version` of `[repo]`
   stays 1. Thus the report of skellycam gives `tree_rule` `"2.1"`. The tests use `[repo]` version 3 (`"2.3"`), so
   a swapped order still fails.
7. **`dist/.gitignore` in `allowed` of `[shared]`.** `uv build` writes `dist/.gitignore` with `*` into its default
   output folder, and `tools/build_info.py` runs during that build. Without the pattern, each wheel and sdist
   records `tree_modified` true. Each repository that builds with uv meets the file, so the pattern is shared. It
   names the one file, not `dist/**`: a new file in `dist/` that no committed `.gitignore` ignores stays class A.
   The product imports and runs nothing from `dist/`.

## Reason

Item 1 keeps four calls and one deadline. Item 2 keeps the pattern lists of the kit as they are. Item 3: the rule
needs no list of the hidden files, so the read stays one boolean. Item 4: a test showed that git on Windows obeys a
`.GITIGNORE`. Item 6: the field `tree_rule` names the version of the lists that judged the tree (Q1193). Item 7:
the review of the first build found the file; the narrow pattern is the smallest fix and needs no new call.

## Evidence

On the Windows system of the lane, git 2.43.0.windows.1, temporary repositories in the scratch folder, not
committed:

- An untracked `tools/.gitignore` with `*` and a `tools/new.py`: call 2 lists neither file, and call 4 of today
  lists nothing. Thus the tree was clean. With the line `new.py` only, call 2 gives `? tools/.gitignore` (class A
  today). An untracked `skellycam/.gitignore` with `*`: call 4 of today lists it and `skellycam/new.py`.
- With the new pathspec, call 4 lists `.venv/.gitignore`, `docs/x/.gitignore`, `lib/deep/.gitignore` (in a folder
  that the committed `.gitignore` ignores) and `tools/.gitignore`.
- `tools/.GITIGNORE` with `*` (`core.ignorecase=true`) hides `tools/new.py` and itself from call 2. Call 4 lists it
  only with `icase`.
- On the main checkout of the lane machine, the new call 4 lists only `.pytest_cache/.gitignore`,
  `.ruff_cache/.gitignore` and `.venv/.gitignore`: all class B.
- A clone of commit `d426fa29b` in the scratch folder, uv 0.13.7: `uv build` (sdist and wheel) left one untracked
  `.gitignore`, `dist/.gitignore` with `*`. Before item 7, `build_info.build_info` gave `tree_modified` true, and
  the `build_info.json` in the wheel and in the sdist both held `true`. With `dist/` removed, it gave `false`.
- In the same clone: `npm ci`, `tsc`, `vite build` and `electron-builder --dir` (electron-builder 26.18.0) left no
  `.gitignore` outside `node_modules/`. The PyInstaller step and the NSIS installer were not run. A text search
  finds no `.gitignore` in the source of PyInstaller 6.22.3, `vite`, `electron-builder` and `app-builder-lib`.
  In CI, `tools/build_info.py --require` runs before PyInstaller and the UI build.

## Open work

See [open-work.md](../open-work.md).
