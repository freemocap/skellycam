# GN2W — Choices of the camera dependencies of the check cycle of FreeMoCap

**Status:** proposed, 2026-12-15 (agent; item 10 is a decision of the user, Q1601). FreeMoCap planned to close the
cameras, run a check, and open the same cameras again. FreeMoCap and the supervisor agreed eight dependencies and the
memory rule, and two design reviews read the design. Then FreeMoCap dropped that check cycle. Items 1 to 9 are choices
of the agent for the parts that stay.

## Decision

1. **The memory.** The memory of failed cameras is `CameraGroupManager.closed_failures`
   ([`specs/windows-capture.md` 11.3](../../specs/windows-capture.md)). A failure blocks when its code is in
   `CUT_CODES` or `WEDGE_CODES` (`blocks` in `failure_codes.py`). A blocking entry keeps the camera
   closed on the automatic paths: the carry of a reopen, a tick and the auto-apply. Only a Connect (a create with no
   carry) or a retry that opens the camera clears it.
2. **The close writes the memory at its end.** `CameraManager.close` copies the statuses in a `finally` after the
   joins, also when a close step raises. A copy does not replace an entry that blocks. A status keeps a blocking
   failure that came after a first failure that does not block (`later_failure`), and the hang flag counts as `hung`.
3. **A cut close.** A worker that is alive at the end of the close is `not-killed`; else a worker that the close killed
   is `killed`; else one that it terminated is `terminated`. A thread worker that ends after its flag is `terminated`.
   Each cut camera gets the entry `camera-close-cut` or `not-killed`, which replaces the copied status.
   `cut_camera_ids()` reads the cut of each manager of the last `close_all_camera_groups` call at call time, so the
   writes after a cancel also show. The cut of one manager merges across its close attempts.
4. **An ended process with no failure.** A worker that ended with an exit code that is not 0, that was not cut and
   whose status has no failure gets the entry `process-ended`.
5. **The unselect.** `remove_camera` records the camera as failed also when its failure blocks after the join or its
   worker is still alive. It stores `failed` or `dead` only. `restart_camera` starts no new worker while the old one
   is alive: the camera becomes `failed` with `previous-process-alive`, stage `open` (unix-capture.md A-13).
6. **A tick.** A remembered camera with a blocking entry joins a running group failed, with no
   process, when the request does not name it in `retry_camera_ids`: an unselected camera gets its old status back,
   and another camera takes a spare place. The apply clears the entry of each camera that it restarted.
7. **L-1.** The create clears the memory after the carry, not before. It clears only the entries that it saw before
   its start (the same object). `flagged.append` comes before the carry.
8. **A failed start.** The teardown of a failed start keeps a group whose close raised in `camera_groups`.
9. **The entry form.** Each entry that skellycam writes has `camera_id`, `stage`, `reason` and `code`, because the UI
   shows `stage` and `reason`.
10. **Q1601 (decision of the user, 2026-12-15).** FreeMoCap dropped its check cycle. skellycam keeps the close memory
    (items 2 to 5), the cut (`cut_camera_ids()`), items 6 to 8 and `wedged_camera_ids()`, which FreeMoCap still uses.
    skellycam drops each call that only the check cycle used: `reopen_configs()`, `close_failed` and its 409,
    `remember_left_out()` with the stage `check` and the list `LEFT_OUT_REASONS`, the two check codes of FreeMoCap,
    the `after_run` result of certify and the check `<label>:release-gap`.

## Reason

- A failure during the close (a removed device, a hang in the restore) reached the status after the old copy, so a
  reopen with `carry=True` opened a camera that had just failed.
- Lines that "must not raise" cannot be guarded by a test; a moved line makes a raise keep the memory, the safe way.
- Two processes must never open one camera.
- The UI calls `failure.reason.replace`; an entry with no `reason` throws.
- Item 10: FreeMoCap dropped the check cycle, so no host calls the dropped parts. The kept parts serve the reopen of
  the UI (`carry_failures`), a tick and the auto-apply, and `wedged_camera_ids()` serves FreeMoCap.

## Alternatives rejected

- Keep `cgm:263` to `cgm:267` free of a raise with a guard test: the guard reads source lines and breaks on each edit.
- Count each memory entry as a wedge: a camera that another program held at a Connect would then block each Run.
- Carry only blocking entries at a reopen: 11.3 carries each failed camera, and the check keeps a camera that failed
  before it closed.
