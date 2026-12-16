# B2R0 — Choices of the move of the certify auto focus step, and no one stop mechanism

**Status:** proposed, 2026-12-16 (agent of the lane `dom/review-certify-focus`; finding 2 of the code review of
`dom/native-jpeg`; the supervisor accepted the design review with its changes M1 to M6).

## Decision

1. **The auto focus step of 5.4.1 moves to `skellycam/core/certify/focus.py`** as free functions. The first argument
   is the `Session`, with no annotation (beartype would add a check). The functions:
   `focus_step`, `kill_set`, `focus_status`, `step_scan`, `next_frames`, `measure`, `focus_apply`, `focus_camera`
   and `focus_close`; the helpers `gray_eighth`, `four_digits`, `focus_read_true`; the constants `FOCUS_*` and
   `CONTROL_READ_S`. The move changes only `self` to `session`, the call form of a moved name, the def lines and the
   imports. `gone`, `close_step` and `late_codes` stay in `session.py`.
2. **`focus_close` moves too**: it is the notice rule of 5.4.1 and the only reader of `windowed` and `unanswered`
   outside the step. The fields `windowed`, `unanswered`, `focus_stopped` and `applies` stay in `Session.__init__`,
   so that `focus_close` finds them also when the step did not run.
3. **The import is in the function**, because `focus.py` imports `Stopped`, `row` and `NO_WATCH` from `session.py`.
   It is the first statement of `Session.run`, so a broken `focus.py` fails before a camera opens. `close_step`
   imports it after `if group is None: return`. The calls are `focus.focus_step(self)` and
   `focus.focus_close(self, group)`, at the old places.
4. **Each moved name has one home**: no shim and no copied constant in `session.py`, so a stale test patch fails.
   Build check: `git grep -nE "FOCUS_|CONTROL_READ_S|gray_eighth|four_digits|focus_read_true|def (focus_|kill_set|step_scan|next_frames|measure)" -- skellycam/core/certify/session.py`
   finds nothing.
5. **The tests patch `focus`.** `Watch` and `Spy` call `FOCUS.focus_status(session, unit)`. The patch of
   `FOCUS_WAIT_S` in T-CERT-283 changes no wait, as before (a bound default, and the test replaces `next_frames`).
   It stays (CR10).
6. **The warning of a failed focus change** logs to `skellycam.core.certify.focus`, with the same text. No spec,
   handler or test reads that logger name.
7. **One stop mechanism for certify (CR8) is not built.** The close hold (N3) and the window hold (5.4.1) of
   `_drive` stay two cases, and its list boxes stay.
8. **New tests.** T-CERT-394 to T-CERT-396: a quick `over-budget` in the close, `crashed` over a held cause, and bad
   output in a window (stop cases of `_drive` with no test). T-CERT-397 to T-CERT-402 run the step on a `Session`
   with a fake manager and a scripted scan, with no real wait, for the mutants that no test killed.

## Reason

- Items 1 to 6: `session.py` had 1,186 lines (the review counts a file over 1,000 lines as a blocker); now 927, and
  `focus.py` 287. The step has its own spec section and test files.
- Item 7: the two holds differ for reasons that the spec fixes:
  - D1, who opens it. The caller opens the window when it answers `True` to `begin("<label>:auto-off:af")`, before
    the answer leaves (5.4.1 the caller, item 1). A guard message from the session comes after the answer, so a
    cause in between would kill during the write. A guard before the `begin` would hold a stop in step 2 before the
    answer, which stops at once with no write today.
  - D3, the start of the limit. The close limit starts at `closing`, from the bounds of the product close (5 s + 8 s
    for each camera, 9.3). The window limit starts at the cause (23 s): a limit from the open of the window would
    kill in a normal step.
  - D6, the chain. A window hold becomes a close hold at `closing`, with a new start time (item 4(b)). A stop that
    started in the window must not cut the close that it caused.

  One mechanism must keep each of these as a case. It saves no line and no concept, and it changes the time of a
  kill in camera-safety code.

## Evidence

- A script compared the moved bodies with the old methods after one normal form (`self.<moved name>(` to
  `<moved name>(session, `, `self.` to `session.`, no whitespace): the 9 functions are the same, and the helpers and
  the 6 constant lines are the same text. The move added to `session.py` only the two imports and the two calls.
- Mutants before the move, each with the tests that its asserts predict (`-x`). Killed by existing tests: no
  `unanswered.add` at an `open-failed` (T-CERT-275 a, a2), no `focus_stopped` at a write that did not end, after the
  write, at a failed read-back and after a step 5 with no `"on"` (T-CERT-275 b, 275 a, 282, 273), and no
  `raise error` after a failed scan (T-CERT-282 c). Killed only by the new tests: no `windowed.discard`, `kill_set`
  always false, no `unanswered.add` after an apply that did not end, no `raise error` at the end or after a camera
  left, no return for a camera that left after step 4, and no `focus_stopped` for a camera that left in step 1, 2,
  4 or 6. Two sites of `focus_stopped` are equivalent: both raise, the loop of `focus_step` ends, and only
  `focus_camera` reads the flag. After the move the same tests killed the same mutants. Of the mutants of the
  design review, N1, N2, N4, N7, N8, N14 and N16 were killed by existing tests, and N3, N18 and N20 only by
  T-CERT-400 to T-CERT-402. N19 is equivalent: an import of `focus_step` in `run` binds at each call, after a patch.
- Windows only. [NV] Linux and macOS (CI runs the tests), real cameras, and the PyInstaller collection of an import
  in a function.

## Alternatives rejected

- A mixin on `Session`: it hides the members that the step uses (it reads 9 attributes, writes 4, calls 7).
- `focus_close` in `session.py`: safe, but the window fields then have readers in two files.
- One guard protocol with typed `Guard` and `Unguard` events from the session: it cannot keep D1.
