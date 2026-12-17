import asyncio
import logging
import multiprocessing
import re
from contextlib import ExitStack, suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from collections.abc import Callable

import numpy as np
from fastapi import FastAPI

from skellycam.core.camera.capture.modes import (
    FLOOR_FPS,
    NO_FLOOR_MODE,
    NO_USABLE_MODE,
    choose_mode,
    group_rate_problem,
    mixed_rate_text,
    native_from_capture_modes,
    native_from_supported,
    rates_equal,
    size_at_floor,
    small_request_text,
)
from skellycam.core import capture_timings
from skellycam.core.camera.camera_manager import CamerasNotClosed, add_failure
from skellycam.core.camera.capture import restore_store as restore_files
from skellycam.core.camera.capture.camera_checks import mark_devices, markable
from skellycam.core.camera.capture.failure_codes import WEDGE_CODES, blocks, memory_failure
from skellycam.core.camera.capture.source import CaptureFailure, CaptureRequest
from skellycam.core.camera.config.camera_config import CameraConfigs, MAX_MANUAL_EXPOSURE
from skellycam.core.camera_group.camera_group import CLOSING, REQUEST_RUNS, CameraGroup, RequestRefused, failure_keys, same_config
from skellycam.core.camera_group.camera_start_failure import describe_start_failure
from skellycam.core.camera_group.camera_status import FAILED_STATES, NO_CHANGE_STATES, SEARCHABLE_STATES
from skellycam.core.camera import identity
from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo, detect_available_cameras
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.types.type_overloads import (
    CameraGroupIdString,
    CameraIdString,
    SharedValue,
    TopicSubscriptionQueue,
)
from skellycam.core.take_recorder import TakeSummary  # noqa: TC001 — beartype checks annotations at runtime

logger = logging.getLogger(__name__)
CLOSED_DURING_REQUEST = "The cameras were closed while the request ran. Send the request again."
CLOSING_REFUSED = "The cameras close: no recording starts"  # recorder.md 9.1 item 7
NOT_NOW = "not-now"  # certify.md 2.5.1 item 5 [U Q1603]: the one value of the request field `unchecked`
# certify.md 3.1, `identity.model_name`: cam.<backend>.<vid>-<pid>[-<6 hex of the product text>].<n>
LABEL = re.compile(r"cam\.([a-z0-9-]+)\.(?:([0-9a-f]{4})-([0-9a-f]{4})(?:-[0-9a-f]{6})?|nousb-nousb)\.[0-9]+")
UNCHECKED_TEXT = "Certify did not check these camera models on this computer: {}. Check them, or select Not now."


@dataclass
class CameraGroupManager:
    global_kill_flag: SharedValue
    worker_registry: WorkerRegistry
    source_factory: Callable | None = None  # ADR-HP7D item 10; None: the source of 14.2
    detected_cameras: dict[CameraIdString, CameraDeviceInfo] = field(default_factory=dict)  # U17 (c)
    # windows-capture.md 7.6 item 13 [ADR-9SG6]: the stored row of each held camera that the last detection did not list
    absent_held: dict[CameraIdString, CameraDeviceInfo] = field(default_factory=dict)
    # camera-requests.md 1.8 [U Q1711]: the cameras whose device left (`gone_ids`), and left and came back
    # (`replugged_ids`), since the last open attempt of the camera; a tick opens a replugged failed camera
    gone_ids: set = field(default_factory=set)
    replugged_ids: set = field(default_factory=set)
    closing: int = 0  # the closes of all groups that run (recorder.md 9.1 item 7)
    closed_diagnostics: dict = field(default_factory=dict)  # the last dicts of each camera of a closed group (F4)
    searching: bool = False  # an exposure search of the endpoint runs (camera-requests.md 1.5)
    creating: bool = False  # an apply request makes a group: no second one may (camera-requests.md 2.4a item 7) [Z7F3]
    closes: int = 0  # the count of close requests: a close ends a request that makes a group (2.4a item 7) [Z7F3]
    # windows-capture.md 11.3 [U Q1078]: the memory, camera_id -> (state, failure), that each close writes. A create
    # clears the entries that it saw, after the carry, except a retry camera that it does not open; a retry that opens a
    # camera of a running group clears its entry
    closed_failures: dict = field(default_factory=dict)
    restore_records: dict = field(default_factory=dict)  # unix-capture.md 4.7 [NYT6]: from a group to the next
    # unix-capture.md 4.7.1 [HQE5]: the folder of the restore files. None (certify, the tests): no file is read or written.
    restore_store: object = None
    camera_groups: dict[CameraGroupIdString, CameraGroup] = field(default_factory=dict)
    camera_group_framerate_subscriptions: dict[CameraGroupIdString, TopicSubscriptionQueue] = field(
        default_factory=dict
    )
    _log_capture_times: bool = False  # capture-timings.md 2: the one switch of the app
    device_changes: int = 0  # windows-capture.md 7.6 item 5: the device notifications so far
    detected_changes: int | None = None  # 7.6 item 5: device_changes at the start of the last detection
    detect_lock: object = field(default_factory=asyncio.Lock)  # 7.6 item 12: one detection at a time
    hung_camera_ids: set = field(default_factory=set)  # 7.6 item 16: a mode read hung; for the life of the server
    # 7.6 item 19 [31CX 6]: each group holds this same set object (`fall_back` reads it): change it only in place,
    # never assign a new set (T-CAP-268)
    released_camera_ids: set = field(default_factory=set)  # 7.6 item 18: a hung camera that was unplugged; still held
    opening_camera_ids: set = field(default_factory=set)  # 7.6 item 17 [31CX 6]: the cameras that an apply opens now
    # certify.md 2.5.1 [U Q1603, Q1615]: the gate of an unchecked model. A host sets it only when its screen shows the
    # pop-up; the certify session child keeps False
    ask_unchecked: bool = False
    not_now_models: set = field(default_factory=set)  # 2.5.1 item 6: (USB id, product text); a restart empties it
    _teardowns: set = field(default_factory=set)  # the teardown closes of failed starts that run [ADR-5XBK]

    @property
    def log_capture_times(self) -> bool:
        return self._log_capture_times

    def set_log_capture_times(self, on: bool) -> None:
        """capture-timings.md 2 items 2 to 5: write the switch into each status of each group. The kept summaries go
        at each change; each camera applies the change at its next publish."""
        self._log_capture_times = bool(on)
        for group in list(self.camera_groups.values()):
            self._write_switch(group)
            group.camera_timings = {}

    def _write_switch(self, group) -> None:
        cameras = group.cameras
        statuses = {**cameras.removed_statuses, **cameras.orchestrator.camera_statuses}
        for status in statuses.values():
            status.log_capture_times.value = self._log_capture_times

    def capture_timings(self) -> dict:
        """capture-timings.md 6.3: the newest summary of each camera of each open group, at most 3 s old. It reads no
        ring, never raises for a missing camera, and is safe from any thread of the main process."""
        summaries = []
        if self._log_capture_times:
            now = capture_timings.main_clock_ns()
            for group in list(self.camera_groups.values()):
                if group._closing:
                    continue
                summaries.extend(summary for summary, received_ns in group.camera_timings.values()
                                 if now - received_ns <= capture_timings.MAX_AGE_NS)
        return {"version": capture_timings.VERSION, "log_capture_times": self._log_capture_times,
                "summaries": summaries}

    async def create_and_start_camera_group(self, camera_configs: CameraConfigs) -> CameraGroup:
        """Create a camera group with the provided configuration settings."""
        self._gate(camera_configs, None, None, ())  # certify.md 2.5.1 item 2
        camera_group, _ = await self._create_and_start(camera_configs)
        camera_group.request_runs = False
        return camera_group

    def _restore_identities(self, camera_ids) -> dict:
        """4.7.1: the identity of the restore file of each camera; a camera with no record in memory takes the entry
        of its file. For a new group and for a camera that joins a running group (windows-capture.md 11.3)."""
        if self.restore_store is None:
            return {}
        salt = restore_files.salt_of(self.restore_store)  # the main process only: a camera process gets its key
        identities = {camera_id: restore_files.identity(self.detected_cameras.get(camera_id), salt=salt)
                      for camera_id in camera_ids}
        missing = [camera_id for camera_id in camera_ids if not self.restore_records.get(camera_id)]
        self.restore_records.update(restore_files.read_entries(self.restore_store, missing, self.detected_cameras,
                                                               identities))
        return identities

    async def _create_and_start(self, camera_configs: CameraConfigs, extra_spares: int = 0) -> tuple:
        identities = self._restore_identities(list(camera_configs))
        camera_group = CameraGroup.create(
            camera_configs=camera_configs,
            heartbeat_timestamp=self.worker_registry.heartbeat_timestamp,
            global_kill_flag=self.global_kill_flag,
            worker_registry=self.worker_registry,
            source_factory=self.source_factory,
            restore_records=self.restore_records,
            restore_store=self.restore_store,
            restore_identities=identities,
            closed_failures=self.closed_failures,  # the group writes its failed cameras here at its close (11.3)
            extra_spares=extra_spares,
        )
        self._write_switch(camera_group)  # before the camera processes start (capture-timings.md 2 item 2)
        self.camera_group_framerate_subscriptions[camera_group.id] = (
            camera_group.ipc.pubsub.get_subscription(TopicTypes.FRAMERATE)
        )
        camera_group.hung_camera_ids = self.hung_camera_ids  # the fall back leaves them out (7.6 item 19)
        self.camera_groups[camera_group.id] = camera_group
        camera_group.request_runs = True  # camera-requests.md 2.4a item 7: before the first wait; the caller clears it
        try:
            failures = await self.camera_groups[camera_group.id].start()
        except (Exception, asyncio.CancelledError):  # also a cancel (2.4a item 7) [ADR-5XBK]: the cancel goes on
            logger.error(f"Camera group {camera_group.id} failed to start, tearing it down")
            # Shielded: a second cancel (anyio repeats it at the server end) must not cut the close, else its `finally`
            # closes the rings while the joins still run. The group stays listed, so its cameras stay held, until then.
            close = asyncio.ensure_future(camera_group.close())
            self._teardowns.add(close)
            close.add_done_callback(self._teardowns.discard)
            close.add_done_callback(lambda done: self._forget_failed_start(camera_group, done))
            with suppress(Exception):  # `_forget_failed_start` logs it; the start error goes to the caller
                await asyncio.shield(close)
            raise

        logger.info(
            f"Creating camera group with ID: {camera_group.id} "
            f"and cameras: {camera_group.camera_ids}"
        )
        return camera_group, failures

    def _forget_failed_start(self, camera_group: CameraGroup, close: asyncio.Future) -> None:
        """[ADR-GN2W] item 8: a close that raised or was cancelled keeps the group listed and held, with its flag set;
        a later close tries again."""
        if close.cancelled() or close.exception() is not None:
            logger.error(f"Error closing failed camera group {camera_group.id}: "
                         f"{'cancelled' if close.cancelled() else close.exception()}")
            return
        self.camera_groups.pop(camera_group.id, None)  # a close of all groups can have removed it first
        self.camera_group_framerate_subscriptions.pop(camera_group.id, None)

    async def create_or_update_camera_group(self, camera_configs: CameraConfigs, retry=(), carry: bool = False,
                                            unchecked: str | None = None,
                                            not_now_models=()) -> tuple[CameraGroup, dict, list]:
        """One change of the cameras at a time (camera-requests.md 2.4a item 7) [ADR-1T0S]: the request sets
        `request_runs` of its group with no wait after its whole-request check, and this call clears it at the end.
        `retry`: `retry_camera_ids`, the failed or dead cameras that the request opens again (windows-capture.md 8.3).
        `unchecked`, `not_now_models`: "Not now" of the gate (certify.md 2.5.1 item 5)."""
        with ExitStack() as flags:  # each flag of this request is cleared on each exit
            return await self._create_or_update(camera_configs, flags, retry, carry, unchecked, not_now_models)

    async def _create_or_update(self, camera_configs: CameraConfigs, flags: ExitStack,
                                retry=(), carry: bool = False, unchecked: str | None = None,
                                not_now_models=()) -> tuple[CameraGroup, dict, list]:
        """Check the request as a whole (8.3), then apply it to each camera on its own (U10).

        Return the group, the failure object of each camera that failed (8.4) and the warnings (11.3).
        Raise `RequestRefused` (422 or 409) before any change.
        """
        clamped, camera_configs = _clamp(camera_configs)
        camera_groups = self._get_configs_by_group(camera_configs)
        if len(camera_groups) > 1:
            raise NotImplementedError("Cannot update multiple camera groups at once (yet).")
        camera_group = self.get_camera_group(next(iter(camera_groups))) if camera_groups else None
        # 2.4a item 7 [Z7F3], windows-capture.md 7.6 item 19 [K9S3 6]: the 409 checks and the flag before any wait, and
        # its clear registered in the same step after the check: a clear registered before it would let a refused
        # request clear the flag of the request that runs
        if camera_group is None:  # no group yet, so no group flag
            if self.creating:
                raise RequestRefused(409, REQUEST_RUNS)
            self.creating = True
            flags.callback(setattr, self, "creating", False)
        else:
            _check_busy(camera_group)
            camera_group.request_runs = True  # a record start refuses from now on (`_start_recording`)
            flags.callback(setattr, camera_group, "request_runs", False)
        closes = self.closes
        opening = set()
        flags.callback(lambda: self.opening_camera_ids.difference_update(opening))
        # 7.6 items 12, 17 [U Q1166] [31CX 6]: the lock also with no detection, so a detection that runs ends before a
        # camera opens, and each later one holds the cameras of this request until it ends
        async with self.detect_lock:
            if any(camera_id not in self.detected_cameras for camera_id, config in camera_configs.items()
                   if config.use_this_camera):
                # 7.1, U17: the check needs the detection data, also to refuse a virtual camera (ADR-PDD3 W5); 7.6
                # item 19 [U Q1158]: with the stored result and the hold, and the hang rule of item 16
                self.detected_cameras = {camera.camera_id: camera for camera in await self.detect_cameras(
                    detect_available_cameras, known=self.detected_cameras)}
            opening.update(camera_id for camera_id, config in camera_configs.items() if config.use_this_camera)
            self.opening_camera_ids |= opening
        if self.closes != closes:  # a close came during the wait or the detection: it ends this change (2.4a item 7)
            raise RequestRefused(409, CLOSED_DURING_REQUEST)
        # after the detection: it can add a hung camera (`_hold_hung`), which this request must not open
        hung, camera_configs = _hung(camera_configs, self.hung_camera_ids)
        if camera_group is not None:
            camera_group.adopt_search_results()
            # 1.8 [U Q1711]: a tick (the select of a camera that is not in the group) of a replugged camera retries it
            retry = (*retry, *sorted(camera_id for camera_id, config in camera_configs.items()
                                     if config.use_this_camera and camera_id in self.replugged_ids
                                     and camera_id not in camera_group.configs and camera_id not in retry))
        warnings, rates_known = self._check_request(camera_configs, camera_group, retry, carry)
        self._gate(camera_configs, camera_group, unchecked, not_now_models)  # certify.md 2.5.1 item 2: before any open
        # 1.8 [U Q1711]: each open attempt ends both marks: a retry, a select, a create (not a carried camera)
        attempts = set(retry) | {camera_id for camera_id, config in camera_configs.items() if config.use_this_camera
                                 and (camera_group.configs if camera_group is not None else
                                      (self.closed_failures if carry else {})).get(camera_id) is None}
        self.gone_ids -= attempts
        self.replugged_ids -= attempts
        # 7.6 item 18: an attempt to open a released camera is the act of the user that reads it
        self.released_camera_ids -= {camera_id for camera_id, config in camera_configs.items() if config.use_this_camera}
        before, counts = {}, {}  # camera-requests.md 2.4a [ADR-1T0S]: for the fall back to 30 fps
        if camera_group is not None:  # camera-requests.md 1.5 [AC5B]: each apply request of the user clears them
            camera_group.clear_group_warnings()
            camera_group.fall_back_armed = None
            camera_group.request_count += 1  # 2.4a item 7: a fall back of an earlier request does not run
            before = dict(camera_group.configs)
            counts = {camera_id: status.search_count.value for camera_id, status in {
                **camera_group.cameras.orchestrator.camera_statuses, **camera_group.cameras.removed_statuses}.items()}
        started = datetime.now(timezone.utc)
        carried = {}  # 11.3 [U Q1078]: the cameras that a carry puts into the new group, failed, never started
        if camera_group is None:
            camera_group, failures, carried = await self._create_with_carry(camera_configs, retry, carry, flags)
        else:
            new = [camera_id for camera_id, config in camera_configs.items() if config.use_this_camera  # 11.3
                   and camera_id not in camera_group.configs and camera_id not in camera_group.cameras.removed_statuses]
            camera_group.cameras.restore_identities.update(self._restore_identities(new))
            failures, change_warnings = await camera_group.apply(camera_configs, retry)
            warnings += change_warnings
        # [Z7F3]: a failed camera that the request left alone is in the answer, but it is no failure of this request
        kept = {camera_id for item in warnings if item["kind"] == "camera_not_retried" for camera_id in item["camera_ids"]}
        kept |= set(carried)  # a carried camera takes no part in the fall back or the start_failure text [U Q1078]
        for item in clamped + hung:  # the main process owns it (camera-requests.md 1.5)
            logger.warning(item["text"])
            warnings.append(item)
            camera_group.add_group_warning(item)
        failures, fallback_warnings = await _fall_back_at_60(camera_group, camera_configs, failures, kept, before, counts)
        warnings += fallback_warnings
        new = {camera_id: failure for camera_id, failure in failures.items() if camera_id not in kept}
        if new:
            # One explanation of the failed start, where it adds a cause to the reasons (port from sfn26)
            # Review item 4: the device list only (no camera is activated); the links of the detection before
            links = {camera_id: getattr(device, "usb_link", "unknown") for camera_id, device in self.detected_cameras.items()}
            text = await asyncio.to_thread(describe_start_failure, new, camera_configs, started,
                                           lambda: detect_available_cameras(modes=False), links)
            if text:
                item = dict(kind="start_failure", camera_ids=sorted(new), text=text)
                warnings.append(item)
                logger.warning(text)
                camera_group.add_group_warning(item)  # the main process owns it (camera-requests.md 1.5)
        if not rates_known:
            # agent 56, ADR-PDD3 W3: different real rates after the open give a warning item and a log record
            rates = {camera_id: config.framerate for camera_id, config in camera_group.configs.items()
                     if config.framerate > 0 and camera_id not in failures}
            text = mixed_rate_text(rates) if rates else None
            if text:
                warnings.append(dict(kind="mixed_rate", camera_ids=sorted(rates), text=text))
                logger.warning(text)
        return camera_group, failures, warnings

    async def _create_with_carry(self, camera_configs: CameraConfigs, retry, carry: bool,
                                 flags: ExitStack) -> tuple[CameraGroup, dict, dict]:
        """Create and start the new group, with the cameras of the memory of the closed group carried in failed (11.3).
        Return the group, the failure object of each camera, and the carried cameras."""
        selected ={camera_id: config for camera_id, config in camera_configs.items() if config.use_this_camera}
        # 11.3 [U Q1078]: the server's memory of the closed group decides which cameras stay failed
        # A camera of the memory that the request does not select is carried in the unselect state (8.3).
        seen = dict(self.closed_failures)
        carried = {camera_id: (selected.get(camera_id), *failed) for camera_id, failed in seen.items()
                   if carry and camera_id not in retry}
        camera_group, failures = await self._create_and_start(
            {camera_id: config for camera_id, config in selected.items() if camera_id not in carried},
            extra_spares=len(carried))  # 4 places stay for new cameras [U Q1080]
        # `_create_and_start` set `request_runs`; a start whose teardown close failed keeps it (ADR-GN2W item 8)
        flags.callback(setattr, camera_group, "request_runs", False)
        if carried:
            camera_group.cameras.restore_identities.update(self._restore_identities(list(carried)))  # 4.7.1
            failures.update(camera_group.carry_failed(carried))
        # [ADR-GN2W]: after the carry, so a start or a carry that raised keeps the memory; only the entries that
        # this create saw, so an entry that a close wrote during the start stays
        for camera_id, entry in seen.items():
            if carry and camera_id in retry and camera_id not in selected:
                continue  # 11.3: a carry keeps a retry camera that it does not open; a Connect clears all
            if self.closed_failures.get(camera_id) is entry:
                del self.closed_failures[camera_id]
        return camera_group, failures, carried

    def refresh_checked(self) -> None:
        """certify.md 2.5.1 item 7 [U Q1603]: mark each stored detected camera again from the record and the evidence
        file, with the product text that its detection kept. It reads no camera and no device."""
        mark_devices(list(self.detected_cameras.values()), product=lambda device: device.product)

    def unchecked_refusal(self, camera_configs: CameraConfigs, unchecked: str | None = None,
                          not_now_models=()) -> dict | None:
        """certify.md 2.5.1 item 8: the detail of the 409 of the gate for these configs and the open group, or None.
        It keeps no model and opens no camera."""
        group = next(iter(self.camera_groups.values()), None)
        return self._refused(camera_configs, group, unchecked, not_now_models)[0]

    def _gate(self, camera_configs: CameraConfigs, camera_group: CameraGroup | None, unchecked: str | None,
              not_now_models) -> None:
        """certify.md 2.5.1 items 3 to 6: keep the models that "Not now" admits, then refuse each other one."""
        detail, admitted = self._refused(camera_configs, camera_group, unchecked, not_now_models)
        self.not_now_models |= admitted
        if detail is not None:
            raise RequestRefused(409, detail)

    def _refused(self, camera_configs: CameraConfigs, camera_group: CameraGroup | None, unchecked: str | None,
                 not_now_models) -> tuple[dict | None, set]:
        """2.5.1 items 3 to 5: (the detail of the 409 or None, the models of the request that "Not now" admits)."""
        if unchecked not in (None, NOT_NOW):
            raise RequestRefused(422, f"unchecked takes only the value {NOT_NOW!r}")
        if not self.ask_unchecked:
            return None, set()
        self.refresh_checked()
        adds = {camera_id for camera_id, config in camera_configs.items() if config.use_this_camera}
        if camera_group is not None:  # item 3: a camera of the group, also an unselected one, is not examined
            adds -= set(camera_group.configs) | set(camera_group.cameras.removed_statuses)
        found = {}
        for camera_id, device in self.detected_cameras.items():
            if camera_id in adds and _unchecked(device):  # the apply removed each hung camera
                found.setdefault(_model(device), []).append(device)
        named = {(item["device"], item.get("product")) for item in not_now_models} if unchecked == NOT_NOW else set()
        admitted = set(found) & named
        refused = {key: devices for key, devices in found.items() if key not in self.not_now_models | admitted}
        if not refused:
            return None, admitted
        models = [dict(device=key, product=product, name=_name(devices[0]),
                       camera_ids=[device.camera_id for device in devices])
                  for (key, product), devices in refused.items()]
        return {"code": "camera-unchecked", "models": models,
                "message": UNCHECKED_TEXT.format(", ".join(item["name"] for item in models))}, admitted

    def unchecked_models(self) -> list[dict]:
        """host-api.md 6b: one item for each unchecked model of the stored detection, with the certify label of its
        first camera (certify.md 3.1) from the product text that the detection kept. It reads no device."""
        items = {}
        for label, device, _ in identity.camera_units(list(self.detected_cameras.values()), identity.system_backend(),
                                                       (), product_of=lambda camera: camera.product):
            if not _unchecked(device):
                continue
            key = _model(device)
            item = items.setdefault(key, dict(device=key[0], product=key[1], name=_name(device), label=label,
                                              camera_ids=[], not_now=key in self.not_now_models))
            item["camera_ids"].append(device.camera_id)
        return list(items.values())

    def camera_ids_for_labels(self, labels) -> set:
        """host-api.md 6b [U Q1604]: the fallback (a) when certify gave no IDs. Each camera of the model of each label
        in the stored detection and in a new device list with no activation; for a model in neither list, each camera
        of its USB id; `None`, each camera that is not virtual. The device list runs a child on Windows: call this off
        the event loop."""
        devices = list(self.detected_cameras.values())
        try:
            devices += detect_available_cameras(modes=False)
        except Exception as error:  # the stored detection still names the cameras
            logger.error(f"The device list for the held cameras failed: {error!r}")
        devices = [device for device in devices if not device.virtual]
        if labels is None:
            return {device.camera_id for device in devices}
        found = set()
        for label in labels:
            match = LABEL.fullmatch(label) if isinstance(label, str) else None
            if match is None:  # a label of no known form names no model: hold each camera (fail closed)
                return {device.camera_id for device in devices}
            model, (backend, vendor, product) = identity.model_of(label), match.groups()
            same = {device.camera_id for device in devices
                    if identity.model_name(backend, device.vendor_id, device.product_id, device.product) == model}
            if not same:
                usb = f"{vendor}:{product}" if vendor else None
                same = {device.camera_id for device in devices if identity.device_key(device) == usb}
            found |= same
        return found

    def _stays_failed(self, camera_group: CameraGroup | None, retry, carry: bool) -> set:
        """The cameras that are `failed` or `dead` after a request with this retry list and carry flag (8.3, 11.3)."""
        if camera_group is None:  # a create: only a carry keeps the cameras of the memory failed
            failed = set(self.closed_failures) if carry else set()
        else:
            statuses = camera_group.cameras.orchestrator.camera_statuses
            failed = {camera_id for camera_id, status in list(statuses.items()) if status.state in FAILED_STATES}
            failed |= set(camera_group.cameras.removed_failed)
        return failed - set(retry)

    def _check_request(self, camera_configs: CameraConfigs, camera_group: CameraGroup | None, retry=(),
                       carry: bool = False) -> tuple[list, bool]:
        """The whole-request check of 8.3: 422 by content (7.5, U11), then 409 by the camera states.

        A camera of the group that the request does not name counts with its current config.
        Return the warnings and whether the mode rates came from the detection data.
        """
        effective = dict(camera_group.configs) if camera_group is not None else {}
        effective.update(camera_configs)
        selected = {camera_id: config for camera_id, config in effective.items() if config.use_this_camera}
        if camera_group is None and not selected:
            raise RequestRefused(422, "The request selects no camera")
        problems = [f"camera {camera_id}: {NO_FLOOR_MODE}" for camera_id, config in selected.items()
                    if config.framerate not in (-1, 0) and config.framerate < FLOOR_FPS - 0.5]  # agent 55
        refused = {camera_id for camera_id, config in selected.items()  # 22.2 [YQN1 9]: the size floor
                   if not size_at_floor(config.resolution.width, config.resolution.height)}
        problems += [f"camera {camera_id}: {small_request_text(selected[camera_id].resolution.width, selected[camera_id].resolution.height)}"
                     for camera_id in refused]
        # camera-requests.md 8.1: camera_index stays unique among the cameras that can stream after the request. A
        # failed or dead camera that it does not retry keeps an old number: an unplug moves the numbers of the
        # cameras after it in the device list, so another camera can get that number (the retest of 2026-12-16)
        stays_failed = self._stays_failed(camera_group, retry, carry)
        by_number = {}
        for camera_id, config in selected.items():
            if camera_id in stays_failed:
                continue
            by_number.setdefault(config.camera_index, []).append(camera_id)
        problems += [" and ".join(f"camera {camera_id}" for camera_id in ids) + f" have the same camera number {number}"
                     for number, ids in by_number.items() if len(ids) > 1]
        infos = {camera_id: self.detected_cameras.get(camera_id) for camera_id in selected}
        problems += [f"camera {camera_id} is a virtual camera; virtual cameras cannot be selected"
                     for camera_id, info in infos.items() if info is not None and info.virtual]  # ADR-PDD3 W5
        # 7.5: the modes were read and none is at the floor (an unread list is also []); 22.2 [Q807]: a raw mode counts
        unusable = {camera_id: info for camera_id, info in infos.items()
                    if info is not None and info.modes_read and not info.supported_modes
                    and not any(mode.selectable for mode in info.capture_modes)}
        for camera_id, info in unusable.items():  # 22.2 [YQN1 9]: a camera with a mode below the size floor names it
            small = any(not size_at_floor(mode.width, mode.height) for mode in info.capture_modes)
            problems.append(f"camera {camera_id} {NO_USABLE_MODE}" if small else f"camera {camera_id}: {NO_FLOOR_MODE}")
        refused |= set(unusable)
        rates_known = bool(selected) and all(info is not None and (info.capture_modes or info.supported_modes)
                                             for info in infos.values())
        warnings = []
        if rates_known:  # ADR-HP7D item 2: the mode rates that 7.5 gives from the detection data
            rates = {}
            for camera_id, config in selected.items():
                if camera_id in refused:  # its reason is in the problems already
                    continue
                info = infos[camera_id]
                # 7.5 [agent 20], 22.2 [V1, N72V 3]: the full native list where detection has it
                native = (native_from_capture_modes(info.capture_modes) if info.capture_modes
                          else native_from_supported(info.supported_modes))
                try:
                    rates[camera_id] = choose_mode(native, _request(camera_id, config)).fps
                except CaptureFailure as failure:
                    problems.append(f"camera {camera_id}: {failure.reason}")
            if not problems and rates:
                problem = group_rate_problem(rates)
                if problem:
                    problems.append(problem)
                elif text := mixed_rate_text(rates):  # U15: 29.97 with 30 is allowed, with a warning
                    warnings.append(dict(kind="mixed_rate", camera_ids=sorted(rates), text=text))
        else:  # agent 56: the requested rates must be all equal or all auto
            requested = [config.framerate for config in selected.values()]
            autos = [rate in (-1, 0) for rate in requested]
            if not all(autos) and (any(autos) or not all(rates_equal(rate, requested[0]) for rate in requested)):
                problems.append("all cameras of a group must request one frame rate, or each 'auto': "
                                + ", ".join(f"camera {camera_id} {config.framerate:g}"
                                            for camera_id, config in selected.items()))
        if problems:  # one text once: the size floor and the mode choice can give the same reason [YQN1 3]
            raise RequestRefused(422, "; ".join(dict.fromkeys(problems)))
        if camera_group is not None:  # the 409 checks of the take and of `request_runs` ran before (`_check_busy`)
            statuses = camera_group.cameras.orchestrator.camera_statuses
            blocked =[f"camera {camera_id} is {statuses[camera_id].state}"
                       for camera_id, config in camera_configs.items()
                       if camera_id in camera_group.configs
                       and (statuses[camera_id].state in NO_CHANGE_STATES
                            or statuses[camera_id].search_requested.value)  # [GEH0]: a search is asked for
                       and config.use_this_camera and not same_config(config, camera_group.configs[camera_id])]
            if blocked:  # agent 45
                raise RequestRefused(409, "A camera cannot take a changed config while it starts or sets its exposure: "
                                     + "; ".join(blocked))
        for item in warnings:
            logger.warning(item["text"])
        return warnings, rates_known

    async def search_exposure(self, camera_ids: list | None = None) -> dict:
        """`POST /camera/group/exposure/auto` (camera-requests.md 1.5) [B18]: with no IDs each selected camera that
        streams, else the named cameras. 409 and 422 by the rules of 1.5; a camera that does not stream is named in
        `not_streaming`."""
        if not self.camera_groups:
            raise RequestRefused(409, "No camera group runs")
        group = next(iter(self.camera_groups.values()))
        statuses = group.cameras.orchestrator.camera_statuses
        unknown = [camera_id for camera_id in camera_ids or () if camera_id not in group.configs]
        if unknown:
            raise RequestRefused(422, "These cameras are not selected: " + ", ".join(unknown))
        if group.take_busy or any(status.recording_in_progress.value for status in list(statuses.values())):
            raise RequestRefused(409, "A recording runs: the exposure cannot change")  # D36, 1.1 [G4]
        blocked = [f"camera {camera_id} is {status.state}" for camera_id, status in list(statuses.items())
                   if status.state in NO_CHANGE_STATES]
        if self.searching or blocked or group.request_runs:  # 1.5; 2.4a item 7 [ADR-1T0S]: a change of the cameras runs
            raise RequestRefused(409, "An exposure search cannot start now: " + "; ".join(
                blocked + ([REQUEST_RUNS] if group.request_runs else []) or ["a search runs"]))
        named = list(camera_ids or group.configs)
        opencv = [camera_id for camera_id in named if statuses[camera_id].info_dict().get("searches") is False]
        if opencv and (camera_ids or len(opencv) == len(named)):  # 1.7 [K2]: the button skips them when others can
            raise RequestRefused(422, "the exposure search does not run on the OpenCV source of this system: "
                                 + ", ".join(opencv))
        lacking = {camera_id: item for camera_id in named for item in statuses[camera_id].warning_items(
            "camera_warnings") if item["kind"] == "no_manual_exposure"}  # 1.9 [K3]: skipped
        streaming = [camera_id for camera_id in named if camera_id not in opencv and camera_id not in lacking
                     and statuses[camera_id].state in SEARCHABLE_STATES]
        self.searching = True
        group.fall_back_armed = None  # 2.4a item 5 [ADR-1T0S]: a search on request is not a request at 60 fps
        try:
            response = await group.search_exposure(streaming)
        finally:
            self.searching = False
        response["not_streaming"] = [camera_id for camera_id in named if camera_id not in opencv
                                     and camera_id not in lacking and camera_id not in streaming]
        response["warnings"] += list(lacking.values())
        return response

    def get_camera_group(self, camera_group_id: CameraGroupIdString) -> CameraGroup:
        """Retrieve a camera group by its ID."""
        if camera_group_id not in self.camera_groups:
            raise ValueError(f"Camera group with ID {camera_group_id} does not exist.")
        return self.camera_groups[camera_group_id]

    def _get_configs_by_group(
        self, camera_configs: CameraConfigs
    ) -> dict[CameraGroupIdString, CameraConfigs]:
        configs_by_group: dict[CameraGroupIdString, CameraConfigs] = {}
        for camera_group in self.camera_groups.values():
            configs_by_group[camera_group.id] = {}
            for camera_id, camera_config in camera_configs.items():
                if camera_id in camera_group.camera_ids:
                    configs_by_group[camera_group.id][camera_id] = camera_config
        return configs_by_group

    async def close_all_camera_groups(self) -> None:
        """Close all camera groups."""
        self.closes += 1
        if not self.camera_groups:
            logger.warning("No camera groups to close.")
            return  # `closing` stays False: else the payloads stay empty after a close with no group (sfn26)
        self.closing += 1
        try:
            # sfn26 43e2b968a: a group whose close raises stays listed, so that a retry closes it. host-api.md 6: each
            # group closes also after an earlier group raised; then one CamerasNotClosed names each camera
            failures: dict = {}
            texts = []
            for camera_group_id in list(self.camera_groups):
                group = self.camera_groups.get(camera_group_id)
                if group is None:  # a second close, or the teardown of a failed start, removed it first
                    continue
                try:
                    await group.await_take_end()  # recorder.md 9.1 item 3: a shielded start or stop ends first
                    rings = await group.close()
                except Exception as error:
                    texts.append(f"camera group {camera_group_id}: {error}")
                    logger.error(f"Camera group {camera_group_id} did not close: {error}")
                    named = error.failures if isinstance(error, CamerasNotClosed) else {
                        camera_id: f"{type(error).__name__}: {error}" for camera_id in failure_keys(group)}
                    for camera_id, text in (named or {f"group:{camera_group_id}": f"{type(error).__name__}: {error}"}).items():
                        add_failure(failures, camera_id, text)
                    continue
                if isinstance(rings, dict) and rings:  # the processes ended: the group goes; the result names its rings
                    texts.append(f"camera group {camera_group_id}: rings did not close: {rings}")
                    for camera_id, text in rings.items():
                        add_failure(failures, camera_id, text)
                self.closed_diagnostics.update({camera_id: group.diagnostics(camera_id) for camera_id in group.camera_ids})
                self.camera_groups.pop(camera_group_id, None)
                self.camera_group_framerate_subscriptions.pop(camera_group_id, None)
                logger.info(f"Closed camera group ID: {camera_group_id}")
            if texts:
                raise CamerasNotClosed(failures, "; ".join(texts))
        finally:
            self.closing -= 1

    async def start_recording_all_groups(self, recording_info: RecordingInfo) -> list:
        """Start recording for all camera groups. Return the warnings of 11.3."""
        if self.closing:  # recorder.md 9.1 item 7: the close of the groups runs (also the background close of /shutdown)
            raise RequestRefused(409, CLOSING_REFUSED)
        warnings = []
        for camera_group in self.camera_groups.values():
            warnings += await camera_group.start_recording(recording_info=recording_info,
                                                           devices=self.detected_cameras)
            logger.info(f"Started recording for camera group ID: {camera_group.id}")
        return warnings

    async def stop_recording_all_groups(self) -> list[TakeSummary]:
        """Stop recording for all camera groups."""
        results: list[TakeSummary] = []
        for camera_group in self.camera_groups.values():
            results.append(await camera_group.stop_recording())
            logger.info(f"Stopped recording for camera group ID: {camera_group.id}")
        return results

    def find_camera_group_by_camera_ids(
        self, camera_ids: list[CameraIdString]
    ) -> CameraGroup | None:
        """Find a camera group that contains all the specified camera IDs."""
        for camera_group in self.camera_groups.values():
            if all(camera_id in camera_group.camera_ids for camera_id in camera_ids):
                return camera_group
        return None

    def diagnostics(self) -> dict:
        """`{camera_id: dict}` of each camera of each group, the full newest dict (unix-capture.md 4.2 item 2). A
        closed group keeps its last dicts here until a later group has the camera: certify reads the restore
        keys of the close (F4)."""
        live = {camera_id: group.diagnostics(camera_id) for group in list(self.camera_groups.values())
                for camera_id in group.camera_ids}
        return {**self.closed_diagnostics, **live}

    def device_changed(self, removed: frozenset = frozenset()) -> None:
        """A camera was plugged in or out (windows-capture.md 7.6 item 5): only the count changes, no camera opens.
        `removed`: the lower-case links of the removals; a hung camera among them becomes eligible (item 18)."""
        self.device_changes += 1
        camera_ids = {CameraDeviceInfo(index=0, name="", path=link).camera_id for link in removed}
        self._release(camera_ids)
        self.gone_ids |= camera_ids  # [U Q1711]: the OS reported the removal

    def _release(self, camera_ids: set) -> None:
        """7.6 item 18: a hung camera that was unplugged moves to `released_camera_ids`; it stays held."""
        camera_ids = self.hung_camera_ids & set(camera_ids)
        self.hung_camera_ids -= camera_ids
        self.released_camera_ids |= camera_ids

    async def detect_cameras(self, detect: Callable, *, known: dict | None = None, hold_all: bool = True,
                             retry_after_s: float | int | None = None, **options) -> list:
        """The passes of one detection; the caller holds `detect_lock` (7.6 items 12, 14, 16 to 18). `hold_all`
        False (a Detect of the user): only the hung and the open cameras are held. `retry_after_s` (a rescan): one more read of a new camera
        whose read failed. A first hang holds that camera and runs one more pass; a second hang raises. A Detect also
        holds each open camera and passes its stored row (Q1165); the hold of a pass is the state at its start."""
        hung = retried = False
        while True:
            hold = self.held_camera_ids() if hold_all else self.hung_camera_ids | self.open_camera_ids()
            if not hold_all:
                known = {camera_id: camera for camera_id, camera in self.detected_cameras.items()
                         if camera_id in hold - self.hung_camera_ids} or None
            work = asyncio.ensure_future(asyncio.to_thread(detect, known=known, hold=hold, **options))
            try:
                cameras = await asyncio.shield(work)
            except asyncio.CancelledError:  # [31CX 2]: the thread still runs; its hang still counts
                work.add_done_callback(lambda done: done.cancelled() or self._hold_hung(done.exception()))
                raise
            except CaptureFailure as failure:
                camera_id = self._hold_hung(failure)
                if not camera_id or hung:
                    raise
                hung = True
                continue
            if retry_after_s is not None and not retried and any(
                    camera.needs_detect and camera.camera_id not in hold for camera in cameras):
                retried = True
                await asyncio.sleep(retry_after_s)
                known = {camera.camera_id: camera for camera in cameras}
                continue
            break
        self._release(self.hung_camera_ids - {camera.camera_id for camera in cameras})
        self._note_replugs(cameras)
        if not hold_all:  # a Detect read it: an act of the user (item 18)
            self.released_camera_ids -= {camera.camera_id for camera in cameras if camera.modes_read}
        for camera in cameras:
            camera.hung = camera.camera_id in self.hung_camera_ids
            camera.needs_detect = camera.needs_detect and hold_all  # item 17: a Detect cannot read an open camera
        return cameras

    def _note_replugs(self, cameras: list) -> None:
        """camera-requests.md 1.8 [U Q1711]: after a detection that completed, a real camera of the last result that it
        does not list is gone; a gone camera that it lists is replugged. A held camera is listed, so a camera that never
        left USB gets no mark; a detection that raised marks nothing."""
        listed = {camera.camera_id for camera in cameras}
        self.gone_ids |= {camera_id for camera_id, camera in self.detected_cameras.items()
                          if camera_id not in listed and not camera.virtual}
        self.replugged_ids |= self.gone_ids & listed
        self.gone_ids -= listed

    def _hold_hung(self, error) -> str | None:
        """7.6 item 16: the camera of a hang goes into `hung_camera_ids` (also out of the released set)."""
        camera_id = getattr(error, "hung_camera_id", None)
        if camera_id:
            self.hold_hung({camera_id})
        return camera_id

    def hold_hung(self, camera_ids) -> None:
        """host-api.md 6b, 7.6 items 16, 18 [U Q1604]: each camera goes into `hung_camera_ids` and out of
        `released_camera_ids`, in place: each group holds the same set (T-CAP-268)."""
        self.hung_camera_ids.update(camera_ids)
        self.released_camera_ids.difference_update(camera_ids)

    def open_camera_ids(self) -> set:
        """7.6 item 17 [U Q1165, Q1614]: the cameras that no detection reads: each camera of a group that is not `failed`
        or `dead` (also one that starts), each camera whose process still runs (also an unselected or a dead one), each
        camera whose old process that a restart could not end still runs (8.3), and each camera that an apply opens
        now."""
        cameras = set(self.opening_camera_ids)
        for group in list(self.camera_groups.values()):
            cameras |= {camera_id for camera_id, status in list(group.cameras.orchestrator.camera_statuses.items())
                        if status.state not in FAILED_STATES}
            cameras |= {lost.camera_id for lost in list(group.cameras.lost_workers) if lost.worker.is_alive()}
            workers = {**group.cameras.camera_workers, **group.cameras.removed_workers}
            cameras |= {camera_id for camera_id, holder in list(workers.items()) if holder.worker.is_alive()}
        return cameras

    def wedged_camera_ids(self) -> dict:
        """host-api.md 6a [ADR-GN2W]: {camera_id: {"code", "name"}} of each camera whose failure blocks (windows-capture.md
        11.3): the memory, also after a close, and each failed, dead or unselected camera of an open group. The memory
        comes first. "name": the name of its config when it is not the default, else the detected name, else ""."""
        found = {}

        def add(camera_id, failure, config=None):
            if camera_id in found or not blocks(failure):
                return
            name = config.camera_name if config is not None and config.camera_name != f"Camera-{camera_id}" else ""
            detected = self.detected_cameras.get(camera_id)
            found[camera_id] = {"code": failure.get("code"), "name": name or (detected.name if detected else "")}

        for camera_id, (_, failure) in list(self.closed_failures.items()):
            add(camera_id, failure)
        for group in list(self.camera_groups.values()):
            cameras = group.cameras
            for camera_id, status in list(cameras.orchestrator.camera_statuses.items()):
                if status.state in FAILED_STATES:
                    add(camera_id, memory_failure(status.info_dict()), group.configs.get(camera_id))
            for camera_id, status in list(cameras.removed_statuses.items()):
                add(camera_id, memory_failure(status.info_dict()), group.configs.get(camera_id))
        return found

    def keep_absent_modes(self, before: dict, cameras: list) -> None:
        """7.6 item 13 [ADR-9SG6]: keep the stored row of each held camera with read modes that this detection does not
        list. An unplugged `dead` camera is held, so a rescan does not read it when it comes back; its stored modes,
        copied by item 6 when its USB link is the same, then need no Detect, and the copy activates nothing."""
        listed = {camera.camera_id for camera in cameras}
        held = self.held_camera_ids()
        self.absent_held = {camera_id: row for camera_id, row in {**self.absent_held, **before}.items()
                            if camera_id not in listed and camera_id in held and row.modes_read}

    def held_camera_ids(self) -> set:
        """7.6 item 13: the cameras that a rescan does not activate: each camera of a group (open ones too), each failed
        or dead camera that the session keeps, each camera whose mode read hung or that was released (16, 18), and each
        camera that an apply opens now (17)."""
        held = set(self.closed_failures) | self.hung_camera_ids | self.released_camera_ids | self.opening_camera_ids
        for group in list(self.camera_groups.values()):
            held |= set(group.cameras.removed_failed) | set(group.cameras.orchestrator.camera_statuses)
        return held

    def recording(self) -> bool:
        """A take runs or starts in a group (D36); 7.6 item 15: no rescan then."""
        return any(group.take_busy or any(
            status.recording_in_progress.value for status in list(group.cameras.orchestrator.camera_statuses.values()))
            for group in list(self.camera_groups.values()))

    def to_state_dict(self) -> dict[CameraGroupIdString, dict]:
        """Convert the CameraGroupManager to a serializable state dictionary."""
        return {
            "camera_groups": {
                cg_id: cg.to_state().model_dump() for cg_id, cg in self.camera_groups.items()
            },
            "device_changes": self.device_changes,
            "detected_changes": self.detected_changes,
        }


_CAMERA_GROUP_MANAGER: CameraGroupManager | None = None


def _unchecked(device) -> bool:
    """certify.md 2.5.1: a marked camera that is not virtual, with no row of the record and no `verified` evidence."""
    return markable(device) and not device.virtual and not device.checked and device.evidence != "verified"


def _model(device) -> tuple:
    """certify.md 2.5: the model of a marked camera, (USB id, product text)."""
    return identity.device_key(device), device.product


def _name(device) -> str:
    """certify.md 2.5.1 item 4: the name of the shipped list of 9.4 (rule 1), else the product text, else the name of
    the detection. Never `identity.camera_name`, which reads the firmware."""
    return identity.known_entry(identity.device_key(device), device.product).get("name") or device.product or device.name


def _clamp(camera_configs: CameraConfigs) -> tuple[list, CameraConfigs]:
    """The `exposure_clamped` items, and the configs with each manual exposure above the limit clamped."""
    clamped = [dict(kind="exposure_clamped", camera_ids=[camera_id], control="exposure",  # 1.1, 1.5 [NYT6]
                    text=f"Camera {camera_id}: manual exposure {config.exposure} is above the limit "
                         f"{MAX_MANUAL_EXPOSURE}. The exposure is {MAX_MANUAL_EXPOSURE}.")
               for camera_id, config in camera_configs.items() if config.use_this_camera
               and config.exposure_mode == "MANUAL" and config.exposure > MAX_MANUAL_EXPOSURE]
    camera_configs = {camera_id: config.model_copy(update=dict(exposure=MAX_MANUAL_EXPOSURE))
                      if config.exposure_mode == "MANUAL" and config.exposure > MAX_MANUAL_EXPOSURE else config
                      for camera_id, config in camera_configs.items()}  # sfn26 43e2b968a: the clamp
    return clamped, camera_configs


def _hung(camera_configs: CameraConfigs, hung_camera_ids) -> tuple[list, CameraConfigs]:
    """The `camera_hung` items, and the configs without each selected camera that hung."""
    hung = [dict(kind="camera_hung", camera_ids=[camera_id],  # 7.6 item 19 [U Q1160, Q1617]: never opened
                 text=f"Camera {camera_id} stopped responding: it stays closed. Unplug it and plug it in again, or "
                      f"restart the app.")
            for camera_id, config in camera_configs.items()
            if config.use_this_camera and camera_id in hung_camera_ids]
    camera_configs = {camera_id: config for camera_id, config in camera_configs.items()
                      if not any(camera_id in item["camera_ids"] for item in hung)}
    return hung, camera_configs


async def _fall_back_at_60(camera_group: CameraGroup, camera_configs: CameraConfigs, failures: dict, kept: set,
                           before: dict, counts: dict) -> tuple[dict, list]:
    """2.4: a request at 60 fps falls the group back to the configs from before the request, at 30 fps, one time.
    Return the failures (new after a fall back) and the warnings to add."""
    if not any(config.use_this_camera and abs(config.framerate - 60) <= 0.5 for config in camera_configs.values()):
        return failures, []
    fallback = {camera_id: (before.get(camera_id) or camera_configs.get(camera_id) or config).model_copy(
        update=dict(framerate=30.0)) for camera_id, config in camera_group.configs.items()}
    statuses = camera_group.cameras.orchestrator.camera_statuses
    slow = {camera_id: (statuses[camera_id].info_dict().get("measured_fps"), camera_group.configs[camera_id].exposure,
                        camera_group.mode_rate(camera_id) or camera_group.configs[camera_id].framerate)
            if failure.get("stage") == "rate check" else (None, None, None)  # 2.4a item 4: `set mode`
            for camera_id, failure in failures.items() if camera_id not in kept
            and failure.get("stage") in ("set mode", "rate check") and failure.get("code") not in WEDGE_CODES}
    if not slow:  # a search at 60 fps can still start it: the watch of the group (2.4a item 5)
        camera_group.fall_back_armed = (fallback, counts, camera_group.request_count)
        return failures, []
    failures, fallback_warnings = await camera_group.fall_back(fallback, slow)
    return failures, [item for item in fallback_warnings if not (  # one item for a camera left alone
        item["kind"] == "camera_not_retried" and set(item["camera_ids"]) <= kept)]


def _check_busy(camera_group: CameraGroup) -> None:
    """The 409 checks of an apply request to a group before its flag and its wait (2.4a item 7, D36; windows-capture.md
    7.6 item 19 [K9S3 6]): another change runs, a recording runs, or a take runs or starts."""
    if camera_group._closing:  # 2.4a item 7 [ADR-GN2W]: a group whose close failed stays listed with its flag set
        raise RequestRefused(409, CLOSING)
    if camera_group.request_runs:  # camera-requests.md 2.4a item 7 [ADR-1T0S]
        raise RequestRefused(409, REQUEST_RUNS)
    recording = [camera_id for camera_id, status in list(camera_group.cameras.orchestrator.camera_statuses.items())
                 if status.recording_in_progress.value]
    if recording:  # D36
        raise RequestRefused(409, "A recording runs: no change is possible; recording cameras: " + ", ".join(recording))
    if camera_group.take_busy:  # D36, 1.1 [G4]: also in a record start [GEH0]
        raise RequestRefused(409, "A recording runs or starts: no change is possible")


def _request(camera_id: CameraIdString, config) -> CaptureRequest:
    return CaptureRequest(camera_id=camera_id, width=config.resolution.width, height=config.resolution.height,
                          framerate=config.framerate, capture_fourcc=config.capture_fourcc)


async def close_camera_groups_before_exit() -> dict[str, str]:
    """An exit of the app (the shutdown endpoint, the lifespan end, Ctrl-C) stops a running take through the
    take level (recorder.md 8.1) and closes the camera groups before the kill flag ends the camera
    processes: else the manifest stays `recording` (third review S4, ADR-P5VE). Each wait of the stop and
    of the close has its own limit, so the exit cannot hang. Return {camera_id: error text} of each camera that did
    not close, `{}` when each closed; never raise partway (host-api.md 6, Q1129)."""
    if _CAMERA_GROUP_MANAGER is None or not _CAMERA_GROUP_MANAGER.camera_groups:
        return {}
    groups = list(_CAMERA_GROUP_MANAGER.camera_groups.values())
    try:
        await _CAMERA_GROUP_MANAGER.close_all_camera_groups()
    except CamerasNotClosed as error:  # each failure is logged where it happened
        return error.failures
    except Exception as error:  # host-api.md 6: never an empty result for a failed close
        logger.exception(f"The camera groups could not close before the exit: {error!r}")
        return {camera_id: f"{type(error).__name__}: {error}"
                for group in groups for camera_id in group.camera_ids or [f"group:{group.id}"]}
    return {}


close_camera_groups = close_camera_groups_before_exit  # the name FreeMoCap imports (recorder.md 9.4, Q1102)


def get_or_create_camera_group_manager(app: FastAPI) -> CameraGroupManager:
    """Create the singleton CameraGroupManager instance."""
    global _CAMERA_GROUP_MANAGER

    if _CAMERA_GROUP_MANAGER is not None:
        return _CAMERA_GROUP_MANAGER

    _CAMERA_GROUP_MANAGER = CameraGroupManager(
        global_kill_flag=app.state.global_kill_flag,
        worker_registry=app.state.worker_registry,
        restore_store=restore_files.default_folder(),  # 4.7.1: only the server of the app keeps restore files
    )
    return _CAMERA_GROUP_MANAGER
