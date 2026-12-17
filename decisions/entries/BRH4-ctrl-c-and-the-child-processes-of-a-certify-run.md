# BRH4 — Ctrl-C and the child processes of a certify run

**Status:** absorbed into
[`specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4`](../../specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4),
2026-12-09 (commit to dom/answers-q1462; rule 10 of 9.3.1 states the open work of Q1364 and Q1369; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-08 (agent of the spec lane `dom/certify-ctrlc`, after the design review; the owner decided only Q1351)).

## Decision

The words of the owner, 2026-12-08: "Q1351-1354 agree". Q1351 (ADR-9H8G on `dom/certify-cli`): the Ctrl-C fix is
its own camera-safety lane, with a design review and mutation runs. It comes first: the command `skellycam certify`
merges only after this fix is merged. Both lanes can be built at the same time.

[`specs/certify.md` 9.3.1](../../specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4) states the
rules. Its tests are T-CERT-248 to T-CERT-261. The choices of the agent:

1. **Children that ignore.** The session, phase G and OpenCV probe children ignore `SIGINT` and `SIGBREAK` from the
   first statement of the target. The targets move to the light module `children.py`, with plain-data arguments.
2. **The bounded children of a certify run** (the detection, Quick Sync) ignore them too: `in_child` has the flag
   `ignore_ctrl_c`, and only `run.py` gives it (Q1372).
3. **The window** before the first statement stays: only the parent could close it.
4. **No message:** a child that ends with no message while the cancel is set gives `cancelled`.
5. **Phase G** sends `ready` before the factory call. It starts again only after the sentinel shows the end and no
   `ready` came, within the limit of the camera. A limit with no `ready` gives `not-restored`, never `replug`.
6. **The caller** keeps its signal handling. With no handler, `_recheck` waits the rest of its limit before the kill,
   and `_opencv_camera` stops its probe in a `finally`.
7. **Tests** use only fakes, temporary paths and a fake detection backend, with the new marker `certify_slow`. The
   review runs M1 to M18.

## Reason

A console Ctrl-C reaches each process of the console, but only the camera processes ignore it. So a cancel can show
as `crashed`, and a Ctrl-C in phase G can give a false `camera-wedged` and leave controls changed. When each child that
can hold a camera ignores the signal, the caller alone decides the stop, through the `cancel` of the contract. The
import of `run.py` keeps a phase G child in the window for most of a second, so a held key could fill the 5 s limit:
the light module and the `not-restored` result keep that case safe.

## Evidence

Code facts: `_process_entry_point` of `managed_worker.py` ignores `SIGINT` and `SIGBREAK`; `_session_child`,
`_recheck_child`, `_opencv_child` (`run.py`) and `in_child` (`bounded.py`) do not. `_recheck` waits `join(1.0)` and
then kills; `_opencv_camera` has no `finally`. One import measurement on the system of the author (Windows, Python
3.13.18, one run): `import skellycam` 0.28 s, with `skellycam.core.certify.run` 0.77 s.

## Alternatives rejected

- Map each crash during a cancel to `cancelled`: it can hide a real wedge after a camera call.
- Close the window from the caller: it changes the signal handling of the caller or the start code of
  `multiprocessing`.

## Answers of the user, 2026-12-08 and 2026-12-09 (Q1364 to Q1367, Q1369, Q1372)

These answers are decided. Choices 1 to 7 above stay proposed.

- **Q1365.** Yes: the bounded children of the server (detection, Quick Sync check and rate) also ignore Ctrl-C, in
  this lane, through the one wrapper in `bounded.py`.
- **Q1372 (2026-12-09), option (a).** Only the children of a certify run ignore `SIGINT` and `SIGBREAK`. The
  detection child of the server ends at a console Ctrl-C, as before this lane, and the server does not change. This
  answer replaces Q1365 for the server. The reason, from the review of 2026-12-08: the server ends with the forced
  `os._exit`, so `multiprocessing` does not terminate its children; a detection child that ignored the Ctrl-C would
  be an orphan that can still activate cameras, and a quick restart could activate one camera from two processes.
- **Q1366.** Yes: the owner accepts the start-up window. With held keys through the whole limit, the camera is
  `camera-not-restored`, never `camera-wedged`.
- **Q1367.** Yes: this lane does not cover the close of the console window, a logoff, `SIGHUP` or `SIGTERM`. The fix
  path is the restore record on disk (Q608).
- **Q1364 and Q1369.** The words: "b - match FreeMoCap behaviour", then "Agree". `certify()` gets a grace stop at a
  cancel: a cancel closes each camera with its restore, can take up to 12 s longer, and leaves no camera changed, for
  the command and for FreeMoCap alike. It is its own camera-safety lane, with a spec and a design review, after this
  lane. It changes contract 2.4 of skellycertify ("It must kill the child process of that check with its process
  tree") and the wait of FreeMoCap after a cancel (`CANCEL_GRACE_SECONDS = 5.0` in its `quick_check.py`). This lane
  keeps the behaviour of today: T-CERT-250 and T-CERT-256 expect `camera-not-restored` for a camera with a running
  step.

## Open work

The certify item of [open-work.md](../open-work.md).
