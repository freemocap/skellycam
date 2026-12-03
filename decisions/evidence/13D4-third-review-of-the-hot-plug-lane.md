# 13D4: the third review of the hot-plug lane

This file holds the long text of item 20 and of the open questions of
[ADR-13D4](../entries/13D4-choices-of-the-hot-plug-lane.md) (proposed). The source is the third review of the lane
`dom/hotplug` on 2026-12-02.

## Item 20: a rescan that a recording refused runs after the stop

The rule of the user (Q1062): "an automatic rescan waits until a recording ends". Waiting means that the rescan
runs later.

The fault that the review found:

- `detectCameras.pending` sets `deviceChangesSeen` to `deviceChanges` (`cameras-slice.ts`).
- The rejected handler did not change it.
- `autoRescanDue` then stays false until `device_changes` changes again.
- The recording slice has no `startRecording.pending` handler. While a start request runs, `isRecording` of the UI
  is false, but the server already refuses a rescan with HTTP 409.
- Example: the user plugs in a camera and presses Record in 1 to 2 s. The UI sends `new_only`, gets 409, and does
  not rescan after the stop.

The fix: the cameras slice sets `deviceChangesSeen` to null when a live state shows a recording, and at the answer
of a stop request. A null while a recording runs is safe, because the recording blocks the rescan. The rule needs
no earlier state of the recording. The answer of the stop request covers a recording that no live state showed.

Not chosen: a reset in the rejected handler. The change of `loading` runs the effect again, and the UI sends the
refused request again in a loop.

Not covered: a start request that fails while no live state shows a recording. A rescan that got 409 in that time
runs only at the next change of `device_changes` or at Detect.

Test: T-REQ-148 (`camera-requests.md` 1.11).

## Question 1: a rescan in which one camera hangs

What happens today (item 19, `windows-capture.md` 7.6 item 16):

- The request answers HTTP 500 and puts the hung camera in `hung_camera_ids`.
- The stored result does not change, so the other new cameras of that rescan are not listed.
- The UI shows the error in the error line. It does not rescan again until `device_changes` changes or the user
  presses Detect.

The review recommends: hold the hung camera, run one more pass, and answer 200 with the row of that camera marked
`needs_detect`. This changes item 19 and 7.6 item 16.

Recommended answer: yes. The other new cameras then show, and the hung camera stays held.

## Question 2: the detection inside an apply request

What happens today (`windows-capture.md` 7.1, U17): an apply request runs a detection when a selected camera is
not in the stored result (`CameraGroupManager`, the apply path).

- It does not take `detect_lock`, so it can run at the same time as a rescan or a Detect.
- It passes no `hold`, and it reads the modes of each camera, also a held or a hung camera.
- It replaces the stored result. It does not change `detected_changes` or `hung_camera_ids`.

Recommended answer: take `detect_lock` and pass the hold, so that only an act of the user (Detect or "Update
Cameras") reads a held camera.
