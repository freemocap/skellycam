# FS8V — Choices of the phase 7 spec update

**Status:** proposed, 2026-12-08 (agent; spec lane of phase 7).

## Decision

The choices of the agent in draft 3 of `specs/unix-capture.md` and in `specs/certify.md`, for the rules of
[ADR-J83M](J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md) and
[ADR-YR30](YR30-decisions-of-the-user-after-the-design-review-of-the-phase-7-spec-q1293-to-q1304.md). The base is
draft 2 with the choices of [ADR-AT04](AT04-choices-of-the-linux-and-macos-capture-spec.md). The specs mark item n
as [FS8V n]. YR30 decides what this entry first proposed for the step back, the wedges, phase P, the rate and the
turn-on steps.

1. Source selection (unix-capture.md 4.9): one table of states, one of failures; the main process fixes the
   source at the group creation and hands it down (required in the camera process); no camera process reads the
   files; a system on OpenCV keeps the detection and `camera_id` of today; a full pass on this machine wins over a
   shipped `known-bad`; `pipeline:gate` `fail` is `failed-locally`; the exception of YR30 rule 1 applies only to
   `no-model-passed`; a model of a failed check gets its try at each open (the reading of the supervisor); the UI
   setting in `capture_choice.json`, below the environment setting; a wedge follows the Windows sections, and
   `WEDGE_CODES` stays; T-UNX-114, 116 and 118 retired.
2. Data (certify.md 2.5, 11.2, 11.3, 11.5): the local rows get `turn_on` and `turn_on_utc`, and a
   `not-run` never replaces a judged result; one list of system checks for the `pipeline` row; a shipped `systems`
   row has the key (OS key, ABI, backend), `report_utc` and `failing_models`; `known-bad` only for a failed system
   check, and `no-model-passed` when no model passed; one full report from a machine of the owner verifies a system.
3. The turn-on lists of certify.md 11.3: a model of a full run needs its gate and `exposure:<base>:readback`; the
   quick list uses only checks that quick has, with `settings-stick:readback`; a `not-run` gives `not-run`; a quick
   run checks a reviewed model while the system is off; no manual exposure route gives `fail`.
4. The alternatives (certify.md 10.9): phase P after the gate checks, then phase R re-checks the probed cameras,
   then H; a probe failure after a passed gate is only a fact (`probe_failed`); each probe in its own child (30 s
   with no message, 120 s in all), no `module`, no record row; the failure facts `call_ms`, `ioctl_request`,
   `ioctl_size`, `native_selector` and the key `driver_version`; `details.native` for each model, also a model whose open failed; the owner passes
   `opencv_checks=True`; the Linux probes run `V4L2Source` with `memory` and `buffer_count`; device classes.
5. Decided by YR30 rule 5.
6. macOS: step 2 of the probes runs each variant at 720p30 and at 1080p30; a take of 5 s through the product
   recorder for each JPEG route that works or appears (up to 7 for each model).
7. Decided by YR30 rule 9.
8. The time budget of certify.md 10.9 with four models, an estimate [NV]: Linux 1755 s (about 29 min), macOS
   2805 s (about 47 min, over the 45 minutes of J83M 11 by about 2 min); no probe is cut; the prune follows the
   first reports.
9. The status field `native_capture`, and the table of app texts of unix-capture.md 4.9.
10. Contract questions (certify.md 11.6): a record type for a capture system with no camera model; a read-only
    probe of a node that the product does not read (`v4l2-time-sources`) under item 3 of 5.6.
11. Focus and gain on V4L2: the auto controls set to 0 with no value; the ranges from `VIDIOC_QUERY_EXT_CTRL`. On
    macOS: `fcam` of the chosen route; the range from `fcnr`, `fcar` or `fcdr`.
12. Decided by YR30 rule 7.
13. The table of unix-capture.md 4.14: the features of the product after draft 2 on Linux and macOS; a hung camera
    is released by a Detect whose listing no longer has it.
14. The build order of unix-capture.md 4.15: the lanes L0 to L10; L10 builds the checks that the turn-on needs; L4
    after L6, L7, L0 and L10; L8 for the UI texts and the UI setting; L9, the handoff and the detection choice,
    last. The 60 fps lane of YR30 rule 11 is not in this spec.
15. Open for the owner: the app texts of unix-capture.md 4.9. Open for the contract: item 10.

## Reason

- Item 1: YR30 gives the rules; these choices make one state from them that a test can check.
- Items 2, 3: J83M rules 5 to 7 and YR30 rules 6 and 8 work on rows that certify already writes.
- Items 4, 6, 8: J83M rules 9 to 11 ask one run for all facts, with no spoil of later blocks ([C 5.6] item 5).
- Item 14: YR30 rule 6 asks one turn-on step; the last lane turns it on.

## Alternatives rejected

- A turn-on for each model beside the system: J83M rule 6 forbids it.
- The product writes into `camera_checks.json`: that file has one writer, certify.
- A retry of the native route after a time: it can flap, and each try is a stream start on a camera that can wedge.
- The alternatives in phases C and D: a wedge there costs the gate of that model.
- A dispatch to the native source in L1: it would run a native source before its controls exist.

## Open work

[open-work.md](../open-work.md)
