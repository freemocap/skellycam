# The proof of the move of the certify auto focus step (2026-12-16)

The evidence of [ADR-B2R0](../entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md).
Windows 11, Python 3.13.18, pytest 9.2.0, the fake cameras and fake managers of the test suite. No real camera.
The scripts are in [`../scripts/`](../scripts/). Run each one from the repository root.

## 1. The comparison

`certify_focus_compare.py 78fdc0f21` compares the methods of `Session` before the move with the functions of
`focus.py`. Normal form: `self.<moved name>(` becomes `<moved name>(session, `, each other `self.` becomes
`session.`, and all whitespace goes. Result at 66101ef28 and again in the tree of this round: the 9 moved functions
are the same; `gray_eighth`, `four_digits`, `focus_read_true` and the 6 constant lines are the same text; `focus.py`
has no other function. The lines that the move added to `session.py` are the two imports and the two calls.

## 2. The mutant batches

`certify_focus_mutants.py <list> <log dir>` changes one place of the product, runs the tests of the mutant with
`-x`, and writes the file back byte for byte. A mutant is killed when a run fails. The lists:

| Batch | Code | Command that writes the list |
|---|---|---|
| search | before the move | `certify_focus_make_mutants.py pre <out> --search` |
| predicted | before the move | `certify_focus_batches.py pre-predicted <out>` |
| gap-pre | before the move | `certify_focus_batches.py gap-pre <out>` |
| post | after the move | `certify_focus_batches.py post <out>` and `gap-post` |
| new-gaps | after the move | `certify_focus_batches.py new-gaps <out>` |

"Before the move" is `session.py` of 78fdc0f21. "After the move" is `focus.py` of 66101ef28 (the same at 3fd01c9d1).

- **search**: each mutant runs the three files `test_certify_focus.py`, `test_certify_focus_faults.py` and
  `test_certify_focus_stops.py` in full. Only N5 ended. The batch held the exclusive test lock for hours, so the
  supervisor ended it during N6. No other result of this batch counts. Its list gave the predicted tests of the
  other mutants in an earlier form. N5 has no predicted test, so the script writes the same N5.
- **gap-pre**: the first run is not counted. Its kills came from an `IndexError` of the fake measure, not from an
  assert. The fake then counted the measures of each camera. The second run (ids with `-r2`) is the result below:
  each mutant failed an assert of a new test. N13-1, -2, -7 and -10 failed "a write to the next camera".

## 3. The mutants

"Existing tests" are the tests before this work. "New tests" are T-CERT-397 to T-CERT-402 in
`test_certify_focus_step.py`.

| Mutant | Place | Existing tests that ran | Result | New tests: before / after the move |
|---|---|---|---|---|
| N5 | `focus_camera`: no `windowed.discard(label)` | the three focus files in full: 68 passed, then 20 `alone` passed | SURVIVED | killed / killed |
| N6 | `kill_set` gives `False` | T-CERT-277 `[held-write]` | SURVIVED | killed / killed |
| N9 | `focus_camera`: no `unanswered.add`, write timed out | none | - | killed / killed |
| N10 | the same, `open-failed` at the write | T-CERT-275 a/f `[a]` | killed, before and after | - |
| N11 | the same, step 5 timed out | none | - | killed / killed |
| N12 | the same, `open-failed` at step 5 | T-CERT-275 a2 | killed, before and after | - |
| N15a | no `raise error` at the end | none | - | killed / killed |
| N15b | no `raise error` after a camera left | none | - | killed / killed |
| N15c | no `raise error` after a failed scan | T-CERT-282 c | killed, before and after | - |
| N17 | no return for a camera that left after step 4 | none | - | killed / killed |
| N13-1, -2, -7, -10 | no `focus_stopped` for a camera that left in step 1, 2, 4 or 6 | none | - | killed / killed |
| N13-3 | no `focus_stopped` at a write that did not end | T-CERT-275 b | killed, before and after | - |
| N13-4 | the same, after the write | T-CERT-275 a/f `[a]` | killed, before and after | - |
| N13-5 | the same, at a failed read-back | T-CERT-282 | killed, before and after | - |
| N13-9 | the same, after a step 5 with no `"on"` | T-CERT-273 | killed, before and after | - |
| N13-6, N13-8 | the same, before a `raise` | not run: equivalent | - | - |

N13-6 and N13-8 are equivalent: the next statement raises, the loop of `focus_step` ends, and only `focus_camera`
reads the flag.

The mutants of the design review ran only after the move, each with one predicted existing test:

| Mutant | Place | Existing test | Result | New test |
|---|---|---|---|---|
| N1 | `except Stopped` of the refused `begin` catches another class | T-CERT-276 `[cancel]` | killed | - |
| N2 | `Stopped` imported from `opencv_rate` | T-CERT-276 `[cancel]` | killed | - |
| N3 | a refused `begin` of the write is caught, and the write goes on | T-CERT-284 a | SURVIVED | T-CERT-400: killed |
| N4 | no `windowed.add(label)` | T-CERT-275 b | killed | - |
| N7 | no `applies.append(task)` | T-CERT-275 b | killed | - |
| N8 | `focus_apply` gives `True` at the limit | T-CERT-275 b | killed | - |
| N14 | no scan before step 5 | T-CERT-282 c | killed | - |
| N16 | no wait of `CONTROL_READ_S` | T-CERT-292 | killed | - |
| N18 | no scan of the other cameras in a step | T-CERT-280 | SURVIVED | T-CERT-401: killed |
| N19 | `run` imports `focus_step` by name | T-CERT-279 | SURVIVED | equivalent |
| N20 | `focus_close` before the release loop of `close_step` | T-CERT-275 a/f `[a]` | SURVIVED | T-CERT-402: killed |

N19 is equivalent: the import is in the function, so it binds at each call, also after a patch.

## 4. Not verified

- Linux and macOS: CI runs these tests there. [NV] for the mutants.
- Real cameras, and the PyInstaller collection of an import in a function. [NV]
