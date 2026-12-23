import sys

# Longest an attached camera can go without a frame before its group carries on without it.
STALLED_CAMERA_SECONDS = 10.0


def continues_without_lost_cameras() -> bool:
    """Whether a group carries on when it loses a camera.

    Only on macOS, the only system where this was tested with real cameras. Elsewhere losing a camera
    ends its group.
    """
    return sys.platform == "darwin"
