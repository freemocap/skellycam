import multiprocessing

# unix-capture.md 4.12 [ADR-HQE5]: the program entry point sets "spawn" as its first action, before any multiprocessing
# object exists, on each system (no change where spawn is the default). A forked camera process can deadlock at its
# start; the start of a camera process refuses "fork". A spawned child imports this module again as `__mp_main__`,
# with the method already set.
if multiprocessing.get_start_method(allow_none=True) != "spawn":
    multiprocessing.set_start_method("spawn", force=True)

from skellycam.utilities.utf8_console import utf8_console  # noqa: E402

utf8_console()  # first: before an import configures the logging

import asyncio  # noqa: E402
import logging  # noqa: E402
import multiprocessing  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from typing import Callable  # noqa: E402

logger = logging.getLogger(__name__)

# recorder.md 9.1 item 5 [ADR-9V4Y]: the shutdown of uvicorn waits at most this long for open connections. It starts at
# the first signal; a take start or stop is shielded (item 3), and the lifespan close runs after it.
SHUTDOWN_CONNECTION_LIMIT_S = 5

SECOND_CTRL_C_AFTER_S = 1.0  # recorder.md 9.1 item 9: a Ctrl-C sooner after the first one is the same key press
FORCED_EXIT_AFTER_S = 5.0  # 9.1 item 9 (Q977): the process still runs this long after the abort: os._exit(1)
_CTRL_C_SIGNALS = tuple(sig for sig in (signal.SIGINT, getattr(signal, "SIGBREAK", None)) if sig is not None)


def _forced_exit_after(abort: threading.Event, seconds: float) -> None:
    """9.1 item 9 (Q977): after the abort, a thread that still holds the process `seconds` later ends it."""
    abort.wait()
    time.sleep(seconds)
    logger.error(f"The exit still waits {seconds:g} s after the second Ctrl-C; running threads: "
                 f"{[thread.name for thread in threading.enumerate()]}; forced exit")
    os._exit(1)


def _install_forced_exit() -> Callable[[], None]:
    """The thread starts here, not in the signal handler: a handler that starts a thread can block on a lock of
    `threading` that the main thread holds. The handler only sets the event."""
    abort = threading.Event()
    threading.Thread(target=_forced_exit_after, args=(abort, FORCED_EXIT_AFTER_S), name="ForcedExitAfterAbort",
                     daemon=True).start()
    return abort.set


def abort_on_a_second_ctrl_c(server: object, kill_flag: object, *, clock: Callable[[], float] = time.monotonic,
                             forced_exit: Callable[[], None] | None = None) -> Callable[[int, object], None]:
    """recorder.md 9.1 item 9 (Q934): the signal handler of uvicorn for the server. Only Ctrl-C and Ctrl-Break are
    presses. The first press goes to uvicorn, unless uvicorn already ends (a SIGTERM came first). A press less than
    SECOND_CTRL_C_AFTER_S after the last press is the same key press and is dropped. One later is the abort:
    uvicorn stops its waits (`force_exit`), the kill flag ends each camera process, and the forced exit is set off."""
    handle_exit = server.handle_exit
    forced_exit = forced_exit or _install_forced_exit()
    last: list[float] = []  # the time of the last press

    def handler(signum: int, frame: object) -> None:
        if signum not in _CTRL_C_SIGNALS:
            handle_exit(signum, frame)
            return
        now = clock()
        if not last:
            last.append(now)
            if not server.should_exit:  # after a SIGTERM uvicorn would take this press as `force_exit`
                handle_exit(signum, frame)
            return
        since, last[0] = now - last[0], now
        if since < SECOND_CTRL_C_AFTER_S or server.force_exit:
            return
        handle_exit(signum, frame)
        server.force_exit = True
        kill_flag.value = True
        forced_exit()

    return handler


async def main() -> None:
    import sys
    import uvicorn
    from skellycam.api.server_constants import HOSTNAME, PORT
    from skellycam.app import create_fastapi_app
    from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
    from skellycam.core.ipc.process_management.managed_worker import WorkerMode

    # Suppress benign ConnectionResetError from Windows ProactorEventLoop.
    # When browsers close range-request connections early (normal for <video> streaming),
    # the proactor tries to shutdown an already-closed socket and raises ConnectionResetError.
    # These are harmless — the requests complete successfully (HTTP 206).
    if sys.platform == "win32":
        loop = asyncio.get_event_loop()
        _default_handler = loop.get_exception_handler()

        def _suppress_connection_reset(loop: asyncio.AbstractEventLoop, context: dict) -> None:
            exception = context.get("exception")
            if isinstance(exception, ConnectionResetError):
                logger.debug(f"Suppressed a connection reset: {context.get('message')}")  # recorder.md 9.1 item 2
                return
            if _default_handler is not None:
                _default_handler(loop, context)
            else:
                loop.default_exception_handler(context)

        loop.set_exception_handler(_suppress_connection_reset)

    global_kill_flag = multiprocessing.Value("b", False, lock=False)  # no lock: main-process writers only (unix 4.10)
    worker_registry = WorkerRegistry(
        global_kill_flag=global_kill_flag,
        worker_mode=WorkerMode.PROCESS,
    )
    worker_registry.start_heartbeat()

    server: uvicorn.Server | None = None

    def handle_signal(signum: int, frame: object) -> None:
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        global_kill_flag.value = True
        if server:
            server.should_exit = True

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGBREAK"):  # uvicorn raises it again after serve(): no exit before shutdown_all (9.1)
        signal.signal(signal.SIGBREAK, handle_signal)

    try:
        app = create_fastapi_app(
            global_kill_flag=global_kill_flag,
            worker_registry=worker_registry,
        )

        config = uvicorn.Config(
            app=app,
            host=HOSTNAME,
            port=PORT,
            log_level="warning",
            reload=False,
            # A JPEG does not compress: deflate cost 12.7 ms of the event loop for each 1080p frame (ADR-HDC9)
            ws_per_message_deflate=False,
            timeout_graceful_shutdown=SHUTDOWN_CONNECTION_LIMIT_S,
        )
        server = uvicorn.Server(config)
        server.handle_exit = abort_on_a_second_ctrl_c(server, global_kill_flag)  # recorder.md 9.1 item 9

        logger.info(f"Starting server on {HOSTNAME}:{PORT}")
        await server.serve()

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise
    finally:
        global_kill_flag.value = True  # serve() has returned: its connections, tasks and lifespan end are done
        worker_registry.shutdown_all()  # it waits for each worker (kill flag, then terminate, then kill)
        logger.success("Done! Thank you for using SkellyCam 💀📸✨")


def entry_point() -> None:
    """Sync entry point for the `skellycam` console script."""
    from skellylogs import configure_logging, get_websocket_log_queue

    from skellycam import LOG_LEVEL
    from skellycam.system.default_paths import get_log_file_path

    # the app calls logger.api / logger.success, which exist only after this (a host such as freemocap
    # configures logging itself; the standalone server must do it here)
    configure_logging(level=LOG_LEVEL, log_file_path=get_log_file_path())
    # recorder.md 9.1 item 1: only an open websocket reads this queue; no exit waits for its feeder thread
    get_websocket_log_queue().cancel_join_thread()

    multiprocessing.freeze_support()
    if sys.argv[1:2] == ["certify"]:  # specs/certify.md 21.1: only this first argument; each other call starts the server
        from skellycam.core.certify.command import main as certify_main
        sys.exit(certify_main(sys.argv[2:]))
    try:
        asyncio.run(main())
    except Exception as e:
        logger.exception(f"Unhandled exception: {e}")
        os._exit(1)
    print("Done!")
    os._exit(0)


if __name__ == "__main__":
    entry_point()
