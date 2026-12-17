# TGD0 — Choices of the format 1.11.0 lane

**Status:** superseded by [M778](M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md), 2026-12-14 (user, Q1506; commit to dom/log-q1503; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md); commit to dom/answers-q1462; was proposed, 2026-12-09 (agent; waits for the user))). [ADR-ZP56](ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md) built the rule-16 order and the exact `total` of item 9.

## Decision

The owner agreed (Q1413, his word: "agree") to the recommendation: skellycam does the work that report
format 1.11.0 gives it, in one lane with the newer kit, spec and tests first; the work is not needed for the
end-to-end test of the owner. The contract is `report-format.md` at commit `2874c9c` of skellycertify, with its
entries skellycertify ADR-BDJ3 (the tree fields and the tree rule) and skellycertify ADR-J96E (the list of the
check names). The spec is [specs/certify.md](../../specs/certify.md) 3.1, 3.5.16 and 3.7. An agent made these
choices. Each one waits for the user.

1. **The kit.** The pull takes kit commit `4e67134` (the head of the kit branch; it holds `cb6f6f8`). No unit
   needed `--replace`. The new kit skill `kit-or-local` gets a row in the skills table of `AGENTS.md`, as in the
   kit `AGENTS.md`. `references.bib` stays as [ADR-M90G](M90G-choices-of-the-kit-pull-to-087eb97.md)
   repaired it; the new citation check accepts it.
2. **The list.** `specs/certify-checks.yaml` is the one list of the check names. `certify_spec` of `kit.toml`
   names it. Each entry has `name`, `level` and the extra key `built` (true when the code writes the row, false
   for a name of `not_built`). A probe has `device_classes`: `usb-camera-v4l2` or `usb-camera-avfoundation`. The
   spec text describes the list and is no longer the list. The levels come from the code and from 3.6.2. A name
   of the old spans that the code does not write and that `not_built` does not give is not in the list (for
   example `system:backend`, `group:take-30` and the filled-in examples).
3. **The test of the list.** T-CERT-262 has its own small reader of the fixed form, and a strict pattern for each
   placeholder (`<label>`, `<model>`, `<base>`, `<w>`, `<h>`, `<format>`). It reuses no older test.
4. **The rule file in the commit.** Call 1a is `ls-tree -z --full-tree HEAD -- certify-tree-rule.toml`. Call 1b
   is `cat-file blob <id>`. No `blob` record of call 1a (no record, or a folder or a submodule at the path)
   gives `null`, `null` and the word `no-rule`: the commit holds no rule file. The build tool runs call 1a and no
   call 1b; a commit with no rule file gives no value, and the tool then copies no build file, because that file
   can be of another commit.
5. **`tree_check`.** `git` when git gave the value, `build-file` when the build file gave it, `none` when
   `tree_modified` is `null` (also for `no-rule` and `skipped`).
6. **`tree_rule`.** `package.tree_rule` is the sha256 of the bytes of call 1b when they are a valid rule file,
   else `null`. Only a read of the commit (`git` or `no-rule`) writes it; a read that did not reach the commit
   leaves it out. `details.tree_rule` keeps the rule version.
7. **The small format changes.** `tree-not-checked` for a `false` that is not from git; `memory_bytes` in whole
   MiB; the option `setups=None` of `certify()` and `certify_plan()`, which changes nothing, and `"setups": []`
   in the plan.
8. **No generated version file.** The version is in the tracked `skellycam/__init__.py`, so `[repo]` of
   `certify-tree-rule.toml` does not change.
9. **Not built.** The camera-name order of rule 16 of C 6, the exact count of `total`, `package.dependencies` and
   the field `seconds`. Not checked: C 5.6 and C 5.8 for each check. Spec 3.7 gives each change and its state.

## Reason

The contract makes the list, the `tree-not-checked` rule and the schema id necessary for a valid 1.11.0
report. `tree_check` and `tree_rule` are optional; the lane writes them because they cost little and tell the
reader the source of `tree_modified`. Each choice is the smallest change that keeps the old rules true. A larger change, for example a new order of the camera
names or a new count of `total`, changes visible behaviour, so the owner decides it.

## Consequences

- A report of a commit with no rule file is not valid (`modified-tree`), as the contract says.
- A frozen or installed build writes `tree-not-checked` with a `false`, until a `record` or `manifest` check
  exists.

## Alternatives rejected

- A sha256 in the build file: the build file has a fixed form (T-CERT-204), and the field is optional.
- `tree_rule` as the rule version: format 1.11.0 defines it as the sha256.

## Open work

See [open-work.md](../open-work.md).
