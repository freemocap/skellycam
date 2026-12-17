"""The kill, the wait and the collect of the child processes of a certify run (specs/certify.md 2.1.1, 9.3).

Each caller uses `processes.<name>`, so that one patch of a test reaches each caller."""

import contextlib
import time

import psutil

EXIT_LIMIT_S = 5.0
REAP_LIMIT_S = 1.0  # 2.1.1: an ended child gets this long to give its exit code


def kill_tree(pid: int) -> None:
    """Kill a process and each of its children (C 2.4, C 2.5)."""
    try:
        parent = psutil.Process(pid)
        processes = parent.children(recursive=True) + [parent]
    except psutil.NoSuchProcess:
        return
    _kill(processes)


def _kill(processes) -> None:
    for process in processes:
        with contextlib.suppress(psutil.NoSuchProcess):
            process.kill()
    psutil.wait_procs(processes, timeout=5)


def _sentinels(objects, timeout) -> list:
    """`multiprocessing.connection.wait`. Windows: a console Ctrl-C with a handler in the caller ends a wait of the
    main thread with `InterruptedError` (9.3.1): that wait then gives nothing, and the caller looks again."""
    from multiprocessing.connection import wait
    try:
        return wait(objects, timeout)
    except InterruptedError:
        return []


def _reap(process) -> None:
    """2.1.1: collect a child whose sentinel shows its end: else a zombie stays on Linux and macOS. The sentinel can
    show the end a moment before the exit code is there, so ask again, at most `REAP_LIMIT_S`. `exitcode` never blocks;
    `join` with a timeout above 0 waits with no limit there. A child that `kill_tree` collected has no pid any more."""
    deadline = time.monotonic() + REAP_LIMIT_S
    while process.exitcode is None and psutil.pid_exists(process.pid) and time.monotonic() < deadline:
        time.sleep(0.01)
