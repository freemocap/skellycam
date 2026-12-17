
"""Top-level package for skellycam."""

__author__ = """Skelly FreeMoCap"""
__email__ = "info@freemocap.org"
__version__ = "v2.0.0-alpha.6"

__description__ = "A simple python API for efficiently connecting to and recording synchronized videos from one or multiple cameras 💀📸"
__package_name__ = "skellycam"
__repo_url__ = f"https://github.com/freemocap/{__package_name__}"
__repo_issues_url__ = f"{__repo_url__}/issues"
__pypi_url__ = f"https://pypi.org/project/{__package_name__}"

__package_root__ = str(__import__("pathlib").Path(__file__).parent)

from beartype.claw import beartype_this_package
beartype_this_package()

# Before any module loads OpenCV: a camera process on Windows takes the warning pipe of the main process (5.6).
from skellycam.core.camera.capture.warning_pipe import attach_stderr_pipe
attach_stderr_pipe()

import multiprocessing

multiprocessing.freeze_support()

from skellylogs import LogLevels


LOG_LEVEL = LogLevels.TRACE


def certify(level: str, progress=None, cancel=None, *, cameras=None, recording_folder=None, test_media_dir=None,
            abandon=None, opencv_checks: bool = False, setups=None, wedged_out: set | None = None) -> dict:
    """The certify run of skellycam (specs/certify.md 1; contract `report-format.md` 2.1, 2.4). Imported on call.
    `opencv_checks=True` adds the OpenCV block of `full` (specs/certify.md 2.4, 10.8). skellycam has no setup check,
    so `setups` changes nothing (specs/certify.md 3.7). `wedged_out`: specs/certify.md 2.4, host-api.md 6b."""
    from skellycam.core.certify.run import certify as run
    return run(level, progress, cancel, cameras=cameras, recording_folder=recording_folder,
               test_media_dir=test_media_dir, abandon=abandon, opencv_checks=opencv_checks, wedged_out=wedged_out)


def certify_plan(level: str, *, cameras=None, recording_folder=None, test_media_dir=None,
                 opencv_checks: bool = False, setups=None) -> dict:
    """The plan of a certify run (specs/certify.md 9.1; contract 2.6). It opens no camera. `setups` changes nothing
    (specs/certify.md 3.7)."""
    from skellycam.core.certify.run import certify_plan as plan
    return plan(level, cameras=cameras, recording_folder=recording_folder, test_media_dir=test_media_dir,
                opencv_checks=opencv_checks)


def camera_key_and_label(camera_id: str) -> tuple[str, str]:
    """The `(camera_key, camera_label)` of a live `camera_id` (specs/recorder.md 6.2). Imported on call.
    The key is provisional until step 5d, when it comes from the identity of the camera in the operating
    system. A key of today will not equal the key after 5d."""
    from skellycam.core.take_recorder.camera_key import camera_key_and_label as rule
    return rule(camera_id)


def platform_key() -> str | None:
    """The OS key of report-format 3.10 of the certify contract (`host.os.key`) for this system, for example
    `windows-11-x86_64`, or None when a part cannot be read (specs/certify.md 2.5, 20.6 item 5). It never raises.
    Imported on call; it opens no camera."""
    from skellycam.core.camera.capture.camera_checks import current_platform
    return current_platform()


__all__ = [
    "__author__",
    "__email__",
    "__version__",
    "__description__",
    "__package_name__",
    "__repo_url__",
    "__repo_issues_url__",
    "__pypi_url__",
    "certify",
    "certify_plan",
    "camera_key_and_label",
    "platform_key",
]
