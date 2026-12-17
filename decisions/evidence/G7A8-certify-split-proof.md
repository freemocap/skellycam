# The proof of the split of the certify run module (2026-12-15)

The evidence of [ADR-G7A8](../entries/G7A8-choices-of-the-split-of-the-certify-run-module.md). Windows 11, Python
3.13.18, pytest 9.2.0, the fake cameras of the test suite. No real camera.

## 1. The report dump

`certify_split_report_dump.py` is a pytest plugin. It wraps `skellycam.core.certify.run.run` and writes one JSON file
for each call: the test id, the report, each progress message, `wedged_out`, and the exception class of a call that
raises. The wrapper writes the file in a `finally`. The command of each run, in the worktree:

```sh
P1="not pace and not capture_timing and not capture_local and not camera_hardware and not recorder_bench and not alone"
P2="pace or capture_timing or capture_local or camera_hardware or recorder_bench or alone"
REPORT_DUMP_DIR=<folder> uv run pytest -n 4 --dist loadgroup -p certify_split_report_dump skellycam/tests/certify -m "$P1"
REPORT_DUMP_DIR=<folder> uv run pytest -p certify_split_report_dump skellycam/tests/certify -m "$P2"
```

The folder of the script is on `PYTHONPATH` for these runs only. Also the progress messages: the plugin records them
only when the test gave a progress callable, so it does not change the run.

| Run | Tree | Phase 1 | Phase 2 | Calls |
|---|---|---|---|---|
| before | ad842fade (before the split) | 691 passed, 1 xfailed | 36 passed | 295 |
| after 1 | 9e3c08ea6 (after the split) | 693 passed, 1 xfailed | 36 passed | 297 |
| after 2 | 9e3c08ea6 | 693 passed, 1 xfailed | 36 passed | 297 |

The two new calls are T-CERT-390 and T-CERT-391. The plan was two runs before the split. The second run waited for
the test lock past the split commits, so it ran after the split. The two runs of one tree give the mask.

`certify_split_compare_dumps.py <after 1> <after 2> <before>` masks per test and by key name: a key whose value
differs between the two runs of one tree is masked in that test only. Each other byte is compared exactly.

- 260 of 295 calls are equal after the mask.
- 35 calls differ only in the measured numbers of a row or a progress message: `frame_count`, `rows`, `seconds`,
  `frames_checked`, `seconds_to_ready`, `frames_compared` and `frames`. These change between two runs of one tree.
- No call differs in a check name, a result, a reason, the order of the checks or the messages, `cleanup`, the
  notices, the summary, the exception class or `wedged_out`.
- One call is not stable: in T-CERT-279, check 62 is `fail` `too-few-frames` in "after 2" only. "before" and
  "after 1" give `pass`. The mask hides `result` and `reason` of that call only.
- T-CERT-201 gives the commit of a temporary repository that the test makes. It differs by design.

## 2. What the dump does not see

The dump sees only the `run()` calls of the test process. It does not see:

- the Ctrl-C cases of `ctrl_c_child.py` and the caller that dies in a step (`test_certify_focus_stops.py`): they run
  `run()` in a subprocess;
- a kill, a restore of a camera, a process that is left, and the test lock: the report holds none of these.

The tests of these cases passed before and after the split (section 1), and the mutants of section 3 prove that the
tests see the moved code.

## 3. The mutants

Each mutant changes one place of the product, runs the tests that the third column gives (`-x`), and puts the file
back byte for byte. The tree was clean after the run.

| Mutant | Place | Tests | Result |
|---|---|---|---|
| F1-removed | `run.py`: the first `wedged_out.update` of the `finally` is gone | `test_certify_gate.py` `-k "t_cert_370 or t_cert_390 or t_cert_368"` | killed |
| F3-F4-swapped | `run.py`: `_kill_detection` and the second `wedged_out.update` change places | `test_certify_gate.py` `-k "t_cert_370 or t_cert_390"` | killed |
| F4-removed | `run.py`: the second `wedged_out.update` is gone | `test_certify_gate.py` `-k "t_cert_370 or t_cert_390 or t_cert_368"` | killed |
| inner-try-gone | `run.py`: the inner `finally` after "cleaning-up" becomes `else` | `test_certify_gate.py` `-k "t_cert_370 or t_cert_390 or t_cert_368"` | killed |
| held-ids-raised-ignored | `run.py` `_held_ids`: `raised` is ignored | `test_certify_gate.py` `-k "t_cert_368 or t_cert_370"` | killed |
| held-ids-no-held | `run.py` `_held_ids`: `held` is ignored | `test_certify_gate.py` `-k "t_cert_368 or t_cert_370"` | killed |
| state-rows-empty | `run.py` `_RunState`: `rows` starts empty | `test_certify_gate.py` `-k "t_cert_391"` | killed |
| state-focus-1 | `run.py` `_RunState`: `focus` starts at 1 | `test_certify_app_screens.py` `-k "t_cert_348"` | SURVIVED |
| reap-no-wait | `processes._reap`: no wait for the exit code | `test_certify_reap.py` | killed |
| kill-tree-parent-only | `processes.kill_tree`: only the parent | `test_certify_review2.py`, `test_certify.py` `-k "t_cert_218 or cancel"` | SURVIVED |
| recheck-no-restart | `phase_g._recheck_loop`: no new child after a close | `test_certify_ctrl_c.py` `-k "t_cert_252"` | killed |
| recheck-no-kill-at-limit | `phase_g._recheck_loop`: no kill at the limit | `test_certify_ctrl_c.py` `-k "t_cert_252 or t_cert_258"` | killed |
| opencv-finally-gone | `opencv_block`: no `probe.stop()` at an exception | `test_certify_ctrl_c.py` `-k "t_cert_259"` | killed |
| opencv-held-add-gone | `opencv_block`: a hung camera is not held | `test_certify_gate.py` `-k "t_cert_368"` | killed |
| drive-no-drain | `session_host._drive`: the events before the stop are not read | `test_certify_review.py`, `test_certify_cases.py` `-m "not certify_slow"` | killed |
| drive-kill-not-grace | `session_host._drive`: a time-out stops with `kill` | `test_certify_review.py` `-k "review_9"` | SURVIVED |
| alive-is-alive | `_ChildSession.alive`: `is_alive()` in place of the sentinel | `test_start_method.py` `-k "psutil_reaped"` | SURVIVED |
| unseen-gate-always | `_ChildSession.stop`: the lookup only while the child lives | `test_certify_review2.py`, `test_certify_reap.py` `-k "t_cert_219 or t_cert_308 or t_cert_309"` | killed |

`mutate.py` of the lane ran them at 9e3c08ea6 in one exclusive slot. Four mutants survived the first selection:

- `state-focus-1`: only a report made with no `_run` sees the start value of `focus`. T-CERT-348 now asserts that
  such a report has no `limits` block.
- `drive-kill-not-grace`: the assert of `test_review_9` on the closes of the camera also passes after a kill. The new
  test T-CERT-392 asserts the mode of the stop.
- `kill-tree-parent-only`: in the session stop, the processes that `remember()` and the lookup found are killed
  after `kill_tree`, so the selected tests see no process left. The new test T-CERT-393 kills a real tree that the
  test makes.
- `alive-is-alive`: POSIX only (section 4).

A mutant counts as killed only when its test passed on the clean tree in the same job. A second run at dd57bbfd4
with a wider selection does not count for `kill-tree-parent-only`: T-CERT-393 then also failed on the clean tree.
On Windows the `python.exe` of a venv is a launcher, and the interpreter is its child, so the parent of the grandchild
was not the `Popen` pid. 7b86b1e44 makes the test accept each parent chain from the grandchild to the child of the
test. In that wider run, `test_certify.py`, `test_certify_cases.py`, `test_certify_ctrl_c.py` and
`test_certify_review.py` passed with `kill-tree-parent-only` (147 passed), and `test_certify_review.py` passed with
`drive-kill-not-grace`.

### The third round (7b86b1e44, one job, `--shared` lock)

The three tests passed 10 times on the clean tree: `test_certify_review2.py -k "t_cert_392 or t_cert_393"` and
T-CERT-348, 4 passed in each run. Then each mutant ran against its new test:

| Mutant | Test | Failed assertion | Result |
|---|---|---|---|
| state-focus-1 | T-CERT-348 | `assert "limits" not in report["details"]` | killed |
| drive-kill-not-grace | T-CERT-392 `[timed-out-grace]` | `(out.stop, session.modes) == (over, [mode])`: `["kill"]` for `["grace"]` | killed |
| kill-tree-parent-only | T-CERT-393 | `assert grandchild not in alive`: the grandchild lives after `kill_tree` | killed |

## 4. Not verified

- `alive-is-alive` changes a POSIX branch: on Windows `alive()` gives the same answer both ways. [NV] on Linux and
  macOS. The Linux and macOS jobs of `test.yml` run `skellycam/tests/capture/test_start_method.py`.
- The real Media Foundation session and its camera processes, and the Linux and macOS OpenCV detection thread: the
  suite with fakes does not reach them.
