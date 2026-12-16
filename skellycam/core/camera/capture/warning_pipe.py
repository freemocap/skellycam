"""The limit of the libjpeg warnings of a camera process (ring 8.9; ADR-PR43), and its Windows form
(specs/windows-capture.md, section 5.6; D42, U17).

Linux and macOS: `limit_libjpeg_warnings` sends descriptor 2 of the camera process to a pipe, and a thread of
that process forwards the lines. On Windows, the OpenCV wheel has its own C runtime. That runtime takes its
descriptor 2 from the standard error handle of the process when OpenCV loads, and a later redirect does not
reach it (ADR-E817 item 7).
`multiprocessing` gives no handle to a child on Windows. Thus the main process makes a named pipe and
puts its name in the environment of the child. The child sets the pipe as its standard error handle
before OpenCV loads (`attach_stderr_pipe`, called by `skellycam/__init__.py`). One thread of the main
process for each camera process reads the pipe and logs each different line one time per minute at
most, with a count (ring 8.9).

`skellycam/__init__.py` imports this module before any module loads OpenCV. Thus it imports only the standard
library at its top.
"""
import contextlib
import itertools
import logging
import os
import sys
import threading
import time

logger = logging.getLogger(__name__)

ENV_NAME = "SKELLYCAM_STDERR_PIPE"
STD_ERROR_HANDLE = -12
ERROR_PIPE_CONNECTED = 535
WARNING_INTERVAL_S = 60.0  # 8.9: one log line per different line per minute at most
_names = itertools.count()


@contextlib.contextmanager
def child_stderr_pipe(label: str):
    """Main process, Windows: the processes started in this block get a pipe as their standard error."""
    import _winapi

    name = rf"\\.\pipe\skellycam-stderr-{os.getpid()}-{next(_names)}"
    handle = _winapi.CreateNamedPipe(name, _winapi.PIPE_ACCESS_INBOUND, _winapi.PIPE_WAIT, 1, 0, 65536, 0,
                                     _winapi.NULL)
    os.environ[ENV_NAME] = name
    try:
        yield
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    finally:
        os.environ.pop(ENV_NAME, None)
    threading.Thread(target=_relay, args=(handle,), name=f"libjpeg warnings {label}", daemon=True).start()


def _relay(handle: int) -> None:
    import _winapi
    import msvcrt

    try:
        _winapi.ConnectNamedPipe(handle, False)
    except OSError as error:
        if error.winerror != ERROR_PIPE_CONNECTED:  # the child connected first: that is normal
            _winapi.CloseHandle(handle)
            return
    _forward_lines(msvcrt.open_osfhandle(handle, os.O_RDONLY))  # the rule of ring 8.9


def attach_stderr_pipe() -> None:
    """Child process, Windows: before OpenCV loads, make the pipe of the main process the standard error."""
    name = os.environ.pop(ENV_NAME, None)
    if not name or sys.platform != "win32":
        return
    import _winapi
    import ctypes

    try:
        handle = _winapi.CreateFile(name, _winapi.GENERIC_WRITE, 0, _winapi.NULL, _winapi.OPEN_EXISTING, 0,
                                    _winapi.NULL)
    except OSError:
        return
    ctypes.windll.kernel32.SetStdHandle(STD_ERROR_HANDLE, handle)


_libjpeg_lock = threading.Lock()
_libjpeg_limited = False


def limit_libjpeg_warnings() -> None:
    """Limit the libjpeg warnings on descriptor 2 (8.9). The camera process calls it at start.

    The log level of OpenCV 5.1.0 does not control these lines. Thus descriptor 2 goes to a pipe,
    and a thread forwards each different line to the log one time per minute at most, as
    `<line> (count <n>)`. `sys.stderr` stays on the old descriptor 2, so that the output of
    Python is not limited. A second call does nothing.

    Windows: no redirect here. The OpenCV wheel has its own C runtime with its own copy of the
    descriptor 2 handle. A redirect would close that handle, and libjpeg would then write to a
    closed handle, which the OS can give again to another object (ADR-E817). Instead, the main
    process gives the camera process a pipe as its standard error before OpenCV loads, and limits
    the lines (`child_stderr_pipe` and `attach_stderr_pipe`, D42).
    """
    global _libjpeg_limited
    with _libjpeg_lock:
        if _libjpeg_limited:
            return
        _libjpeg_limited = True
        if sys.platform == "win32":
            logger.debug("libjpeg warnings: on Windows, the main process limits them (warning_pipe, D42)")
            return
        sys.stderr.flush()
        old_stderr = os.dup(2)
        read_fd, write_fd = os.pipe()
        os.dup2(write_fd, 2)
        os.close(write_fd)
        sys.stderr = open(old_stderr, "w", buffering=1, errors="backslashreplace")
        threading.Thread(target=_forward_lines, args=(read_fd,), name="libjpeg warnings", daemon=True).start()


def _forward_lines(read_fd: int) -> None:
    """Block on the pipe (8.10). Log a line at its first time, then one time per minute at most."""
    last_logged: dict[str, float] = {}
    counts: dict[str, int] = {}
    with open(read_fd, encoding="utf-8", errors="replace") as pipe:  # UTF-8 on each OS (ADR-PDD3 W7)
        for line in pipe:
            line = line.rstrip()
            if not line:
                continue
            counts[line] = counts.get(line, 0) + 1
            now = time.monotonic()
            if now - last_logged.get(line, -WARNING_INTERVAL_S) >= WARNING_INTERVAL_S:
                logger.warning(f"{line} (count {counts[line]})")
                last_logged[line] = now
                counts[line] = 0
