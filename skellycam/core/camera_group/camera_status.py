import multiprocessing
from multiprocessing.sharedctypes import Synchronized
from dataclasses import dataclass, field

# TODO - We should rebuild the camera as a state machine with finite defined states and defined legal transitions from one state to the other.
@dataclass
class CameraStatus:
    connected: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    grabbing_frame: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    closing: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    closed: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    recording_in_progress: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    is_recording_frame: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    should_pause: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    should_close: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    is_paused: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    updating: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    error: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))

    # A lost camera stopped delivering frames for good. Its group carries on without it.
    lost: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    # time.perf_counter() when the current frame read began; 0 between reads.
    reading_since: Synchronized = field(default_factory=lambda: multiprocessing.Value("d", 0.0))

    frame_count: Synchronized = field(default_factory=lambda: multiprocessing.Value("q", -1))

    @property
    def ready(self) -> bool:
        return all([self.connected.value,
                    not self.should_pause.value,
                    not self.should_close.value,
                    not self.closing.value,
                    not self.closed.value,
                    not self.updating.value,
                    not self.error.value,
                    not self.lost.value,
                    ])

    def signal_error(self):
        self.error.value = True
        self.connected.value = False
        self.grabbing_frame.value = False
        self.is_paused.value = False
        self.should_pause.value = False

    def signal_lost(self):
        self.lost.value = True
        self.connected.value = False
        self.grabbing_frame.value = False
        self.is_paused.value = False
        self.should_pause.value = False
        self.reading_since.value = 0.0

    def signal_closing(self):
        self.closing.value = True
        self.grabbing_frame.value = False
        self.is_paused.value = False
        self.should_pause.value = False
        self.connected.value = False
        self.updating.value = False
        self.recording_in_progress.value = False
        self.is_recording_frame.value = False

    def serialize(self):
        return {
            "connected": self.connected.value,
            "closed": self.closed.value,
            "recording_in_progress": self.recording_in_progress.value,
            "is_paused": self.is_paused.value,
            "error": self.error.value,
            "lost": bool(self.lost.value),
        }
