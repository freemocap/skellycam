import logging
import multiprocessing
from multiprocessing.sharedctypes import Synchronized, SynchronizedString
from dataclasses import dataclass, field

from skellycam.core.timestamps.timebase_mapping import TimebaseMapping
from skellycam.core.ipc.pubsub.pubsub_manager import create_camera_group_pubsub_manager, TopicTypes, PubSubTopicManager
from skellycam.core.ipc.pubsub.pubsub_topics import SetShmMessage
from skellycam.core.types.type_overloads import CameraGroupIdString, TopicSubscriptionQueue
from skellycam.utilities.check_main_processs_heartbeat import check_main_process_heartbeat
from skellycam.utilities.create_camera_group_id import create_camera_group_id

logger = logging.getLogger(__name__)


@dataclass
class CameraGroupIPC:
    group_id: CameraGroupIdString
    pubsub: PubSubTopicManager
    extracted_config_subscription: TopicSubscriptionQueue
    recording_finished_subscription: TopicSubscriptionQueue
    global_kill_flag: Synchronized
    heartbeat_timestamp: Synchronized
    timebase_mapping: TimebaseMapping = field(default_factory=TimebaseMapping)
    should_pause: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    shutdown_camera_group_flag: Synchronized = field(default_factory=lambda: multiprocessing.Value("b", False))
    # Written before shutdown is signalled, so the parent cannot race a queue's
    # feeder thread and lose the originating error. Sibling cancellation must
    # not overwrite the first failure.
    _failure_message: SynchronizedString = field(default_factory=lambda: multiprocessing.Array("c", 8192))

    @property
    def failure_message(self) -> str:
        # The byte limit can split the last UTF-8 character.
        return self._failure_message.value.decode("utf-8", errors="ignore")

    def report_camera_failure(self, camera_id: str, camera_index: int, stage: str, error: Exception) -> None:
        message = f"Camera {camera_id} (index {camera_index}) failed during {stage}: {type(error).__name__}: {error}"
        with self._failure_message.get_lock():
            if not self._failure_message.value:
                self._failure_message.value = message.encode("utf-8")[:8191]
        self.should_continue = False

    @classmethod
    def create(cls,
               global_kill_flag: Synchronized,
               heartbeat_timestamp: Synchronized,
               group_id: CameraGroupIdString | None = None) -> 'CameraGroupIPC':
        if group_id is None:
            group_id = create_camera_group_id()
        pubsub = create_camera_group_pubsub_manager(group_id=group_id)

        return cls(
            group_id=group_id,
            pubsub=pubsub,
            extracted_config_subscription=pubsub.topics[TopicTypes.EXTRACTED_CONFIG].get_subscription(),
            recording_finished_subscription=pubsub.topics[TopicTypes.RECORDING_FINISHED].get_subscription(),
            heartbeat_timestamp=heartbeat_timestamp,
            global_kill_flag=global_kill_flag,

        )

    @property
    def should_continue(self) -> bool:
        return (not self.shutdown_camera_group_flag.value
                and not self.global_kill_flag.value
                and check_main_process_heartbeat(global_kill_flag=self.global_kill_flag,
                                                 heartbeat_timestamp=self.heartbeat_timestamp, )
                )

    @should_continue.setter
    def should_continue(self, value: bool) -> None:
        logger.info(f"Setting should_continue to {value} for camera group {self.group_id}")
        self.shutdown_camera_group_flag.value = not value

    def publish_shm_message(self, shm_dto) -> None:
        """
        Publish a shared memory message to the pubsub system.
        """
        shm_update_message = SetShmMessage(
            camera_group_shm_dto=shm_dto,
        )
        self.pubsub.topics[TopicTypes.SHM_UPDATES].publish(shm_update_message)
