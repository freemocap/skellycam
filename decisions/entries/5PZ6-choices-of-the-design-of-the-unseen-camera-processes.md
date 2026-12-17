# 5PZ6 — Choices of the design lane for the camera processes that the caller did not see, and one open question

**Status:** absorbed into [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#95-cleanup-a`](../../specs/certify.md#95-cleanup-a), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), [`specs/certify.md#192-the-review-fixes-and-format-160-u`](../../specs/certify.md#192-the-review-fixes-and-format-160-u), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1397; commit to dom/decisions-q1382; was proposed, 2026-12-07 (agent of the design lane of Q1218))).

## Decision

The rule of the user is rule 1 of
[ADR-8V1N](8V1N-decisions-of-the-user-certify-ends-unseen-camera-processes-q1218-q1219.md) (option (b)). The
design is in `specs/certify.md` 9.3 (the bullet "The camera processes that the caller did not see"), 9.5, 17
(T-CERT-218, T-CERT-219) and 19.2 item 6. These are its choices:

1. **Each stop, not only a crash.** One lookup in each stop of `_ChildSession`, after one wait for each session
   (at most `EXIT_LIMIT_S`) on the sentinel of the session child. The lookup runs also when the main process still
   lives after the wait.
2. **The same treatment.** A found process gets the wait and the kill of its stop. No new report field.
3. **Windows identity.** The three rules of 9.3: the parent pid, the create time, the handle (a check in the
   code). No check of the command line. A clock that steps back can cause a miss, never a wrong kill.
4. **One snapshot, and its errors.** `psutil._ppid_map()`, a private call, held by the pin `psutil==7.2.2` and
   by T-CERT-219. The lookup catches each of its errors, as `remember()` does, and the stop goes on with the seen
   processes: an error never stops the grace wait, the kill, phase G or the report.
5. **The seam of the test.** T-CERT-218 replaces `_ChildSession.remember` with a no-op, so the lookup is not in
   `remember()`. The test kills the processes that it kept in a `finally`.
6. **Linux and macOS.** The same code runs and finds nothing. The user answered Q1220 with option (C)
   ([ADR-Y49B](Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md)). T-CERT-218 has no skip and no expected-fail mark. On Linux and macOS it asserts rule 1 of
   ADR-Y49B: the camera process ends at its heartbeat limit, within 30 s of the crash.
7. **Question for the user** (Q1220, answered with (C) by [ADR-Y49B](Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md); (A) and (B) are not built). On Linux and macOS the system gives an orphan to pid 1 or to
   a subreaper when its parent ends [NV]. A lookup by the parent pid after the death then finds nothing. A more
   frequent `remember()` and a snapshot at the death leave a gap, so they are not correct. The options:
   - (A) The session child calls `os.setsid()` at its start, before it starts a camera process. Each camera
     process and its children inherit the process group. A stop waits with `os.killpg(pid, 0)` until it gives
     `ESRCH`, and kills with `os.killpg(pid, SIGKILL)`. POSIX does not reuse a process group id while a member of
     the group lives [NV]. Cost: Ctrl+C of a console then reaches only the caller; the caller then stops the
     session in its `finally` (the Ctrl+C bullet of 9.3 changes). The faults that the design review found, each
     [NV] (read, not run):
     - The dead session child is a zombie and a member of its group until the caller joins it. The caller must
       join it before it polls `killpg(pid, 0)`, or the poll never gives `ESRCH`.
     - Ctrl+Z, and the SIGHUP of a terminal that closes, no longer reach the session.
     - A parent app that kills its own process group no longer reaches the session.
     - `os.setpgid(0, 0)` is a smaller change than `os.setsid()`: a new group in the same session.
   - (B) The session child sets an environment token; the caller reads the environment of each process. No
     signal change, but a scan of each process, and the read on macOS is [NV].
   - (C) No change on Linux and macOS: the camera process ends at its heartbeat limit, about 10 s after the
     crash, and holds the camera until then.

   Recommendation: (A). It is exact, it needs nothing from the crashed child, and it is one call in the child
   and two calls in the caller. It is not option (b) as worded, so it needs the answer of the user.

## Reason

1. Each stop has a gap: `stop()` reads the tree, then kills. One lookup in `stop()` covers each path.
2. 8.3 already gives `camera-not-restored` for a camera with a step that ran at a stop. The fault gave only the
   extra row `not-deleted`.
3. On Windows the handle of the session child stops the reuse of its pid, so a command-line check adds nothing.
4. The lookup must be fast in a cancel: about 9 ms for one snapshot, about 5 s for `process_iter(["ppid"])`.

## Evidence

Local study, this Windows machine only, Python 3.13.18, psutil 7.2.2, about 560 processes
([`probe_orphan_after_parent_death.py`](../scripts/probe_orphan_after_parent_death.py)): a spawn child starts a
spawn grandchild and ends with `os._exit(7)`. Then `psutil.Process(<dead child pid>)` raises `NoSuchProcess`.
`psutil._ppid_map()` (8.9 ms) gives the grandchild with the dead pid as its parent, created 0.064 s after the
child. The kill ends it. The first `process_iter(["ppid"])` took 4909 ms.

Code facts: in `skellycam/core/certify/run.py`, `_drive` calls `remember()` only after more than 1.0 s;
`_ChildSession.stop` waits only for `self.tree`; the crash path calls `stop("grace")` after the child is dead.
`descendants()` of `test_certify_review.py` does not see an orphan.

The Linux and macOS facts are not verified. After the answer to Q1220, T-CERT-218 in their CI jobs gives the
result (no device needed).

## Alternatives rejected

- A retry of the folder delete: rule 3 of ADR-8V1N.
- A Windows job object: more code, and the lookup works on Windows.
- A Linux subreaper in the caller: Linux only, and it changes the caller process (FreeMoCap).

## Open work

[open-work.md](../open-work.md)
