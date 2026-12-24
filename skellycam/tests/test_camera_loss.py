"""Losing cameras: what the server clears, continues, restarts and reports."""
import asyncio
from types import SimpleNamespace

import pytest

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera_group import camera_backend_manager as module
from skellycam.core.camera_group import camera_group_manager as python_backend


class FakeGroup:
    def __init__(self, id, configs):
        self.id, self.configs, self.seconds_without_frames = id, dict(configs), 0.0
        self.lost, self.stalls, self.failed, self.stalled = [], {}, False, False
        self.recordings_stopped = 0

    @property
    def alive(self):
        remaining = [key for key in self.configs if key not in self.lost]
        return not self.failed and not self.stalled and bool(remaining)

    @property
    def camera_stalls(self):
        return {key: value for key, value in self.stalls.items() if key not in self.lost and key in self.configs}

    @property
    def has_unretired_lost_cameras(self):
        return any(key in self.configs for key in self.lost)

    def mark_camera_lost(self, camera_id):
        self.lost.append(camera_id)

    def mark_stalled(self):
        self.stalled = True

    def retire_lost_cameras(self):
        return {key: self.configs.pop(key) for key in self.lost if key in self.configs}

    async def stop_recording(self):
        self.recordings_stopped += 1
        return SimpleNamespace(full_recording_path="/recordings/session"), SimpleNamespace()


class FakeManager:
    def __init__(self, **kwargs):
        self.camera_groups, self.discarded, self.closing = {}, [], False

    async def create_or_update_camera_group(self, configs):
        for group in self.camera_groups.values():
            return group
        return await self.create_and_start_camera_group(configs)

    async def create_and_start_camera_group(self, configs):
        group = FakeGroup(f"group-{len(self.discarded)}", configs)
        self.camera_groups[group.id] = group
        return group

    async def discard_camera_group(self, group_id):
        self.discarded.append(self.camera_groups.pop(group_id))

    async def start_recording_all_groups(self, info):
        pass


@pytest.fixture
def attached(monkeypatch):
    indexes = {"a": 0, "b": 1, "c": 2}
    monkeypatch.setattr(python_backend, "CameraGroupManager", FakeManager)
    monkeypatch.setattr(module, "RustCameraGroupManager", FakeManager)
    monkeypatch.setattr(module, "attached_camera_indexes", lambda: dict(indexes))
    monkeypatch.setattr(module, "WATCH_INTERVAL_SECONDS", 0.005)
    monkeypatch.setattr(module, "continues_without_lost_cameras", lambda: True)
    return indexes


def make_manager():
    return module.CameraBackendManager(global_kill_flag=SimpleNamespace(value=False), worker_registry=None)


def configs():
    return {key: CameraConfig(camera_id=key, camera_index=index, camera_name=f"Camera {key}")
            for index, key in enumerate("abc")}


async def until(predicate):
    async with asyncio.timeout(3):
        while not predicate():
            await asyncio.sleep(0.005)


async def test_connecting_replaces_a_dead_group(attached):
    manager = make_manager()
    dead = await manager.create_or_update_camera_group(configs())
    manager._watch_task.cancel()
    dead.failed = True
    replacement = await manager.create_or_update_camera_group(configs(), backend="rust")
    assert replacement is not dead and replacement.alive
    assert manager.backend == "rust"


async def test_cameras_are_not_watched_where_losing_one_ends_the_group(attached, monkeypatch):
    monkeypatch.setattr(module, "continues_without_lost_cameras", lambda: False)
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs())
    group.failed = True
    assert await manager.create_or_update_camera_group(configs()) is group
    assert manager._watch_task is None and manager.camera_loss is None


async def test_connecting_after_a_dead_recording_allows_a_new_recording(attached):
    manager = make_manager()
    dead = await manager.create_or_update_camera_group(configs())
    manager._watch_task.cancel()
    await manager.start_recording_all_groups(None)
    dead.failed = True
    await manager.create_or_update_camera_group(configs())
    assert dead.recordings_stopped == 1
    await manager.start_recording_all_groups(None)


@pytest.mark.parametrize("backend", ["python", "rust"])
async def test_unplugged_camera_leaves_and_the_others_continue(attached, backend):
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs(), backend=backend)
    await manager.start_recording_all_groups(None)
    del attached["a"]
    group.stalls = {"a": 2.0}
    await until(lambda: manager.camera_loss is not None)
    assert list(group.configs) == ["b", "c"]
    assert manager.camera_groups[group.id] is group
    loss = manager.camera_loss
    assert loss.lost_cameras == {"a": "Camera a"}
    assert loss.remaining_camera_ids == ["b", "c"]
    assert loss.recording_continues and group.recordings_stopped == 0


@pytest.mark.parametrize("backend", ["python", "rust"])
async def test_camera_that_only_drops_frames_is_kept(attached, backend):
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs(), backend=backend)
    group.stalls = {"a": module.STALLED_CAMERA_SECONDS - 1}
    await asyncio.sleep(0.1)
    assert not group.lost and manager.camera_loss is None
    group.stalls = {"a": module.STALLED_CAMERA_SECONDS + 1}
    await until(lambda: manager.camera_loss is not None)
    assert manager.camera_loss.lost_cameras == {"a": "Camera a"}


async def test_a_stuck_native_group_is_saved_and_restarted_with_renumbered_cameras(attached):
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs(), backend="rust")
    await manager.start_recording_all_groups(None)
    del attached["a"]
    attached.update(b=0, c=1)
    group.seconds_without_frames = module.STALLED_CAMERA_SECONDS + 1
    await until(lambda: manager.camera_loss is not None)
    (restarted,) = manager.camera_groups.values()
    assert restarted is not group
    assert {key: config.camera_index for key, config in restarted.configs.items()} == {"b": 0, "c": 1}
    assert manager.camera_loss.saved_recording_path == "/recordings/session"
    assert not manager.camera_loss.recording_continues
    assert len(await manager.stop_recording_all_groups()) == 1  # Stop still returns the saved recording


async def test_native_group_is_not_restarted_forever(attached):
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs(), backend="rust")
    group.seconds_without_frames = module.STALLED_CAMERA_SECONDS + 1
    await until(lambda: manager.camera_loss is not None)
    (restarted,) = manager.camera_groups.values()
    assert restarted is not group and not manager.camera_loss.lost_cameras
    restarted.seconds_without_frames = module.STALLED_CAMERA_SECONDS + 1
    await until(lambda: not manager.camera_groups)
    assert manager.camera_loss.restart_error


async def test_losing_every_camera_saves_the_recording_and_clears_the_group(attached):
    manager = make_manager()
    group = await manager.create_or_update_camera_group(configs())
    await manager.start_recording_all_groups(None)
    attached.clear()
    group.stalls = dict.fromkeys("abc", 2.0)
    await until(lambda: manager.camera_loss is not None)
    assert not manager.camera_groups and group.recordings_stopped == 1
    assert manager.camera_loss.remaining_camera_ids == []
    attached.update(a=0)
    assert (await manager.create_or_update_camera_group(configs())).alive
    assert manager.camera_loss is None


async def test_users_are_told_after_losses_and_replacements(attached):
    manager = make_manager()
    seen = []

    async def follow():
        seen.append([list(group.configs) for group in manager.camera_groups.values()])
        raise RuntimeError("a failing user must not stop the watch")

    manager.on_groups_changed = follow
    group = await manager.create_or_update_camera_group(configs())
    assert not seen
    del attached["a"]
    group.stalls = {"a": 2.0}
    await until(lambda: seen == [[["b", "c"]]])
    del attached["b"]
    group.stalls = {"b": 2.0}
    await until(lambda: seen == [[["b", "c"]], [["c"]]])
    group.failed = True
    await manager.create_or_update_camera_group(configs())
    await until(lambda: len(seen) >= 3)
