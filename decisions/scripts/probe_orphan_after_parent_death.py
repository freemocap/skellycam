# script-purpose: local-study (what the caller can find of a grandchild after the death of its spawn child)
"""ADR-5PZ6 evidence: a spawn child starts a spawn grandchild and then crashes. The caller looks for the grandchild
by its parent pid, and times one scan of the process table. No camera, no file.

Run: uv run python decisions/scripts/probe_orphan_after_parent_death.py
"""
import multiprocessing as mp
import os
import sys
import time

import psutil


def grand():
    time.sleep(30)


def child():
    mp.get_context("spawn").Process(target=grand).start()
    time.sleep(0.5)  # a grandchild in its spawn start needs its parent: it dies when the parent dies first
    os._exit(7)  # a crash: no join


if __name__ == "__main__":
    c = mp.get_context("spawn").Process(target=child)
    c.start()
    born = psutil.Process(c.pid).create_time()
    c.join(10)
    print("system", sys.platform, "psutil", psutil.__version__, "child exit", c.exitcode)
    try:
        psutil.Process(c.pid)
        print("Process(dead child): constructed")
    except psutil.Error as error:
        print("Process(dead child):", type(error).__name__)
    t = time.perf_counter()
    ppids = psutil._ppid_map()
    print(f"_ppid_map: {len(ppids)} processes in {(time.perf_counter() - t) * 1000:.1f} ms")
    found = [psutil.Process(pid) for pid, ppid in ppids.items() if ppid == c.pid]
    for p in found:
        cmd = p.cmdline()
        print("parent pid = dead child:", p.pid, f"created {p.create_time() - born:.3f} s after the child",
              "--multiprocessing-fork" in cmd, any(f"parent_pid={c.pid}" in a for a in cmd))
    t = time.perf_counter()
    count = sum(1 for _ in psutil.process_iter(["ppid"]))
    print(f"process_iter(['ppid']), first scan: {count} processes in {(time.perf_counter() - t) * 1000:.0f} ms")
    for p in found:
        p.kill()
    psutil.wait_procs(found, timeout=5)
    print("killed", len(found), "running after:", [p.is_running() for p in found])
