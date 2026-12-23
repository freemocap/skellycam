"""One exposure-selection task for any streaming camera-group implementation."""
import asyncio
import logging
import sys
from typing import Protocol, runtime_checkable

import numpy as np

from skellycam.core.camera.config.camera_config import CameraConfigs, max_exposure


logger = logging.getLogger(__name__)


@runtime_checkable
class ExposureCameraGroup(Protocol):
    configs: CameraConfigs

    def get_latest_frames(self) -> dict[str, np.recarray] | None: ...

    async def update_camera_settings(self, requested_configs: CameraConfigs) -> CameraConfigs: ...


def exposure_candidates() -> tuple[int, ...]:
    candidates = tuple(range(-12, max_exposure() + 1))
    # Longest first on macOS: a camera there ignores the shortest exposure and keeps showing the one before,
    # which must then be a dark one rather than whatever the camera used until now.
    return candidates[::-1] if sys.platform == "darwin" else candidates


async def recommend_exposure(
    group: ExposureCameraGroup,
    camera_ids: set[str],
    *,
    candidates: tuple[int, ...] | None = None,
    settle_frames: int = 10,
    frame_timeout: float = 5.0,
    offset: int = -1,
) -> dict[str, int]:
    """Choose manual exposure nearest mean brightness 127.5, then apply offset.

    Frame numbers, not polling iterations, count toward settling. All selected
    cameras are sampled together; other cameras retain their settings. Restore
    the starting configuration if capture, configuration, or cancellation fails.
    The caller serializes this task against other group configuration changes.
    """
    if not camera_ids:
        return {}
    if candidates is None:
        candidates = exposure_candidates()
    if not candidates or settle_frames < 1 or not camera_ids <= group.configs.keys():
        raise ValueError("Exposure task requires candidates, settling frames, and known camera IDs")
    if any(candidate > max_exposure() for candidate in candidates):
        raise ValueError(f"Recommended exposure candidates must be at most {max_exposure()}")
    # On macOS candidates run from the longest. Without this a black picture's noise could choose the shortest.
    smallest_improvement = 1.0 if sys.platform == "darwin" else 0.0
    original = {key: value.model_copy(deep=True) for key, value in group.configs.items()}
    best: dict[str, tuple[float, int]] = {}
    measured: dict[str, dict[int, float]] = {key: {} for key in camera_ids}

    async def apply(values):
        configs = {key: value.model_copy(deep=True) for key, value in original.items()}
        for key, exposure in values.items():
            configs[key].exposure_mode = "MANUAL"
            configs[key].exposure = exposure
        await group.update_camera_settings(configs)

    try:
        for exposure in candidates:
            await apply(dict.fromkeys(camera_ids, exposure))
            initial = group.get_latest_frames() or {}
            seen = {key: int(frame.frame_metadata.frame_number[0]) for key, frame in initial.items()}
            remaining = dict.fromkeys(camera_ids, settle_frames)
            deadline = asyncio.get_running_loop().time() + frame_timeout
            while remaining:
                if asyncio.get_running_loop().time() >= deadline:
                    raise TimeoutError(f"No fresh exposure samples from cameras {sorted(remaining)}")
                for key, frame in (group.get_latest_frames() or {}).items():
                    number = int(frame.frame_metadata.frame_number[0])
                    if key not in remaining or seen.get(key) == number:
                        continue
                    seen[key] = number
                    remaining[key] -= 1
                    if remaining[key] == 0:
                        brightness = float(np.mean(frame.image[0]))
                        measured[key][exposure] = round(brightness, 1)
                        difference = abs(brightness - 127.5)
                        if key not in best or difference < best[key][0] - smallest_improvement:
                            best[key] = (difference, exposure)
                        del remaining[key]
                await asyncio.sleep(0.005)
        selected = {key: max(min(candidates), min(max(candidates), value + offset))
                    for key, (_, value) in best.items()}
        for key, exposure in selected.items():
            logger.info(f"Camera {key}: recommended exposure {exposure}; mean brightness (0-255) by exposure: {measured[key]}")
        await apply(selected)
        return selected
    except BaseException:
        await group.update_camera_settings(original)
        raise
