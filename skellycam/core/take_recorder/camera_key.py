"""The key and label of a camera (specs/recorder.md 6.2). The one place of the rule."""
import hashlib


def camera_key_and_label(camera_id: str) -> tuple[str, str]:
    """The `(camera_key, camera_label)` of a live `camera_id`: the rule of specs/recorder.md 6.2.
    The key is `camera_id` + the first 12 hexadecimal characters of the SHA-256 of its UTF-8 bytes. The label is the
    first 6 characters of the key. The key is provisional until step 5d, when it comes from the identity of the
    camera in the operating system. A key of today will not equal the key after 5d."""
    key = camera_id + hashlib.sha256(camera_id.encode("utf-8")).hexdigest()[:12]
    return key, key[:6]
