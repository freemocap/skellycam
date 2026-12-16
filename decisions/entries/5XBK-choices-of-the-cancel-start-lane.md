# 5XBK — Choices of the cancel-start lane: the teardown of a cancelled start, and a second close of one group

**Status:** absorbed into [`specs/camera-requests.md#24a-the-fall-back-in-the-code`](../../specs/camera-requests.md#24a-the-fall-back-in-the-code), [`specs/recorder.md#91-the-end-of-the-server-process`](../../specs/recorder.md#91-the-end-of-the-server-process), 2026-12-16 (commit to dom/review-fixes; was accepted, 2026-12-16 (user, CR37); was proposed, 2026-12-16 (lane `cancel-start`, CR22 of the user)).

## Decision

1. `CameraGroupManager._create_and_start` catches `(Exception, asyncio.CancelledError)`, so a request that is
   cancelled while its new group starts runs the teardown of a failed start. Then the original error, or the cancel,
   goes on to the caller.
2. The teardown close runs as its own task. The request awaits it through `asyncio.shield`, so a second cancel does
   not cut it. The manager holds each such task in `_teardowns` until it ends, as `GroupTake` holds its shielded tasks.
3. A done callback removes the group and its framerate subscription only when the close ended with no error. Until
   then the group stays listed: its cameras stay held, and an apply gets the 409 of a close that runs or failed. A
   close that raised, or that was cancelled, keeps the group listed with `request_runs` set
   ([ADR-GN2W](GN2W-choices-of-the-memory-of-failed-cameras.md) item 8). The callback logs that close error once.
4. `CameraGroup._take_diagnostics` treats a closed queue (`ValueError`) as an empty queue. A closed queue holds no
   more messages. Thus the second of two closes of one group does not raise.

## Reason

- At the server end, uvicorn cancels each request after its limit and starts the lifespan close at once. The
  `@app.middleware("http")` of both apps is a `BaseHTTPMiddleware`: anyio sends the cancel again until the endpoint
  task ends. So the request ends while its teardown close still runs, and the lifespan close of the same group runs at
  the same time. Without the shield, the `finally` of `CameraGroup.close` would close the rings and stop the watch
  while the close thread still joins the processes.
- No other path cancels this call now: no disconnect watch (the endpoint read its body), no timeout around an apply
  in skellycam or FreeMoCap, certify ends processes, and FreeMoCap shields its apply. A library caller with a timeout
  could cancel it, and `create_or_update_camera_group` is public.
- A cancel in the start loop leaves no watch thread, so the end of `CameraGroup.close` has no await. The close that
  ends second then read a queue that the first close had closed, and raised. When the lifespan close was second,
  `close_all_camera_groups` named each camera as not closed; FreeMoCap makes that a fatal exit. When the teardown was
  second, it logged a false close error. The life lock of the group already orders the joins, so only the read failed.
- `except BaseException` would also catch `GeneratorExit` (a coroutine that closes must not await) and
  `KeyboardInterrupt`. The two named classes are enough.

## Consequences

- A cancelled start ends with no group, no worker and no ring left, also when no close follows.
- A cancel during the teardown of a normal failed start (an error, not a cancel) no longer cuts its close.
- A second close of one group that runs after the first ended now succeeds. The test of two overlapping closes of
  all groups (`test_requests_at_shutdown.py`) checks this now.
- At the end of the event loop, `asyncio.run` cancels the teardown task. The joins still end in their thread, and
  the group stays listed; the process ends.
- Exists before this lane, no change: a start loop whose `worker.start()` never returns holds the life lock, so the
  teardown close, and also a close of all groups, wait for it without a limit.
- A cancel inside `CameraGroup.apply` (a change of a running group) can leave a camera in `configs` with no new
  process or ring. Its flags are clear and a close follows each real cancel. It is outside CR22.

## Evidence

- Before the fix, T-CAP-341 (a) failed in both worker modes: the group stayed listed, its two workers ran, and the
  next apply got 409 "Another change of the cameras runs now". T-CAP-341 (c) failed in the order where the lifespan
  close ends second. The mutants of the lane show that each changed line has a test that fails without it.

## Alternatives rejected

- Only a wider `except`, with no task and no shield: the real server cuts that close at once (see Reason).
- A second close of one group that waits for the first: it changes the order of `CameraGroup.close`, and the one
  failing read has a one-line fix.
- No code change and a sentence in the spec: the user chose the fix (CR22).
