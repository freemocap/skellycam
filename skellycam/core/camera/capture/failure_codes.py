"""The failure codes of a camera failure and their default by stage (specs/unix-capture.md, 4.6.3). Pure.

A site that gives no code gets the default: `open-failed` at a stage before streaming, else
`stream-error`. A hung failure with no code gets `hung` (each hung row of the code table of 4.6.3).
"""

CODES = ("not-found", "no-access", "no-permission", "camera-in-use", "usb-bandwidth", "no-mode", "below-floor",
         "open-failed", "first-frame-timeout", "no-native-jpeg", "not-ready", "rate-low", "rate-high",
         "control-failed", "device-removed", "stalled", "hung", "disk-stall", "previous-process-alive",
         "stream-error", "format-changed", "process-ended", "start-method-fork")

# A wedge (certify.md 10.7 item 5): no frame for 2 s, a call that did not return, a camera that is gone, a camera
# process that ended. A close after one of these codes sets no control (unix-capture.md 4.7) [ADR-Z7F3]; each other
# failure restores. `process-ended` never reaches a close; it is here for the readers of the code (certify, the fall back).
WEDGE_CODES = ("stalled", "hung", "device-removed", "process-ended")

# host-api.md 6a [ADR-GN2W]: the close ended the camera process by force, or could not end it
CUT_CODES = ("camera-close-cut", "not-killed")
LEFT_OUT_STAGE = "check"  # the stage of an entry that `remember_left_out` writes (host-api.md 6a)
# certify.md: the reasons of `do_not_open` (the WEDGE_CODES keep their code); then the two codes that a host writes
# after its check (host-api.md 6a)
LEFT_OUT_REASONS = ("hung", "process-ended", "device-removed", "stalled", "camera-wedged", "state-unknown",
                    "not-closed", "control-write-timed-out", "check-ended-badly", "check-process-alive")


def blocks(failure: dict | None) -> bool:
    """windows-capture.md 11.3: a failure that keeps a camera closed on the automatic paths (the Run admission of a host,
    a carry, the auto-apply of the UI)."""
    failure = failure or {}
    return failure.get("stage") == LEFT_OUT_STAGE or failure.get("code") in (*CUT_CODES, *LEFT_OUT_REASONS)


def memory_failure(info: dict) -> dict | None:
    """11.3: the failure that the memory keeps for a status `info`. A later blocking failure or the hang flag beats a
    first failure that does not block, because the camera process keeps its first failure."""
    first = info.get("failure")
    if blocks(first):
        return first
    if blocks(info.get("later_failure")):
        return info["later_failure"]
    if info.get("hung"):
        return {"stage": "close", "reason": "the camera process hung", **(first or {}), "code": "hung"}
    return first

# "start stream" is the Media Foundation stage between `set mode` and `first frame` (windows-capture.md 12).
STAGES_BEFORE_STREAMING = ("detection", "open", "set mode", "start stream", "first frame", "set controls", "warm-up",
                           "rate check")


def default_code(stage: str, hung: bool = False) -> str:
    if hung:
        return "hung"
    return "open-failed" if stage in STAGES_BEFORE_STREAMING else "stream-error"
