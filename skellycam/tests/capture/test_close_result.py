"""T-CAP-218 to T-CAP-223 and T-CAP-228 to T-CAP-230: the result of the close at exit (specs/host-api.md 6;
specs/windows-capture.md 5.9; ADR-7YBD Q1129; design ADR-241P items 6 and 7).

`close_camera_groups` returns {camera_id: error text} of the cameras that failed to close, `{}` when each closed,
and never raises partway.
"""
import asyncio
import logging
import multiprocessing
import time
from unittest.mock import AsyncMock, Mock

import pytest

import skellycam.core.camera_group.camera_group_manager as manager_module
from skellycam.core.camera.camera_worker import CameraWorker
from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera_group.camera_group import CameraGroup
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import CameraStatus
from skellycam.core.ipc.process_management.managed_worker import ManagedProcess, ManagedWorker
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.ipc.pubsub.pubsub_manager import CAMERA_GROUP_PUB_SUB_MANAGERS, PubSubTopicManager
from skellycam.core.types.type_overloads import TopicSubscriptionQueue
from skellycam.tests.capture.capture_session import capture_app, ready_app_steps, ring_exists
from skellycam.tests.capture.fake_source import FakeScript

ZOMBIE = "the camera process still runs after a kill"


def cameras_not_closed():
    from skellycam.core.camera.camera_manager import CamerasNotClosed
    return CamerasNotClosed


def close_exit(manager, monkeypatch, app=None):
    """`close_camera_groups()` of the exit, on `manager`; with `app`, on the event loop of its server."""
    monkeypatch.setattr(manager_module, "_CAMERA_GROUP_MANAGER", manager)
    if app is not None:
        return app.client.portal.call(manager_module.close_camera_groups)
    return asyncio.run(manager_module.close_camera_groups())


def stand_in_group(group_id, camera_ids, close=None):
    return Mock(spec=CameraGroup, id=group_id, camera_ids=list(camera_ids), close=close or AsyncMock())


def zombie_worker():
    worker = Mock(spec=ManagedWorker, pid=123, exitcode=None)
    worker.is_alive.return_value = True
    return worker


@pytest.fixture
def camera_manager(monkeypatch):
    """A `CameraManager` with one `ready` status, camera1, and no worker (as test_camera_shutdown.py)."""
    from skellycam.core.camera.camera_manager import CameraManager

    for name in ("trace", "success"):
        monkeypatch.setattr(logging.Logger, name, logging.Logger.debug, raising=False)
    subscription = Mock(spec=TopicSubscriptionQueue)
    ipc = CameraGroupIPC(group_id="close-result-test", pubsub=Mock(spec=PubSubTopicManager),
                         extracted_config_subscription=subscription, recording_finished_subscription=subscription,
                         diagnostics_subscription=multiprocessing.Queue(),
                         global_kill_flag=multiprocessing.Value("b", False),
                         heartbeat_timestamp=multiprocessing.Value("d", time.perf_counter()))
    status = CameraStatus()
    status.set_state("ready")
    return CameraManager(ipc=ipc, orchestrator=CameraOrchestrator.from_statuses({"camera1": status}),
                         camera_workers={})


def test_t_cap_218_each_camera_closed_gives_an_empty_result(monkeypatch):
    """T-CAP-218: two groups that close, no manager, a manager with no group: each gives `{}`; the alias is the
    function."""
    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager

    assert manager_module.close_camera_groups is manager_module.close_camera_groups_before_exit
    assert close_exit(None, monkeypatch) == {}
    manager = CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False), worker_registry=Mock(spec=WorkerRegistry))
    assert close_exit(manager, monkeypatch) == {}
    manager.camera_groups.update(g1=stand_in_group("g1", ["a"]), g2=stand_in_group("g2", ["b"]))
    assert close_exit(manager, monkeypatch) == {}
    assert manager.camera_groups == {}


def test_t_cap_219_a_zombie_is_named_and_each_other_group_closes(monkeypatch):
    """T-CAP-219: Z gives "alive" after the kill. The result names Z, nothing raises, the rings of A and Z close, the
    second group closes and goes, the group of Z stays listed."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, z = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        names = [app.ring_name(a), app.ring_name(z)]
        real = group.cameras.camera_workers[z].worker
        group.cameras.camera_workers[z].worker = zombie_worker()
        other = stand_in_group("g2", ["C"])
        app.manager.camera_groups["g2"] = other
        try:
            result = close_exit(app.manager, monkeypatch, app)
            assert result == {z: ZOMBIE}, result
            other.close.assert_awaited_once()
            assert "g2" not in app.manager.camera_groups and group.id in app.manager.camera_groups
            assert not group.rings and not group.ring_infos
            app.wait(lambda: not real.is_alive(), "the real thread of Z ends")
            app.wait(lambda: not any(ring_exists(name) for name in names), "the rings of A and Z are gone")
        finally:
            group.cameras.camera_workers[z].worker = real


def failing_ring(group, camera_id):
    """The `close_and_unlink` of the ring of `camera_id` raises `OSError("x")`. Returns the real close."""
    ring = group.rings[camera_id]
    real_close = ring.close_and_unlink

    def failing():
        raise OSError("x")

    ring.close_and_unlink = failing
    return real_close


def test_t_cap_220_a_ring_that_does_not_close_is_named(monkeypatch):
    """T-CAP-220: the ring of A does not close; the result names A with the text; the ring of B is gone, the queues
    of the group are closed and the group leaves the list. A second close gives `{}`, and a new apply makes a new
    group whose cameras start."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        name_b = app.ring_name(b)
        real_close = failing_ring(group, a)
        try:
            assert close_exit(app.manager, monkeypatch, app) == {a: "OSError: x"}
            assert group.id not in CAMERA_GROUP_PUB_SUB_MANAGERS
            assert group.id not in app.manager.camera_groups
            app.wait(lambda: not ring_exists(name_b), "the ring of B is gone")
            assert close_exit(app.manager, monkeypatch, app) == {}
            assert app.apply([app.config(a), app.config(b)]).status_code == 200
            assert app.group.id != group.id
            app.wait_state(a, "ready")
            app.wait_state(b, "ready")
        finally:
            real_close()


def test_t_cap_220_the_route_answers_500_one_time(monkeypatch):
    """T-CAP-220: by the route, the failed close answers 500 with A one time; the state then has no group; a second
    close answers 200."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        real_close = failing_ring(app.group, a)
        try:
            response = app.client.delete("/skellycam/camera/group/close/all")
            assert response.status_code == 500 and a in response.text, response.text
            assert app.client.get("/skellycam/camera/group/state").json()["camera_groups"] == {}
            assert app.client.delete("/skellycam/camera/group/close/all").status_code == 200
        finally:
            real_close()


def test_t_cap_221_an_error_that_names_no_camera(monkeypatch):
    """T-CAP-221: `_close_cameras` raises `ValueError("x")`: each camera of the group has the text; the second group
    closes."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        real = group._close_cameras

        def failing():
            raise ValueError("x")

        group._close_cameras = failing
        other = stand_in_group("g2", ["C"])
        app.manager.camera_groups["g2"] = other
        try:
            assert close_exit(app.manager, monkeypatch, app) == {a: "ValueError: x", b: "ValueError: x"}
            other.close.assert_awaited_once()
        finally:
            group._close_cameras = real


def test_t_cap_222_a_dead_camera_and_a_late_exit_are_no_failures(monkeypatch, camera_manager):
    """T-CAP-222: B was `dead` and its ring closed by the watch before the close: `{}`. A worker that ends only after
    the kill: `CameraManager.close()` raises nothing."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        app.factory.logs[b].arm()
        app.wait(lambda: app.state(b) == "dead" and b not in app.group.ring_infos, "B dead, its ring closed")
        assert app.status(b)["failure"]
        assert close_exit(app.manager, monkeypatch, app) == {}
    late = Mock(spec=ManagedWorker, pid=123)
    late.is_alive.return_value = True
    late.kill.side_effect = lambda: setattr(late.is_alive, "return_value", False)
    camera_manager.camera_workers["camera1"] = CameraWorker(camera_id="camera1", worker=late, ipc=camera_manager.ipc,
                                                            orchestrator=camera_manager.orchestrator)
    camera_manager.close()


def test_t_cap_223_the_close_of_all_groups_raises_after_each_group(monkeypatch):
    """T-CAP-223: group 1 raises `CamerasNotClosed`, group 2 closes. `close_all_camera_groups` closes group 2, then
    raises one `CamerasNotClosed` (a `RuntimeError`) with Z; the route answers 500 with Z."""
    error = cameras_not_closed()
    assert issubclass(error, RuntimeError)
    with capture_app(monkeypatch, [FakeScript()]) as app:
        first = stand_in_group("g1", ["Z"], AsyncMock(side_effect=error({"Z": ZOMBIE})))
        second = stand_in_group("g2", ["C"])
        app.manager.camera_groups.update(g1=first, g2=second)
        with pytest.raises(error) as raised:
            app.client.portal.call(app.manager.close_all_camera_groups)
        assert raised.value.failures == {"Z": ZOMBIE}
        second.close.assert_awaited_once()
        assert list(app.manager.camera_groups) == ["g1"]
        response = app.client.delete("/skellycam/camera/group/close/all")
        assert response.status_code == 500 and "Z" in response.text, response.text
        app.manager.camera_groups.clear()


def test_t_cap_228_a_ring_failure_of_the_watch_is_in_the_result(monkeypatch):
    """T-CAP-228: the ring of B fails to close when the watch closes it after B died; the close result names B."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        ring_b = app.group.rings[b]
        real_close = ring_b.close_and_unlink

        def failing():
            raise OSError("x")

        ring_b.close_and_unlink = failing
        try:
            app.factory.logs[b].arm()
            app.wait(lambda: app.state(b) == "dead" and b not in app.group.ring_infos, "the watch closed B")
            assert close_exit(app.manager, monkeypatch, app) == {b: "OSError: x"}
        finally:
            real_close()


def test_t_cap_229_an_old_process_that_a_retry_could_not_kill(camera_manager):
    """T-CAP-229: "apply again" cannot kill the old process of camera1; the close names camera1."""
    old = Mock(spec=ManagedProcess, pid=123, exitcode=None)
    old.is_alive.return_value = True
    camera_manager.camera_workers["camera1"] = CameraWorker(camera_id="camera1", worker=old, ipc=camera_manager.ipc,
                                                            orchestrator=camera_manager.orchestrator)
    new = Mock(spec=ManagedWorker, pid=124)
    new.is_alive.return_value = False
    camera_manager._create_worker = lambda camera_id, config: CameraWorker(
        camera_id=camera_id, worker=new, ipc=camera_manager.ipc, orchestrator=camera_manager.orchestrator)
    camera_manager.restart_camera("camera1", CameraConfig(camera_id="camera1"))
    old.kill.assert_called()
    with pytest.raises(cameras_not_closed()) as raised:
        camera_manager.close()
    assert raised.value.failures == {"camera1": ZOMBIE}


def test_t_cap_230_an_unticked_zombie_is_named_by_its_id(camera_manager):
    """T-CAP-230: the process of an unticked camera stays alive after the kill; the close names that camera."""
    camera_manager.camera_workers["camera1"] = CameraWorker(camera_id="camera1", worker=zombie_worker(),
                                                            ipc=camera_manager.ipc,
                                                            orchestrator=camera_manager.orchestrator)
    camera_manager.remove_camera("camera1")
    with pytest.raises(cameras_not_closed()) as raised:
        camera_manager.close()
    assert raised.value.failures == {"camera1": ZOMBIE}


def test_t_cap_233_an_apply_answers_a_warning_for_a_ring_that_did_not_close(monkeypatch):
    """T-CAP-233, host-api.md 6 [ADR-241P item 19, proposed]: the ring of B does not close at its untick. The apply
    answers 200 with one `ring_not_closed` warning that names B; the key of B left `ring_infos`; the close names B."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        real_close = failing_ring(app.group, b)
        try:
            response = app.apply([app.config(b, use_this_camera=False)])
            assert response.status_code == 200, response.text
            items = [item for item in response.json()["warnings"] if item["kind"] == "ring_not_closed"]
            assert len(items) == 1 and items[0]["camera_ids"] == [b] and "OSError: x" in items[0]["text"], items
            assert b not in app.group.ring_infos
            assert close_exit(app.manager, monkeypatch, app) == {b: "OSError: x"}
        finally:
            real_close()


def test_t_cap_234_an_error_that_names_no_camera_is_never_all_closed(monkeypatch):
    """T-CAP-234, host-api.md 6: with each camera unticked, an error of the camera close is keyed by the unticked
    camera; with no unticked process left, by `group:<id>`; a stand-in group with no camera, by `group:<id>`."""
    for keep_removed in (True, False):
        with capture_app(monkeypatch, [FakeScript()]) as app:
            (a,) = app.factory.camera_ids
            ready_app_steps(app)
            assert app.apply([app.config(a, use_this_camera=False)]).status_code == 200
            group = app.group
            assert not group.camera_ids
            removed = dict(group.cameras.removed_workers)
            if not keep_removed:
                group.cameras.removed_workers.clear()
            real = group._close_cameras

            def failing():
                raise ValueError("x")

            group._close_cameras = failing
            try:
                expected = {a: "ValueError: x"} if keep_removed else {f"group:{group.id}": "ValueError: x"}
                assert close_exit(app.manager, monkeypatch, app) == expected
            finally:
                group._close_cameras = real
                group.cameras.removed_workers.update(removed)
    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager

    manager = CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False),
                                 worker_registry=Mock(spec=WorkerRegistry))
    manager.camera_groups["g9"] = stand_in_group("g9", [], AsyncMock(side_effect=RuntimeError("y")))
    assert close_exit(manager, monkeypatch) == {"group:g9": "RuntimeError: y"}


def ring_warnings(response):
    return [item for item in response.json()["warnings"] if item["kind"] == "ring_not_closed"]


def test_t_cap_233_a_second_failure_with_the_same_text_gets_a_warning(monkeypatch):
    """T-CAP-233: untick B (its ring fails), tick B, untick B again (the new ring fails with the same text): each of
    the two unticks answers one `ring_not_closed` item. The warning comes from the failures of that apply, not from a
    change of the text."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        reals = [failing_ring(app.group, b)]
        try:
            first = app.apply([app.config(b, use_this_camera=False)])
            assert first.status_code == 200 and len(ring_warnings(first)) == 1, first.text
            assert app.apply([app.config(b)]).status_code == 200
            app.wait_state(b, "ready")
            reals.append(failing_ring(app.group, b))
            third = app.apply([app.config(b, use_this_camera=False)])
            assert third.status_code == 200 and len(ring_warnings(third)) == 1, third.text
        finally:
            for real in reals:
                real()


def test_t_cap_233_a_failure_of_the_watch_is_no_warning_of_an_apply(monkeypatch):
    """T-CAP-233: the ring of B fails when the watch closes it after B died; a later apply (a live change of A) answers
    no `ring_not_closed` item, and the close result still names B."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        real = failing_ring(app.group, b)
        try:
            app.factory.logs[b].arm()
            app.wait(lambda: app.state(b) == "dead" and b not in app.group.ring_infos, "the watch closed B")
            response = app.apply([app.config(a, exposure=-6)])
            assert response.status_code == 200 and not ring_warnings(response), response.text
            assert close_exit(app.manager, monkeypatch, app) == {b: "OSError: x"}
        finally:
            real()


def test_t_cap_234_an_error_outside_the_camera_close_uses_the_same_keys(monkeypatch):
    """T-CAP-234: the close of a group whose only camera A was unticked raises outside the close of its cameras (its
    `await_take_end`): the result is keyed by A, as for an error of the camera close."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        (a,) = app.factory.camera_ids
        ready_app_steps(app)
        assert app.apply([app.config(a, use_this_camera=False)]).status_code == 200
        group = app.group

        async def failing():
            raise ValueError("y")

        group.await_take_end = failing
        try:
            assert close_exit(app.manager, monkeypatch, app) == {a: "ValueError: y"}
        finally:
            del group.await_take_end
