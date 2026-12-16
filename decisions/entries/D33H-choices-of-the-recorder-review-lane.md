# D33H — Choices of the recorder review lane

**Status:** proposed, 2026-12-15 (agent, lane "recorder" of the review fixes; finding 6 of the code quality review).

## Decision

The lane removes the repeated reads and the parallel lists of the take recorder. Behaviour, files and the stop
response stay the same.

1. **Two sidecar reads, not four, for each camera in `Take.finish`.** `_complete` reads the CSV strictly one time
   and gives the read to `complete_pair` (keyword `csv`; None when the CSV has no usable header).
   `complete_pair` does not read again. The strict read after the completion stays (user, CR9): the completion
   can write the CSV. `stop_response_fields` takes the rows of that read, one item for each camera, or None for
   a CSV that could not be read; a None makes each statistic NaN, as a failed read did before. The rows go to
   the statistics before `_stored_px` runs, so a fault of `_stored_px` keeps the statistics, as before.
2. **One record for each camera of a take.** `TakeCameraFiles(camera, position, key, label, video, timing)`
   replaces the parallel lists of `Take` and the zips of `folder_files`. `video` and `timing` are paths
   relative to the take folder. `Take.keys` stays as a property. The `camera` field has no `TakeCamera`
   annotation, and `Take.__init__` gets no new annotations: beartype checks the fields of a dataclass, and
   FreeMoCap builds `Take(None, ...)` with `SimpleNamespace` cameras.
3. **One stop marker in the queue of `CameraTakeWriter`.** `_Stop(frame_count)` replaces the int marker of
   `end` and the `_ABANDON` object; `frame_count` None is `abandon`. One `_stop` does the put, the join and the
   abandon on a stall for `end` and `abandon`; each keeps its own `RuntimeError` guard and text. The writer
   thread has one finish path. A missing row stays `None` in the queue.
4. **One error mask.** The writer uses `ERROR_FLAGS` of the ring layout. `specs/recorder.md` 4.4 names the two
   constants that the module imports.
5. **Two JPEG marker walkers stay.** `parse_sof` gets a one-line comment that tells why it is not the walk of
   the capture check.
6. **The fixed state of the writer is set in `__init__`.** `start` sets only what needs its arguments or the
   open files.

## Reason

1. The read in `_complete` and the read in `complete_pair` read the same file with no write between them. The
   last read gave the statistics the rows that `finish` had already read. Each read of a long take parses the
   whole CSV.
2. The parallel lists were zipped up to five wide and searched with a linear `_position`. FreeMoCap passes
   `folder=None`, so the record holds relative paths, which are also the manifest values.
3. The two markers had the same writer path, and `_finish(None)` already meant "abandon".
4. The literal `0x0F` was a copy of `ERROR_FLAGS`. The module already imported `NO_SAMPLE_NS` from the ring
   package.
5. A shared walker must live in one layer. Either the recorder imports the capture check of the ring package, or
   the capture check imports the recorder (the layering that finding 5 of the review removes), or a new module
   holds about 10 lines. The line count does not go down (CR4: fewer lines and fewer concepts win). The two
   walkers also stop at different points. Each product caller of `parse_sof` parses only frames that passed the
   capture check, or MKV blocks.
6. A reader then sees the state of the writer in one place.

## Evidence

- Walk cost, one 1080p JPEG, best of 7 x 20,000 calls, one machine, measured while other lanes ran tests:
  today's walk 1.870 µs, a generator walker 1.995 µs, today's walk with the SOF offset 1.820 µs. The script was a
  design probe outside the repository and is not kept; these numbers decide nothing: the choice of item 5 rests
  on the layering.

## Alternatives rejected

- `check_jpeg` gives the SOF layout to the writer (the review): it moves the SOF parse onto the camera loop thread,
  changes a return value that about 20 test sites use, and makes the ring package import the recorder.
- A `CameraOutcome` record for each camera in `finish`: the read after the completion stays, so the locals of one
  loop pass need no type.
- `Frame`, `Missing`, `End` and `Abandon` queue classes: `RecorderFrame`, `None` and `_Stop` tell the three cases
  apart.
