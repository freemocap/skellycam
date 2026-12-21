"""Regression tests for PubSubTopicABC.close() teardown with unread queued data."""

import subprocess
import sys


def test_pubsub_topic_close_does_not_hang_on_unread_large_message():
    script = """
from dataclasses import dataclass
from skellycam.core.ipc.pubsub.pubsub_abcs import PubSubTopicABC, TopicMessageABC

@dataclass
class LargeMessage(TopicMessageABC):
    payload: bytes

class LargeTopic(PubSubTopicABC):
    message_type = LargeMessage

topic = LargeTopic()
topic.get_subscription()
# Exceed typical OS pipe buffer sizes (64 KB) without any consumer reading the queue.
topic.publish(LargeMessage(payload=b"x" * (512 * 1024)), print_log=False)
topic.close()
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        timeout=10,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"Subprocess failed: {result.stderr}"
