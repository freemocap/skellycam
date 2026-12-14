# script-purpose: local-study (the exit code of a spawn child just after its sentinel)
"""The evidence of ADR-X9DC. Linux and macOS only. No camera. Run: python probe_reap_after_sentinel.py [children] [runs]

1. A child ends. The sentinel shows the end. How often does one `join(0)` right after it find no exit code yet, and how
   long does the exit code then take? 2. The state of a child that ended and that nobody
collected, and what `exitcode` gives after psutil collected it.
"""

import multiprocessing
import sys
import time
from multiprocessing.connection import wait

import psutil


def nothing():
    pass


def main(children, runs):
    context = multiprocessing.get_context("spawn")
    for run in range(runs):
        missed = []
        for _ in range(children):
            process = context.Process(target=nothing)
            process.start()
            wait([process.sentinel], 10)
            t0 = time.perf_counter()
            process.join(0)
            if process._popen.returncode is None:
                while process.exitcode is None:
                    pass
                missed.append((time.perf_counter() - t0) * 1e3)
        print(f"run {run + 1}: {len(missed)} of {children} not ready at once; longest {max(missed, default=0):.2f} ms")
    process = context.Process(target=nothing)
    process.start()
    wait([process.sentinel], 10)
    time.sleep(0.2)
    zombie = psutil.Process(process.pid)
    print(f"not collected: status {zombie.status()}; after psutil.wait_procs: ", end="")
    psutil.wait_procs([zombie], timeout=5)
    print(f"exitcode {process.exitcode}, pid exists {psutil.pid_exists(process.pid)}, sentinel ready "
          f"{bool(wait([process.sentinel], 0))}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 500, int(sys.argv[2]) if len(sys.argv) > 2 else 3)
