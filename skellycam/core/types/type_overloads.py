import enum
import multiprocessing.queues
import threading
from ctypes import _SimpleCData
from multiprocessing.sharedctypes import Synchronized

import numpy as np

# A shared Value with its lock, or with no lock (a killed holder keeps a lock for ever: unix-capture.md 4.10)
SharedValue = Synchronized | _SimpleCData
CameraIdString = str
CameraGroupIdString = str
CameraNameString = str
SharedMemoryName = str
CameraIndexInt = int
CameraBackendInt = int  # OpenCV backend ID, e.g., cv2.CAP_ANY, cv2.CAP_MSMF, cv2.CAP_DSHOW, etc.
CameraBackendNameString = str  # Name of the backend, e.g., "MSMF", "DShow", etc.
CameraVendorIdInt = int  # Vendor ID of the camera, e.g., 0x046D for Logitech
CameraProductIdInt = int  # Product ID of the camera, e.g., 0x0825 for Logitech C920
CameraDevicePathString = str  # Path to the camera device, e.g., "/dev/video0" on Linux or "COM3" on Windows
FrameNumberInt = int | np.integer
MultiframeTimestampFloat = float | np.floating  # Mean timestamp of a multiframe (converted to milliseconds)
Base64JPEGImage = str  # Base64 encoded JPEG image
RecordingManagerIdString = str


TopicSubscriptionQueue = multiprocessing.queues.Queue
TopicPublicationQueue = multiprocessing.queues.Queue



WorkerType = threading.Thread | multiprocessing.Process

IMAGE_DATA_DTYPE = np.uint8
BYTES_PER_MONO_PIXEL = np.dtype(IMAGE_DATA_DTYPE).itemsize


class WorkerStrategy(enum.Enum):
    THREAD = threading.Thread
    PROCESS = multiprocessing.Process

# The one copy of two labels of a mode (ADR-PR43): ring 9 (`CameraMode`) and windows-capture.md 7.4 (`capture_modes`).
UNCOMPRESSED_FORMATS = ("YUY2", "NV12", "RAW")  # 7.4, ring 9
NEVER_OPENED_FORMATS = ("H264", "RAW")  # 7.4 [D4, U8], ring 9: `selectable` is false for each
