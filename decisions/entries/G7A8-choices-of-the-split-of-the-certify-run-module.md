# G7A8 — Choices of the split of the certify run module

**Status:** absorbed into [`specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4`](../../specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (agent of the lane `dom/review-certify-split`; finding 2 of the code review of `dom/native-jpeg`, without the layering and the guard protocol; the supervisor accepted the design review)).

## Decision

1. **Five modules take the parts of `skellycam/core/certify/run.py`** that have their own spec section. The code moves
   with no change, and no local name changes:
   - `processes.py`: `kill_tree`, `_kill`, `_sentinels`, `_reap`, `EXIT_LIMIT_S`, `REAP_LIMIT_S` (2.1.1, 9.3);
   - `check_rows.py`: `_row`, `STOPS`, `NOT_REACHED` and the row helpers `_unit_of` to `_summary` (3.4, 3.6.1, 11.3);
   - `phase_g.py`: `recheck`, `recheck_in_child`, `_RecheckChild`, `_recheck_loop`, `_recheck`, `_phase_g`,
     `_config_and_request` and the limits of phase G (8.3, 9.3.1 rule 7);
   - `opencv_block.py`: `OPENCV_BASE`, `opencv_skip`, `opencv_in_child`, `_ChildProbe`, `_ThreadProbe`,
     `_opencv_camera`, `opencv_block` (10.8);
   - `session_host.py`: the session child, `_ChildSession`, `_ThreadSession`, `_drive`, `_well_formed`, `FACTS` and
     the limits of the session (2.1, 5.4.1, 9.3).

   `run.py` keeps the public functions, the plan, the progress, the stop of the caller, the OpenCV plan helpers, the
   system checks, `run()` with its `finally`, the record and the report. The child targets stay in `children.py`;
   it imports the new modules after the ignore. The test seams stay beside their twins.
2. **A moved name is used only as `<module>.<name>`.** `run.py` does not import it by name and does not re-export
   it. A stale test patch `setattr(run, "<moved>", ...)` or read `run.<moved>` raises `AttributeError`. Two forms do
   not fail by themselves: a plain assignment, and a patch of `run.time`. The five patches of `time` now call
   `patch_clock` (`test_certify_review.py`), which gives the clock to each caller module that imports `time`.
3. **`_RunState`** (`@dataclasses.dataclass(slots=True)`) replaces the dict `out` of `run()`. Each field has the
   start value of the old key; `focus` is 0 (`_limits(0)` and `_limits(None)` give the same block). `_run` takes
   keyword-only arguments. The steps of the `finally` of `run()` and their order do not change
   ([ADR-6M27](6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md)).
4. **The `detect` rows** of `_detect` and `_detect_row` use `check_rows._row`. The rows are the same.
5. **The logger** of the three log lines of the session host is `skellycam.core.certify.session_host`. The texts do
   not change. No spec, handler, filter or test uses the logger name.
6. **`session.py` does not change here.** `focus_camera` can move as a free function, with no mixin. But the move
   changes about 60 lines of the restore code that the next lane on the stop deferrals rewrites, and it saves only
   about 150 lines. That lane does it.
7. **New tests.** T-CERT-390 (an interrupt in the "cleaning-up" message) and T-CERT-391 (the message after an early
   raise) close the gaps of the design. They passed before the split. Three mutants of phase 3 survived their
   tests, so T-CERT-348 now asserts that a fresh `_RunState` gives no `limits` block, T-CERT-392 asserts the grace
   stop of a time-out (9.3), and T-CERT-393 asserts that `kill_tree` kills a grandchild. Each of the three tests passed
   10 times on the clean tree and failed on its mutant in the same job.

## Reason

`run.py` had 1,867 lines and five subjects. Each module now matches one spec section, and a test patch names the
module that holds the code. Item 2 keeps a stale patch from passing silently.

## Evidence

See [evidence/G7A8-certify-split-proof.md](../evidence/G7A8-certify-split-proof.md): the report dump of each `run()`
call of the certify tests, one run before and two after the split, and the mutants of phase 3. The scripts are
[`certify_split_report_dump.py`](../scripts/certify_split_report_dump.py) and
[`certify_split_compare_dumps.py`](../scripts/certify_split_compare_dumps.py).

The dump sees only the `run()` calls of the test process. It cannot see the runs in a subprocess (the Ctrl-C cases of
`ctrl_c_child.py` and the caller that dies in a step), a kill, a restore, the lock, the record file or the log text.
The existing tests of these cases and the mutants prove them, for example T-CERT-252, 258 and 259 (phase G and
OpenCV children), `test_certify_reap.py` (the reap), T-CERT-392 and 393 (the stops) and `test_certify_gate.py`
(`wedged_out` and the held cameras). The independent code review compared the dumps again with no mask, path by
path: each difference is a measured number, `created_utc`, the commit of the temporary repository of T-CERT-201 or
the one unstable check of T-CERT-279.

[NV]: the mutant `alive()` through `is_alive()` changes a POSIX branch only. The Linux and macOS jobs of `test.yml`
run `test_start_method.py`.

## Alternatives rejected

- A re-export of each moved name in `run.py`: a stale patch on `run` would then reach no code and pass.
- A move of the seams to the tests: it needs a new product argument or patches that replace a test's own spy.
- `report.py`, `plan.py` and `system_checks.py`: each has one caller, and `certify_values.py` and T-CERT-348
  use their names on `run`.
