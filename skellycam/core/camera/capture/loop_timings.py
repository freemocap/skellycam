"""The capture timings of a camera process (specs/capture-timings.md 5.1, ADR-8ZPD): the set of each writer
instance other than the loop by role ("source", "decode", "writer"), the one reader, and the state of the window.

Only the loop thread calls `add`, `retire` and `window`. Another thread that publishes sends `last` again.
"""
import threading
from collections.abc import Callable

from skellycam.core import capture_timings


class LoopTimings:
    def __init__(self, timing: capture_timings.TimingControl, loop_steps: capture_timings.StepSet):
        self.timing, self.loop_steps = timing, loop_steps
        self.loop_thread = threading.current_thread()
        self.sets: dict = {}
        self.reader = capture_timings.WindowReader()
        self.seq = 0
        self.last: dict | None = None  # the last summary
        self.start_ns = timing.clock() if timing.on else 0
        self.logged = False  # one log line for a fault of the timings

    def add(self, role: str, step_set: capture_timings.StepSet) -> None:
        self.sets[role] = step_set

    def retire(self, role: str) -> None:
        """The set of a closed source, a stopped decode stage or an ended writer goes into the next summary."""
        self.reader.retire(self.sets.pop(role, None))

    def window(self, on: bool, camera_group_id: str | None, camera_id: str,
               step_ids: Callable[[], tuple]) -> dict | None:
        """Close the window (5.2) and apply the switch `on` (2 item 4): the window that ends gives a summary only
        when the switch was on for it and still is, else None. The next window starts here."""
        timing = self.timing
        was_on = timing.on
        timing.on = on
        windows = self.reader.read([self.loop_steps, *self.sets.values()])
        summary = None
        if on:
            now = timing.clock()
            if was_on:
                summary = capture_timings.build_summary(
                    source="camera", camera_group_id=camera_group_id, camera_id=camera_id,
                    clock="perf_counter_ns", seq=self.seq, window_end_ns=now,
                    window_ns=now - self.start_ns, step_ids=step_ids(), windows=windows)
                self.seq += 1
            self.start_ns = now
        self.last = summary
        return summary
