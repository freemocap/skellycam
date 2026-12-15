# 728X — Choices of the certify UI lane

**Status:** proposed, 2026-12-15 (agent, lane `dom/certify-ui`; the design review of the supervisor).

## Decision

The choices of the agent for the certify screens of the SkellyCam app
([`specs/certify.md` 22](../../specs/certify.md#22-the-certify-screens-of-the-skellycam-app-u-q1569-p)). The copy itself
is [ADR-VE43](VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md).

1. **No lock on a new platform** (waits for Q1597). `lock_on_new_platform` is `False` in the SkellyCam app. New
   camera models get the pop-up of Build 2. The dialog is required only while a full benchmark runs. If the user says
   yes: `True`, the default `gated_kinds`, and a `lock_condition` "a camera is detected".
2. **Refuse Run while the live view is on** (waits for Q1598). Build 1 has no close, check and reopen. The shared
   start refuses with 409 `pipelines-running` and the words "the live view. Stop it first." Run keeps its label and
   stays enabled.
3. **No pop-up in Build 1** (Q1599). The pop-up and the gate come in Build 2, after the shared pop-up is in the
   folder of FreeMoCap.
4. **`gated_kinds` is `{}`** while the lock is off. With the default kinds, a Connect gets 409 until the first good
   status read of the copy, and for good while that read raises.
5. **The refresh loop.** The lifespan calls `refresh()` each 0.5 s. A failure is logged, and the loop goes on. It
   does not set the kill flag, because a fault of the certify status must not stop the camera app.
6. **`end_check()`** cancels, waits for the job to end through `refresh()` (at most `CAMERA_CANCEL_GRACE_SECONDS`),
   then calls `shutdown()`. It runs before the camera close and before the kill flag.
7. **The hold `detect`** while a Detect holds the lock of the camera group manager.
8. **The hold texts** "the live view" and "a recording".
9. **The certify parts start only when the app has a worker registry**, so a lifespan test with no registry does not
   change.
10. **`has_checks` is always true.** A plan enumerates the cameras in a child, and the copy reads `has_checks` each 5 s.
11. **The values** of `skellycam/certify_values.py` in `specs/certify.md` 22.2, also the `wedged_cameras` stop-gap.
12. **The relay** (Q7). The relay address and the repository of freemocap; the variable
    `SKELLYCAM_CERTIFY_RELAY_URL`.
13. **The full benchmark gate** (Q8). The shared rule stays: the full benchmark waits for a `pass` row of a quick
    check of the app.
14. **The UI style check** (Q10). `kit.toml` excludes `skellycam-ui/src/certify-app`, as FreeMoCap excludes its copy
    of the player.
15. **A test fixture for the data folder.** An autouse fixture in `skellycam/tests/conftest.py` puts the data folder
    of the copy in a temporary folder and sets `SKELLYCAM_CERTIFY_RELAY_URL` to empty. It comes with the product code,
    because it patches `skellycam.certify_values`.
16. **The test IDs** start at T-CERT-330. T-CERT-323 to T-CERT-327 are planned on another branch.

## Reason

- Item 1: the words of the user for Q1555 name freemocap: "freemocap should only be locking the whole app if it has
  never run on that platform before." They do not answer this for SkellyCam.
- Item 2: certify sees only a camera group of its own process, and the check runs in a spawn child. Without the
  refusal the child opens cameras that the server has open.
- Item 3: a pop-up of SkellyCam now would be a second original of a shared screen.
- Item 4: the admission of the copy refuses a gated kind while `start_required` is true, and `start_required` is true
  until the first good status read.
- Items 5 to 10: camera safety at a stop, and no stop of the camera app for a fault of the certify status.
- Items 11 to 14: the same values as freemocap, where SkellyCam has no reason to differ.

## Evidence

The design of the lane and its review (supervisor, 2026-12-15). Code facts: the copy at FreeMoCap commit
`739425f26b3a3e1e25f591f426e906d0d96b2e50`, `quick_check.py` (`refuse_pipeline_start`, `start_required`,
`shutdown`).

## Alternatives rejected

- A SkellyCam pop-up outside the copy now: two originals for a time.
- The refresh loop of freemocap, which sets the kill flag at a failure: it stops the camera app.
- `shutdown()` alone at a stop: it clears the run before the job ends, so a camera start passes the admission while
  the check child still holds the cameras.
