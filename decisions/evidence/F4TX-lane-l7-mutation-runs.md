# F4TX — Evidence of lane L7

The evidence of [ADR-F4TX](../entries/F4TX-lane-l7-shorter-fake-waits-of-the-capture-tests.md): the code facts for
the 2 s take of T-CAP-110, and the mutation runs.

## T-CAP-110: the end of the take does not depend on the take length

Code facts at 1b52275b8, for item 3:

- `CameraTakeResult` (`camera_writer.py`) has only scalar fields. The files message of U12, the reason for the
  10 s take, is gone since step 5a.
- `MkvFile` (`mkv.py`) opens the file with `buffering=0` and muxes with `flush_packets=1` and
  `cluster_size_limit=1`. The sidecar opens with `buffering=0` (`CameraTakeWriter`). Each block and each row is
  with the OS before the next one. An `os._exit` loses no block, for each take length.
- `complete_pair` (`completion.py`) keeps `min(rows, blocks)` and adds `missing` rows to `frame_count`.
- `_end_take` and `_collect_results` (`camera_group.py`) get the frame count from the counters, and the reason
  "hang" from `info["hung"]` after `GIVE_UP_AFTER_EXIT_S`.
- Only `armed_row > 0` and `last >= armed_row` need rows. At 2 s and 30 fps, `armed_row` is about 60.

## Mutation runs

The mutation runs used the test files of 9c612df5c (82c71b883 before the rebase), on Windows with the pytest of
`uv.lock`. Each mutant ran alone under the exclusive test lock of the machine, on the changed tests only. The
mutants were in the working tree only, and were not committed. These mutants fail their tests:

- `hard_end` returns before `os._exit(1)`: T-CAP-82 and T-CAP-110 fail.
- `time.sleep(2.5)` in `hard_end`: the T-CAP-40 `pace` test fails (bound 3.5 s; the old bound was 7 s).
- The periodic control read on the loop thread: T-CAP-82 fails.
- `starting` in `GATE_STATES`: T-CAP-40 fails.
- `time.sleep(0.3)` in `_fail`: T-CAP-80 fails. `FIRST_FRAME_TIMEOUT_S = 4.0`: T-CAP-80 fails.
- The dead reason "hang" changed, or no `missing` rows from `complete_pair`: T-CAP-110 fails.
- The watch on in a close (no `closing` check): F9 fails.
- One changed byte of the payload of `OpenCVSource.read_frame`: `test_capture_reads.py` fails.

These mutants pass T-CAP-110, with the 2 s take and with the old test (10 s take, 5 s hang) of 1b52275b8:
`mkv.py` without `cluster_size_limit`, and `mkv.py` without `flush_packets`. The reading of the lane, not
verified: the Matroska muxer starts a cluster at each keyframe over 4 KB, and each MJPEG frame of the fake is such
a keyframe. Without `flush_packets`, the buffer of the writer loses only the last frame or so, and
`last >= armed_row` allows a loss after the arm (Q671).
