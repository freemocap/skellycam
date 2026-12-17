import atexit
import logging
import multiprocessing
import multiprocessing.queues
import signal
import threading
import time
from typing import Callable

from skellycam.core.ipc.process_management.managed_worker import (
    SharedValue,
    ManagedWorker,
    ManagedProcess,
    ManagedThread,
    WorkerMode,
)

logger = logging.getLogger(__name__)


class WorkerRegistry:
    """
    Tracks all ManagedWorker instances (processes or threads), owns the
    parent heartbeat, and ensures clean shutdown.

    The worker_mode flag controls whether create_worker spawns OS processes
    (WorkerMode.PROCESS) or in-process threads (WorkerMode.THREAD).
    """

    def __init__(
        self,
        *,
        global_kill_flag: SharedValue,
        worker_mode: WorkerMode,
    ) -> None:
        self._global_kill_flag = global_kill_flag
        self._worker_mode = worker_mode
        # No lock: the heartbeat thread is its one writer, and each camera reads it at each loop pass; a camera
        # killed inside a locked read kept the lock, and the heartbeat stopped for each camera (unix 4.10).
        self._heartbeat_timestamp = multiprocessing.Value("d", time.perf_counter(), lock=False)
        self._workers: list[ManagedWorker] = []
        self._heartbeat_thread: threading.Thread | None = None
        self._monitor_thread: threading.Thread | None = None
        self._heartbeat_stop = threading.Event()
        self._shutdown_done = False
        atexit.register(self._atexit_cleanup)

    @property
    def worker_mode(self) -> WorkerMode:
        return self._worker_mode

    @property
    def heartbeat_timestamp(self) -> SharedValue:
        """The shared heartbeat value. Pass to CameraGroupIPC so children can monitor parent liveness."""
        return self._heartbeat_timestamp

    def start_heartbeat(self) -> None:
        """Start the heartbeat writer and child monitor threads. Call once after construction."""
        if self._monitor_thread is not None:
            raise RuntimeError("Heartbeat already started")
        self._heartbeat_stop.clear()
        self._start_heartbeat_writer()

        self._monitor_thread = threading.Thread(
            target=self._child_monitor_loop,
            name="WorkerRegistry-ChildMonitor",
            daemon=True,
        )
        self._monitor_thread.start()
        logger.debug("Child monitor thread started")

    def _start_heartbeat_writer(self) -> None:
        """The heartbeat writer runs from the first worker on: a camera process ends 10 s after the last beat
        (HEARTBEAT_TIMEOUT_SECONDS), also in a program that does not call start_heartbeat."""
        if self._heartbeat_thread is not None or self._heartbeat_stop.is_set():
            return
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            name="WorkerRegistry-Heartbeat",
            daemon=True,
        )
        self._heartbeat_thread.start()
        logger.debug("Heartbeat thread started")

    def _heartbeat_loop(self) -> None:
        while not self._heartbeat_stop.is_set():
            self._heartbeat_timestamp.value = time.perf_counter()
            self._heartbeat_stop.wait(timeout=1.0)

    def _child_monitor_loop(self) -> None:
        """Stop failed worker owners; reserve parent shutdown for the application kill flag."""
        while not self._heartbeat_stop.is_set():
            for worker in self._workers:
                if (worker.pid is not None
                        and not worker.is_alive()
                        and worker.exitcode not in (None, 0)
                        and not worker.intentionally_terminated):
                    logger.error(
                        f"Worker {worker.name} (PID: {worker.pid}) died with "
                        f"exit code {worker.exitcode} — stopping its owner"
                    )
                    worker.record_failure()
                    worker.signal_owner_shutdown()
                    siblings = [item for item in self._workers if item.shares_owner(worker)]
                    for sibling in siblings:
                        sibling.mark_stopping()
                    for sibling in siblings:
                        if sibling.is_alive():
                            sibling.terminate_gracefully()
            # Any actor sharing the flag — including a main-process asyncio task
            # such as the websocket relay — can request whole-app shutdown by
            # setting it. No worker exits in that case, so the worker-death scan
            # above won't catch it; the flag value itself is the trigger.
            if self._global_kill_flag.value:
                for worker in self._workers:
                    worker.wait_for_recording_save()
                logger.info('Application shutdown requested; notifying the registered signal handler')
                # On Windows, os.kill(pid, SIGTERM) terminates the process without
                # running Python's handler or application cleanup.
                signal.raise_signal(signal.SIGTERM)
                return
            self._heartbeat_stop.wait(timeout=1.0)

    def _stop_threads(self) -> None:
        self._heartbeat_stop.set()
        if self._heartbeat_thread is not None:
            self._heartbeat_thread.join(timeout=2.0)
            self._heartbeat_thread = None
        if self._monitor_thread is not None:
            self._monitor_thread.join(timeout=2.0)
            self._monitor_thread = None

    @property
    def workers(self) -> list[ManagedWorker]:
        return list(self._workers)

    @property
    def alive_workers(self) -> list[ManagedWorker]:
        return [w for w in self._workers if w.is_alive()]

    def create_worker(
        self,
        *,
        shutdown_flag: SharedValue,
        worker_mode: WorkerMode,
        target: Callable[..., None],
        name: str,
        log_queue: multiprocessing.queues.Queue | None = None,
        daemon: bool = True,
        kwargs: dict | None = None,
    ) -> ManagedWorker:
        """Create a ManagedWorker (process or thread based on worker_mode), register it, and return it."""
        if worker_mode == WorkerMode.PROCESS:
            worker: ManagedWorker = ManagedProcess(
                target=target,
                name=name,
                shutdown_flag=shutdown_flag,
                log_queue=log_queue,
                daemon=daemon,
                kwargs=kwargs,
            )
        elif worker_mode == WorkerMode.THREAD:
            worker = ManagedThread(
                target=target,
                name=name,
                shutdown_flag=shutdown_flag,
                log_queue=log_queue,
                daemon=daemon,
                kwargs=kwargs,
            )
        else:
            raise ValueError(f"Unknown worker mode: {worker_mode}")
        self._start_heartbeat_writer()
        self._workers.append(worker)
        return worker

    def shutdown_all(
        self,
        kill_flag_timeout: float = 3.0,
        sigterm_timeout: float = 3.0,
    ) -> None:
        """Shut down all registered workers with escalating force. Safe to call multiple times."""
        if self._shutdown_done:
            return
        self._shutdown_done = True

        self._stop_threads()

        alive = self.alive_workers
        if not alive:
            self._reap_all()
            return

        logger.info(f"WorkerRegistry: shutting down {len(alive)} alive worker(s)")

        # Set the global kill flag only here during whole-app shutdown.
        self._global_kill_flag.value = True
        for worker in alive:
            worker.mark_stopping()
            worker.signal_owner_shutdown()
        for worker in alive:
            worker.wait_for_recording_save()
            worker.join(timeout=kill_flag_timeout)

        still_alive = [w for w in alive if w.is_alive()]
        if still_alive:
            logger.warning(
                f"WorkerRegistry: {len(still_alive)} worker(s) didn't stop via kill flag, "
                f"sending terminate"
            )
            for worker in still_alive:
                worker.terminate()
            for worker in still_alive:
                worker.join(timeout=sigterm_timeout)

        still_alive = [w for w in alive if w.is_alive()]
        if still_alive:
            logger.error(
                f"WorkerRegistry: {len(still_alive)} worker(s) didn't respond to terminate, "
                f"sending kill"
            )
            for worker in still_alive:
                worker.kill()
            for worker in still_alive:
                worker.join(timeout=2.0)

        zombies = [w for w in alive if w.is_alive()]
        if zombies:
            raise RuntimeError(
                f"WorkerRegistry: {len(zombies)} worker(s) could not be killed: "
                f"{[f'{w.name}(PID:{w.pid})' for w in zombies]}"
            )

        self._reap_all()
        logger.info("WorkerRegistry: all workers shut down")

    def remove_dead(self) -> list[ManagedWorker]:
        """Remove and reap dead workers from the registry."""
        dead = [w for w in self._workers if not w.is_alive()]
        for w in dead:
            w._reap()
            self._workers.remove(w)
        return dead

    def _reap_all(self) -> None:
        """Join all workers to collect exit status. All must already be dead."""
        unreapable: list[ManagedWorker] = []
        for worker in self._workers:
            worker.join(timeout=1.0)
            if worker.is_alive():
                unreapable.append(worker)
        self._workers.clear()
        if unreapable:
            raise RuntimeError(
                f"_reap_all called but {len(unreapable)} worker(s) are still alive: "
                f"{[f'{w.name}(PID:{w.pid})' for w in unreapable]}"
            )

    def _atexit_cleanup(self) -> None:
        if self._shutdown_done:
            return
        alive = self.alive_workers
        if alive:
            logger.warning(
                f"WorkerRegistry atexit: {len(alive)} worker(s) still alive, forcing shutdown"
            )
            self._global_kill_flag.value = True
            self.shutdown_all(kill_flag_timeout=1.0, sigterm_timeout=1.0)
