# X9DC — Choices of the collect of the ended certify children, and of the Linux CI fixes

**Status:** proposed, 2026-12-14 (agent; waits for the user).

## Decision

The user answered Q1500, Q1501 and Q1502 with "agree". The lane made these choices on top of the answers.

1. **The rule of Q1500** is in [certify.md 2.1.1](../../specs/certify.md#211-the-collect-of-an-ended-child-u-q1500-p-adr-x9dc).
   The code is not built: a design review reads the rule first.
2. **Not one `join(0)`.** The code asks for `exitcode` again for at most 1 s (`REAP_LIMIT_S`). One question just after
   the sentinel can come too early.
3. **No `join` with a timeout above 0.** On POSIX it waits with no limit when the sentinel shows the end.
4. **The place in `stop()`.** The collect comes after the lookup of the unseen camera processes and before the wait of
   `GRACE_S`.
5. **The pid.** After the collect, `remember()` and the lookup do not use the pid of the session child. This is more
   than the "one line in two places" of Q1500. Without it, the earlier collect makes the time longer in which a stop
   could kill the children of another program that got the pid.
6. **The tests** T-CERT-300 to T-CERT-303 look at the process table and at a plain attribute. They do not read
   `exitcode`, because that read collects the child.
7. **Q1501.** `workers` of `playwright.player.config.ts` is 1 when `CI` is set and the system is Linux. Windows CI and
   macOS CI keep 2. The local count does not change.
8. **Q1502.** T-CERT-261 allows signal 0 on Linux and macOS only. On Windows 0 is `signal.CTRL_C_EVENT`, a Ctrl-C,
   and the rule of the test forbids it.

## Reason

- The cause is in the change of 2026-12-08 (commit 8a5169080): it removed `child.join(1.0)` of `_recheck`, and the new
  `_RecheckChild` asks only the sentinel. `_ChildSession.stop()` never collected the child: `finish()` did, and a
  `KeyboardInterrupt` skips `finish()`.
- Only Linux and macOS show the fault, because Windows has no zombie. On each system the tests can see that the caller
  never asked for the exit code.

## Consequences

- A stop or the end of a phase G child can take up to 1 s more, only when the exit code does not come.
- The browser suite of the Linux job takes longer: at most about 5.6 minutes in place of 2.8 minutes. The job limit is
  30 minutes.

## Evidence

- Item 2: `decisions/scripts/probe_reap_after_sentinel.py 500 3`, Python 3.13.18, psutil 7.2.2, Linux 5.15 under WSL 2 on
  the system of the author, 2026-12-14. Three runs: one `join(0)` just after the sentinel found no exit code for 1 of
  500 children in each run. The longest wait was 0.10 ms. The children opened no device; a driver that closes slowly can make the time
  longer [NV]. The same script: after `psutil.wait_procs`, `exitcode` is `None` and the pid is gone.
- Item 3: `Popen.wait` of `multiprocessing/popen_fork.py` (Python 3.13.18) waits for the sentinel with the timeout, and
  then calls `os.waitpid(pid, 0)`.
- Item 7: the fork CI of 48687b187 and of 8f5818ce8 (2026-12-10). In both runs the same three tests failed on
  ubuntu-24.04, each a test that holds a hover. While each of them ran, the other worker ran 5 to 24 tests, and each of
  these opens a window. The tests of one run took 299 s and 336 s in sum.

## Alternatives rejected

- One `join(0)`: it can miss the exit code (item 2).
- `join(1.0)`, as before 8a5169080: it can wait with no limit (item 3).
- `multiprocessing.active_children()`: it also collects the children of the program that calls `certify()`.

## Open work

[open-work.md](../open-work.md)
