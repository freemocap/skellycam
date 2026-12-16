"""The refusals of a camera request (windows-capture.md 8.3, camera-requests.md 2.4a item 7). A module of their own:
the group, its take and the manager all raise them, and a module that imports none of them has no import cycle."""

CLOSING = "The close of the cameras runs now or failed. Close the cameras, then send the request again."  # 2.4a 7
REQUEST_RUNS = "Another change of the cameras runs now. Send the request again when the cameras are ready."  # 2.4a 7


class RequestRefused(Exception):
    """A request that the whole-request check refuses (8.3): 422 by its content, 409 by the camera states. A dict
    `detail` is the JSON detail of certify.md 2.5.1 item 4."""

    def __init__(self, status_code: int, detail: str | dict):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail
