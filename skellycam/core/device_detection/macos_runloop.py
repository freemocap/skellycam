"""Drain pending macOS main CFRunLoop events so AVFoundation sees hotplugged cameras.

On macOS, AVFoundation and CoreMediaIO deliver USB camera connect/disconnect
updates through the main thread's CFRunLoop. A headless Uvicorn/asyncio server
runs its own event loop on the main thread and never pumps CFRunLoopGetMain(),
so AVFoundation's process-wide device list stays frozen at whatever cameras were
present on first query. Draining the default run-loop mode in bounded non-blocking
passes on the main thread lets both cv2_enumerate_cameras and openpnp-capture
observe newly connected or disconnected cameras without restarting the server.
"""
import ctypes
import ctypes.util
import logging
import sys
import threading
from typing import Any

logger = logging.getLogger(__name__)

_CF_RUN_LOOP_RUN_HANDLED_SOURCE = 4
_core_foundation: tuple[Any, ctypes.c_void_p] | None = None
_core_foundation_failed = False


def _load_core_foundation() -> tuple[Any, ctypes.c_void_p] | None:
    global _core_foundation, _core_foundation_failed
    if _core_foundation is not None:
        return _core_foundation
    if _core_foundation_failed:
        return None
    try:
        lib_path = ctypes.util.find_library("CoreFoundation")
        if not lib_path:
            raise OSError("CoreFoundation library not found")
        cf = ctypes.CDLL(lib_path)
        cf.CFRunLoopRunInMode.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_bool]
        cf.CFRunLoopRunInMode.restype = ctypes.c_int32
        default_mode = ctypes.c_void_p.in_dll(cf, "kCFRunLoopDefaultMode")
        _core_foundation = (cf, default_mode)
        return _core_foundation
    except Exception as error:
        _core_foundation_failed = True
        logger.debug(f"Could not load CoreFoundation for macOS run loop drain: {type(error).__name__} - {error}")
        return None


def drain_macos_main_run_loop(max_iterations: int = 64) -> int:
    """Drain ready sources on the macOS main CFRunLoop without blocking.

    Returns the number of run-loop sources handled. Always a no-op off macOS or
    when called from a worker thread (CFRunLoopRunInMode operates on the calling
    thread's run loop, so calling it off the main thread would not drain
    CFRunLoopGetMain()).
    """
    if sys.platform != "darwin":
        return 0
    if threading.current_thread() is not threading.main_thread():
        return 0
    loaded = _load_core_foundation()
    if loaded is None:
        return 0
    cf, default_mode = loaded
    handled = 0
    try:
        for _ in range(max_iterations):
            result = cf.CFRunLoopRunInMode(default_mode, 0.0, True)
            if result != _CF_RUN_LOOP_RUN_HANDLED_SOURCE:
                break
            handled += 1
    except Exception as error:
        logger.debug(f"Error draining macOS main CFRunLoop: {type(error).__name__} - {error}")
    return handled
