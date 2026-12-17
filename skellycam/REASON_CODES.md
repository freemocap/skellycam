# Reason codes of skellycam

This file is the list of the reason codes and the notice codes of the certify run of skellycam. The contract
`report-format.md` of the repository `skellycertify` (section 5.4) requires it. The spec is
[`specs/certify.md`](../specs/certify.md) (sections 3, 8.3 and 15). Each code has one sentence of meaning. A
notice code also has its text for the person. `<name>` is the cleaned camera name of `values.camera`.

The common codes of the contract keep the meaning of the contract (section 5.3): `timed-out`, `crashed`,
`bad-output`, `hung-at-exit`, `cancelled`, `cameras-busy`, `not-built`, `over-budget`, `no-version`, `no-commit`,
`modified-tree`, `tree-not-checked` and `raised`. Section 5.3 of the contract gives their texts for the person, so this file
gives none.

The table "Codes of skellycam" is the first table with the column `Text for the person`. That column gives the text
for the person of each reason code of skellycam (format 1.12.0, section 5.4). Part 8 of section 4.2 of the contract
shows it. A cell that starts with `A note for the team` marks a note for the team, and part 8 shows no row for it.
The cell is exactly `A note for the team: no row.`, the spelling of section 5.3. The texts come word for word from
item 15 of the FreeMoCap plan of commit `e18cc832` (freemocap ADR-3BJ7). The rules are in section 3.8 of the spec
([ADR-22X5](../decisions/entries/22X5-choices-of-the-reason-texts-lane.md)).

## Common codes

| Code | Meaning |
|---|---|
| `timed-out` | The check or its child process ran longer than its time limit. |
| `crashed` | The child process or the camera process ended with no result. The fact `exit_code` holds its exit code when it is known. |
| `bad-output` | The child process gave output that is not a result. |
| `hung-at-exit` | The session child gave its result and did not end. Certify stopped it. |
| `cancelled` | The caller set `cancel` or `abandon`, so the check did not run to its end. |
| `cameras-busy` | A camera group of skellycam was open in the calling process, or another certify run held the run lock, so certify refused the run. |
| `not-built` | The check, or the source fact that it reads, does not exist in this version of skellycam. |
| `over-budget` | The check did not run because the time limit of the quick run was used up. |
| `no-version` | `package.version` is not a SemVer version. |
| `no-commit` | `package.commit` is not known. |
| `modified-tree` | `package.tree_modified` is not `false`. |
| `tree-not-checked` | `package.tree_modified` is `false`, but no check of this run proved it: `package.tree_check` is not `git`, `record` or `manifest`. |
| `raised` | A step raised an exception that has no code of skellycam. The fact `error` holds the class name, and the fact `errno` or `hresult` holds the error number when it has one. The report never holds the message. |

## Codes of skellycam

| Code | Meaning | Text for the person |
|---|---|---|
| `backend-missing` | The capture backend is not on this system. | the camera system of this computer is missing |
| `no-camera` | The run found no real camera. The camera part of the report reads "not checked". | no camera was found |
| `same-model` | Another camera of the same model had these checks in this run. | A note for the team: no row. |
| `ring-lapped` | The frame ring no longer held the frames that the check compares. | frames were lost before the check compared them |
| `no-mjpg-mode` | The camera has no MJPG mode at 30 fps or more. | does not send MJPG video at 30 fps or more |
| `camera-in-use` | Another program holds the camera. | another program is using the camera |
| `hung` | A bounded call of the camera did not return. The camera process ended hard. | stopped responding |
| `rate-low` | The frame rate is more than 3 % below the mode rate. Camera is slow. Try adding more light. | sends too few frames per second; try more light |
| `rate-high` | The frame rate is more than 3 % above the mode rate. | sends too many frames per second |
| `too-dark` | The frame is too dark to judge the check. | the image was too dark to check |
| `too-bright` | The frame is too bright to judge the check. | the image was too bright to check |
| `no-frame` | The check got no frame to measure its brightness, so it cannot judge. | no frames from the camera |
| `readback-differs` | A set value reads back as a different value. | does not keep a setting that was set |
| `setting-reverted` | A set value changed back to another value later. | changed a setting back by itself |
| `no-image-effect` | The image did not change as the set value requires. | a setting did not change the image |
| `no-native-jpeg` | The frames are not the camera's own JPEG frames, or skellycam encoded frames. | A note for the team: no row. |
| `jpeg-damaged` | A frame is not a complete JPEG, or its bytes differ from the bytes of the same frame in another place. | sends damaged JPEG frames |
| `jpeg-size-differs` | The JPEG size of a frame is not the size of the mode. | sends frames of the wrong size |
| `mode-not-granted` | The granted format, size or rate is not the requested one. | did not give the video format that was asked for |
| `take-not-finished` | The take did not start, or its manifest is not `finished`. | the test recording did not finish |
| `take-error` | The manifest of the take holds a `take_error`. | the test recording had an error |
| `rows-differ` | A timing sidecar does not have the frame count of the take as its row count. | the timing data of the test recording does not match its frames |
| `missing-rows` | A camera has a `missing` row, or the take has a `camera_dead` or `camera_file_short` warning. | frames are missing from the test recording |
| `gaps-unexplained` | The gaps of the source frame numbers are not equal to the replaced frames of the camera. | the test recording has gaps that cannot be explained |
| `group-rate-off` | The frame rate of the take is more than 1 % from the mode rate. | the frame rate of the test recording is wrong |
| `too-few-frames` | The take has fewer than 80 % of the frames of 3 seconds at the mode rate. | the test recording has too few frames |
| `frame-not-decodable` | A block of the camera file does not decode. | the test recording has frames that cannot be read |
| `fat-disk` | The recording folder is on a FAT disk, so the take cannot start. | the recording folder is on a FAT disk that cannot store files over 2 GB |
| `disk-stall` | A write of the take did not make progress within the stall limit. | writing the test recording stalled |
| `write-error` | A write of the take failed. | writing the test recording failed |
| `disk-slow` | In `system:disk`, the recorder waited longer than 500 ms to give a frame to the disk writer. | the disk was too slow for the test recording |
| `disk-full` | In `system:disk`, the disk of the recording folder has less free space than two times the bytes of the test recording, so the check did not write. | the disk of the recording folder is too full for the disk check |
| `usb-controller-limit` | The cameras on one USB host controller held their frame rates alone but not together. A `usb-controller` summary item has no reason, so the failure issue of the item uses this code. | the cameras keep their frame rate alone but not together on one USB controller |
| `clock-base-differs` | The time of a frame is not on the clock of its arrival time. | its frame times use a different clock |
| `clock-unknown` | The source cannot tell the clock of its frame times, so the check of the clock base cannot run. The timestamps gate then needs only the two checks of the sample times. | the clock of its frame times is not known |
| `sample-after-arrival` | A sample time is later than its arrival time. | its frame times are later than the arrival times |
| `sample-too-early` | The 95th percentile of the sample time minus the arrival time is more than 200 ms from zero. | its frame times are too far from the arrival times |
| `sequence-unreliable` | A long interval between two frames has no gap of the sequence number. | its frame numbers do not show the dropped frames |
| `no-sequence` | The source gives no sequence number, so `time-gaps` judges the gaps. | A note for the team: no row. |
| `has-sequence` | The source gives a sequence number, so `sequence` judges the gaps. | sends frame numbers |
| `frame-gaps` | The count of long intervals between arrivals went up during the take. | dropped frames during the test recording |
| `gate-check-failed` | A check that the roll-up check requires is `fail`. | a required check failed |
| `gate-check-not-run` | A check that the roll-up check requires is `not-run`. | a required check did not run |
| `no-manual-exposure` | The camera has no manual exposure, so skellycam cannot set its exposure. | has no manual exposure |
| `prior-failure` | The camera hung, crashed or was removed earlier in the run, so certify does not open it again. | failed earlier in the check, so it was not opened again |
| `prior-check-failed` | A check that this check needs did not pass. | an earlier check of this camera did not pass |
| `not-deleted` | The work folder of the run could not be deleted. | the test files were not deleted |
| `not-found` | The camera was gone at the open. | was not found when it was opened |
| `no-access` | The process has no access to the camera. | FreeMoCap has no access to the camera |
| `no-permission` | The application has no camera permission. | FreeMoCap has no camera permission |
| `usb-bandwidth` | The USB controller refused the stream for bandwidth. | the USB port does not have enough bandwidth; try another USB port |
| `no-mode` | The camera does not declare this mode. | does not have the video mode that was asked for |
| `below-floor` | The nearest mode is below 30 fps, or the size is below 640 wide or 360 high (windows-capture.md 22.2). | has no mode of 30 fps or more at 640 x 360 or larger |
| `open-failed` | The open failed for another cause. | did not open |
| `first-frame-timeout` | No first frame came in 5 seconds. | sent no image within 5 seconds |
| `not-ready` | The camera was not ready in 15 seconds. | was not ready within 15 seconds |
| `control-failed` | A set call of a control failed. | a camera setting did not change |
| `device-removed` | The camera was removed. | was unplugged during the check |
| `stalled` | The camera gave no frame for 2 seconds. | stopped sending images |
| `previous-process-alive` | An earlier camera process still holds the camera. | an earlier camera process still holds the camera |
| `start-method-fork` | The start method of the process is `fork`, so skellycam did not start the camera process: the host program must call `multiprocessing.set_start_method('spawn')` before it creates a multiprocessing object. | the camera process did not start |
| `stream-error` | The stream gave an error. | the video stream gave an error |
| `format-changed` | The format changed during the stream. | the video format changed during the check |
| `no-jpeg` | The Quick Sync check gave no JPEG (`numbers.failure` of `system:quick-sync`). | Intel Quick Sync gave no JPEG |
| `no-quick-sync` | The Quick Sync JPEG encoder does not open on this system, so its rate rows cannot run (`system:quick-sync-rate:...`). | A note for the team: no row. |
| `frames-late` | Too many frames came out of the JPEG encoder (Quick Sync or the CPU) later than two frame periods after they were due, or never (`system:quick-sync-rate:...`, `system:jpeg-encode-rate:...`). | JPEG encoding was too slow |
| `auto-not-off` | The camera still reads auto focus on after SkellyCam turned it off. | auto focus did not turn off |
| `control-absent` | The camera has no such control. | does not have this control |
| `no-auto-focus` | The camera has no auto focus that SkellyCam can turn on again. | A note for the team: no row. |
| `auto-off-as-found` | The camera had auto focus off now or at the first open of the run, so the auto focus step wrote nothing. | A note for the team: no row. |
| `focus-not-settable` | The capture source of the camera does not set focus. | focus cannot be set |
| `no-focus-value` | The camera gave no focus value to write. | gave no focus value |
| `too-little-detail` | The image with auto focus on has too little detail to show a blur. | the image has too little detail to check focus |
| `focus-step-stopped` | The auto focus step stopped at an earlier camera after a fault there. | the focus check stopped at an earlier camera |
| `focus-before-unknown` | The run has no known state of focus from before the run, so the close cannot put focus back. | A note for the team: no row. |
| `camera-wedged` | The camera hung, its process ended, or its open after the run failed (the cleanup row `release:<label>`). | stopped responding; unplug it and plug it in again |
| `camera-not-restored` | A setting of the camera is not as it was before the run (the cleanup row `release:<label>`). | a setting was not put back after the check |

## Notice codes

| Code | Meaning | Text for the person |
|---|---|---|
| `camera-wedged` | The camera hung, its process ended, or its open after the run failed. | Camera <name>: wedged, please replug |
| `camera-not-restored` | A setting of the camera is not as it was before the run. | Camera <name>: a setting is not as it was before the run. Open the camera in SkellyCam and set it again. |
| `camera-focus-off` | The auto focus step turned auto focus off, and nothing shows that it is on again. | Camera <name>: auto focus is still off after the run. Open it in SkellyCam and press Auto in the Focus row, or unplug it and plug it in again. |
