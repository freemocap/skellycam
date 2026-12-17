# 8KZZ — Decision of the user: Media Foundation is the default capture source on Windows (Q1042)

**Status:** absorbed into [`specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8`](../../specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8), [`specs/windows-capture.md#164-comparison-run-d48`](../../specs/windows-capture.md#164-comparison-run-d48), 2026-12-01 (commit to dom/mf-default; was accepted, 2026-12-01 (user, Q1042, relayed by the supervisor; commit to dom/mf-default)).

## Decision

Q1042, as asked: "Should Media Foundation become the default capture source on Windows now, instead of waiting for
the planned comparison run?" The recommendation: "Yes, if your review on it goes well. I would build it only after
that."

The user wrote, on 2026-12-01: "Otherwise agree to Q1041-Q1047". This accepted Q1042 with its condition
([ADR-N5HR](N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md) item 2). After his review of the
app by hand on Media Foundation (Q1041), he wrote: "Q1064 yes, Q1042 yes, shut the server down". This "yes" says
that the condition is met. It is the go-ahead to build.

1. On Windows, `SKELLYCAM_WINDOWS_CAPTURE` defaults to `media_foundation`. `SKELLYCAM_WINDOWS_CAPTURE=opencv`
   chooses the OpenCV source (`windows-capture.md` 14.2).
2. The comparison run of `windows-capture.md` 16.4 is not a gate for the default. It stays the gate for the
   deletion of the OpenCV source on Windows (D8).

## Reason

- On the OpenCV source the rate check measures the pace of the group, not the camera (`windows-capture.md` 10.6).
  The C922 got the slow flag and "add light" there on 2026-12-01. On Media Foundation the formula is valid.
- The user reviewed the app by hand on Media Foundation and said yes.

## Evidence

- The review session of 2026-12-01 on Media Foundation (`SKELLYCAM_WINDOWS_CAPTURE=media_foundation`, Q1041):
  the C922, which was flagged slow on OpenCV, logged no slow flag and no "add light" (report of the supervisor).
