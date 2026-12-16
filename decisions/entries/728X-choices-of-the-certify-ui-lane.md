# 728X — Choices of the certify UI lane

**Status:** proposed, 2026-12-15 (agent, lane `dom/certify-ui`; the design review of the supervisor). Items 1, 2, 3,
8, 14 and 17 hold decisions of the user (Q1597, Q1598, Q1599, Q1600, Q1602, Q1607, Q1615). The other items, and the
lock condition of item 1, are choices of the agent.

## Decision

The choices of the agent for the certify screens of the SkellyCam app
([`specs/certify.md` 22](../../specs/certify.md#22-the-certify-screens-of-the-skellycam-app-u-q1569-p)). The copy itself
is [ADR-VE43](VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md).

1. **The lock on an unseen platform** [U Q1597]. The user decided: "no, lock on an unseen platform as well".
   `lock_on_new_platform` is `True`, with the default `gated_kinds`. The lock condition (proposed): the app does not
   lock when a Detect of this server found no camera. Before the first Detect and while a Detect runs, the condition
   is true.
2. **Refuse Run while the live view is on** [U Q1598, Q1602]. The app does not close and open the cameras around a
   check. The shared start refuses with 409 `pipelines-running` and the words "the live view (press Close all cameras
   to turn it off). Stop it first." Run keeps its label and stays enabled. The refusal stays: the person stops the
   live view and then runs the check.
3. **No pop-up of SkellyCam** [U Q1599]. The user decided: "no, wait for freemocap to build the pop-up". The pop-up
   and the gate come in Build 2, after the shared pop-up is in the folder of FreeMoCap.
4. **The default `gated_kinds`.** A Connect gets 409 "still starting" until the first good status read of the copy,
   and for good while that read raises. The refresh loop makes the first read about 0.5 s after the start.
5. **The refresh loop.** The lifespan calls `refresh()` each 0.5 s. A failure is logged, and the loop goes on. It
   does not set the kill flag, because a fault of the certify status must not stop the camera app.
6. **`end_check()`** cancels, waits for the job to end through `refresh()` (at most `CAMERA_CANCEL_GRACE_SECONDS`),
   then calls `shutdown()`. It runs before the camera close and before the kill flag. It never raises: it logs an
   error of each step. A read of the `certification` field that raises gives `null` and one log line.
7. **The hold `detect`** while a Detect holds the lock of the camera group manager.
8. **The hold texts** [U Q1607] "the live view (press Close all cameras to turn it off)" and "a recording (press
   Stop Recording first)". They name the labels of the SkellyCam UI, as freemocap names its Close button.
9. **The certify parts start only when the app has a worker registry**, so a lifespan test with no registry does not
   change.
10. **`has_checks` is always true.** A plan enumerates the cameras in a child, and the copy reads `has_checks` each 5 s.
11. **The values** of `skellycam/certify_values.py` in `specs/certify.md` 22.2, also the `wedged_cameras` stop-gap.
12. **The relay** (Q7). The relay address and the repository of freemocap; the variable
    `SKELLYCAM_CERTIFY_RELAY_URL`.
13. **The full benchmark gate** (Q8). The shared rule stays: the full benchmark waits for a `pass` row of a quick
    check of the app.
14. **The UI style check** [U Q1600]. `kit.toml` excludes `skellycam-ui/src/certify-app`, as FreeMoCap excludes its copy
    of the player.
15. **A test fixture for the data folder.** An autouse fixture in `skellycam/tests/conftest.py` puts the data folder
    of the copy in a temporary folder and sets `SKELLYCAM_CERTIFY_RELAY_URL` to empty. It comes with the product code,
    because it patches `skellycam.certify_values`.
16. **The test IDs** start at T-CERT-330. T-CERT-323 to T-CERT-327 are planned on another branch.
17. **`INTERFACE_VERSION` 3, the gate off** [U Q1615]. `unchecked_cameras` and `cameras_checked` keep their
    defaults; the UI mounts no pop-up. The quick job takes `only_cameras`, and `cameras` only with it ("Check
    now"): "Run quick checks" and the plan cover each camera (proposed).

## Reason

- Item 1: the user decided the lock (Q1597). The condition: the copy reads it only at a status read, each 5 s. A
  condition that waited for a found camera would admit a Connect in the seconds after the first Detect. A system with
  no camera has nothing to check, so it does not lock after its first Detect.
- Item 2: the user decided it (Q1598). The user decided that the refusal stays, as in freemocap (Q1602). Certify
  sees only a camera group of its own process, and the check runs in a spawn child. Without the refusal the child
  opens cameras that the server has open.
- Item 3: the user decided it (Q1599). A pop-up of SkellyCam now would be a second original of a shared screen.
- Item 4: the admission of the copy refuses a gated kind while `start_required` is true, and `start_required` is true
  until the first good status read.
- Item 8: the user decided it (Q1607). The person reads how to clear the hold in the refusal.
- Items 5 to 10: camera safety at a stop, and no stop of the camera app for a fault of the certify status. The
  review of the build found that an error of `shutdown()` skipped the ordered camera close (item 6).
- Items 11 to 14: the same values as freemocap, where SkellyCam has no reason to differ. The user decided item 14
  (Q1600).
- Item 17: Q1615. With the gate off, a check of the planned labels could skip a new model; the user decides that
  with the gate lane.

## Evidence

The design of the lane and its review (supervisor, 2026-12-15). Code facts: the copy at FreeMoCap commit
`739425f26b3a3e1e25f591f426e906d0d96b2e50`, `quick_check.py` (`refuse_pipeline_start`, `start_required`,
`shutdown`). Item 17: the copy at FreeMoCap `4b566483`.

## Alternatives rejected

- A SkellyCam pop-up outside the copy now: two originals for a time.
- The lock condition "a camera is detected": a Connect in the seconds after the first Detect passes the admission.
- The refresh loop of freemocap, which sets the kill flag at a failure: it stops the camera app.
- `shutdown()` alone at a stop: it clears the run before the job ends, so a camera start passes the admission while
  the check child still holds the cameras.
