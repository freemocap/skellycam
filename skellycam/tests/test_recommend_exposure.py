from types import SimpleNamespace
import asyncio

import numpy as np
import pytest

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera_group.tasks.recommend_exposure import recommend_exposure


class CameraFrames:
    def __init__(self, stale=False):
        self.configs = {key: CameraConfig(camera_id=key, exposure=-7, exposure_mode="AUTO")
                        for key in ("one", "two", "untouched")}
        self.number = 0
        self.stale = stale
        self.applied = []

    async def update_camera_settings(self, requested_configs):
        self.configs = requested_configs
        self.applied.append(requested_configs)
        return self.configs

    def get_latest_frames(self):
        self.number += int(not self.stale)
        return {key: SimpleNamespace(
            frame_metadata=SimpleNamespace(frame_number=[self.number]),
            image=[np.full((2, 2, 3), 127.5 + (config.exposure - optimum) * 30)],
        ) for (key, config), optimum in zip(self.configs.items(), (-7, -6, -5))}


@pytest.mark.asyncio
@pytest.mark.parametrize("platform, tried", [("darwin", list(range(-4, -13, -1))), ("win32", list(range(-12, -4)))])
async def test_macos_tries_exposures_from_minus_four_down_and_others_up_to_minus_five(monkeypatch, platform, tried):
    monkeypatch.setattr("sys.platform", platform)
    group = CameraFrames()
    await recommend_exposure(group, {"one"}, settle_frames=1)
    assert [configs["one"].exposure for configs in group.applied][:-1] == tried
    with pytest.raises(ValueError, match=f"at most {max(tried)}"):
        await recommend_exposure(group, {"one"}, candidates=(max(tried), max(tried) + 1))


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["python", "rust"])
@pytest.mark.parametrize("platform,mode,requested,expected", [
    ("darwin", "MANUAL", 0, -4), ("darwin", "MANUAL", -4, -4), ("darwin", "MANUAL", -7, -7), ("darwin", "AUTO", -4, -4),
    ("win32", "MANUAL", 0, -5), ("win32", "MANUAL", -4, -5), ("win32", "MANUAL", -7, -7)])
async def test_camera_requests_limit_manual_exposure_without_changing_saved_data(
        monkeypatch, backend, platform, mode, requested, expected):
    monkeypatch.setattr("sys.platform", platform)
    from skellycam.core.camera_group import camera_backend_manager as selection
    from skellycam.core.camera_group import camera_group_manager as python_backend

    class Manager:
        def __init__(self, **kwargs):
            self.camera_groups = {}

        async def create_or_update_camera_group(self, configs):
            assert configs["one"].exposure == expected
            return SimpleNamespace(configs=configs)

    monkeypatch.setattr(python_backend, "CameraGroupManager", Manager)
    monkeypatch.setattr(selection, "RustCameraGroupManager", Manager)
    manager = selection.CameraBackendManager(global_kill_flag=None, worker_registry=None)
    config = CameraConfig(camera_id="one", exposure_mode=mode, exposure=requested)
    await manager.create_or_update_camera_group({"one": config}, backend=backend)
    assert config.exposure == requested


@pytest.mark.asyncio
async def test_shared_task_selects_per_camera_exposure_and_preserves_other_settings():
    group = CameraFrames()
    values = await recommend_exposure(group, {"one", "two"}, candidates=(-8, -7, -6), settle_frames=2)
    assert values == {"one": -8, "two": -7}
    assert group.configs["untouched"].exposure_mode == "AUTO"
    assert group.configs["one"].exposure_mode == "MANUAL"
    assert len(group.applied) == 4


@pytest.mark.asyncio
async def test_stale_frames_timeout_and_restore_original_settings():
    group = CameraFrames(stale=True)
    with pytest.raises(TimeoutError, match="fresh exposure samples"):
        await recommend_exposure(group, {"one"}, frame_timeout=0.01)
    assert group.configs["one"].exposure_mode == "AUTO"
    assert group.configs["one"].exposure == -7


@pytest.mark.asyncio
async def test_cancellation_restores_original_settings():
    group = CameraFrames(stale=True)
    task = asyncio.create_task(recommend_exposure(group, {"one"}))
    await asyncio.sleep(0.01)
    assert group.configs["one"].exposure_mode == "MANUAL"
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert group.configs["one"].exposure_mode == "AUTO"


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["python", "rust"])
async def test_manager_routes_recommendation_through_shared_task(monkeypatch, backend):
    from skellycam.core.camera_group import camera_backend_manager as selection
    from skellycam.core.camera_group import camera_group_manager as python_backend

    class Manager:
        def __init__(self, **kwargs):
            self.camera_groups = {}

        async def create_or_update_camera_group(self, configs):
            assert configs["one"].exposure_mode == "MANUAL"
            return SimpleNamespace(configs=configs)

    calls = []

    async def recommend(group, camera_ids):
        calls.append(camera_ids)

    monkeypatch.setattr(selection.sys, "platform", "win32")
    monkeypatch.setattr(python_backend, "CameraGroupManager", Manager)
    monkeypatch.setattr(selection, "RustCameraGroupManager", Manager)
    monkeypatch.setattr(selection, "recommend_exposure", recommend)
    manager = selection.CameraBackendManager(global_kill_flag=None, worker_registry=None)
    config = CameraConfig(camera_id="one", exposure_mode="RECOMMEND")
    await manager.create_or_update_camera_group({"one": config}, backend=backend)
    assert calls == [{"one"}]
    assert config.exposure_mode == "RECOMMEND"


@pytest.mark.asyncio
async def test_exposure_is_not_recommended_for_a_camera_that_stays_automatic(monkeypatch):
    from skellycam.core.camera_group import camera_backend_manager as selection
    from skellycam.core.camera_group import camera_group_manager as python_backend

    class Manager:
        def __init__(self, **kwargs):
            self.camera_groups = {}

        async def create_or_update_camera_group(self, configs):
            return SimpleNamespace(configs={
                key: config.model_copy(update={"exposure_mode": "AUTO"}) for key, config in configs.items()})

    async def recommend(group, camera_ids):
        raise AssertionError("there is no exposure to try")

    monkeypatch.setattr(selection.sys, "platform", "darwin")
    monkeypatch.setattr(python_backend, "CameraGroupManager", Manager)
    monkeypatch.setattr(selection, "recommend_exposure", recommend)
    manager = selection.CameraBackendManager(global_kill_flag=None, worker_registry=None)
    group = await manager.create_or_update_camera_group(
        {"one": CameraConfig(camera_id="one", exposure_mode="RECOMMEND")})
    assert group.configs["one"].exposure_mode == "AUTO"


@pytest.mark.asyncio
async def test_an_exposure_the_camera_ignores_is_not_mistaken_for_a_good_one(monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")
    class IgnoresShortExposures(CameraFrames):
        """Keeps showing the previous exposure when asked for -12, as a real camera did."""
        shown = -7

        async def update_camera_settings(self, requested_configs):
            if requested_configs["one"].exposure != -12:
                self.shown = requested_configs["one"].exposure
            return await super().update_camera_settings(requested_configs)

        def get_latest_frames(self):
            frames = super().get_latest_frames()
            frames["one"].image = [np.full((2, 2, 3), 127.5 + (self.shown + 7) * 30)]
            return frames

    assert await recommend_exposure(IgnoresShortExposures(), {"one"}) == {"one": -8}


@pytest.mark.asyncio
async def test_a_black_picture_does_not_lead_to_the_shortest_exposure(monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")

    class Black(CameraFrames):
        def get_latest_frames(self):
            frames = super().get_latest_frames()
            noise = 0.6 if self.configs["one"].exposure == -10 else 0.5
            frames["one"].image = [np.full((2, 2, 3), noise)]
            return frames

    assert await recommend_exposure(Black(), {"one"}) == {"one": -5}
