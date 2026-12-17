# script-purpose: ci (test.yml)
"""Measure how late `threading.Event().wait(0.033)` returns, and print p50, p95 and the maximum as Markdown.

The CI step of `test.yml` adds the lines to the step summary. The numbers serve three tests that wait in real time
(Q1660, ADR-KK62). The step runs on an idle runner before the tests, so the numbers are a lower bound: the tests wait
under load. The step must not fail the job, so this tool returns 0 also when a wait returns early.
"""

import platform
import sys
import threading
import time

WAIT_S = 0.033  # one frame period at 30 fps
CALLS = 1000


def lateness_ms(calls: int = CALLS, wait_s: float = WAIT_S) -> list[float]:
    """The time past `wait_s` of each of `calls` waits, in ms (a wait that returns early gives a value below 0)."""
    event, late = threading.Event(), []
    for _ in range(calls):
        start = time.perf_counter()
        event.wait(wait_s)
        late.append((time.perf_counter() - start - wait_s) * 1000)
    return late


def summary(late: list[float], wait_s: float = WAIT_S) -> str:
    values = sorted(late)
    p50, p95 = values[len(values) // 2], values[min(len(values) - 1, len(values) * 95 // 100)]
    return (f"### Timer lateness of `threading.Event().wait({wait_s:g})` ({platform.system()} {platform.machine()},"
            f" Python {platform.python_version()}; idle runner: a lower bound of the lateness under load)\n\n"
            f"| calls | p50 ms | p95 ms | max ms |\n|---|---|---|---|\n"
            f"| {len(values)} | {p50:.2f} | {p95:.2f} | {values[-1]:.2f} |\n")


def main(argv: list[str]) -> int:
    calls = int(argv[0]) if argv else CALLS
    print(summary(lateness_ms(calls)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
