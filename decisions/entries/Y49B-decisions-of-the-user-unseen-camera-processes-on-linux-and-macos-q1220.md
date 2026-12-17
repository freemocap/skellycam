# Y49B — Decisions of the user: unseen camera processes on Linux and macOS, OpenCV and control tests in certify, Q1220

**Status:** absorbed into [`specs/certify.md#1-purpose-and-the-start-question`](../../specs/certify.md#1-purpose-and-the-start-question), [`specs/certify.md#54-controls`](../../specs/certify.md#54-controls), [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-07 (user, Q1220 of 2026-12-07 and two statements of the same message; commit to dom/native-jpeg)).

## Decision

Q1220, the question that the user saw, word for word:

> **Unseen camera processes on Linux and macOS**: On those systems an orphan process gets a new parent when its
> parent dies, so a lookup by parent pid after the crash finds nothing. This is standard POSIX behaviour, but it
> is not verified on those systems here. What should certify do there?
> - **(A)** The session child starts its own process group, and the caller waits for and kills the whole group.
>   This is exact. The costs, from reading only: Ctrl+Z and a closed terminal no longer reach the session, and an
>   app that kills its own process group no longer reaches it.
> - **(B)** The session child sets a token in its environment, and the caller scans the environment of every
>   process. This works the same on all three systems, but macOS can refuse that read (not verified).
> - **(C)** No change on Linux and macOS for now. The unseen camera process ends by its heartbeat about 10 s later
>   and holds the camera until then. The test on those systems asserts exactly that behaviour, with no skip and no
>   expected-fail mark. Windows gets the fix you agreed to.

The recommendation with it, word for word: "(C) now. It is the smallest change and fits "stable first". The
reviewer and I both prefer it; (A) can come later if the 10 s hold shows up in practice. The lane author
recommended (A)."

Later the supervisor told the user that the new crash test had a skip on Linux and macOS, that (C) removes that
skip, and: ""yes" accepts (C)."

The answer of the user, his words, 2026-12-07: "Q1220 yes. OpenCV is already a known quantity, so I do not want
it as part of the certify tests. I will want the native control tests in the full certify tests, but we will
write them after 2.0.0 pre."

The rules:

1. On Linux and macOS, certify does not change for a camera process that the caller did not see. That process
   ends at its heartbeat limit, about 10 s after the crash of the session child. Windows gets the lookup of
   [ADR-8V1N](8V1N-decisions-of-the-user-certify-ends-unseen-camera-processes-q1218-q1219.md).
2. T-CERT-218 runs on each system. On Linux and macOS it asserts the behaviour of rule 1. It has no skip and no
   expected-fail mark.
3. OpenCV is not a part of the certify tests. The words are those of the user. The supervisor reads "the certify
   tests" as the checks that `skellycam.certify` runs. The user did not confirm this reading. What this rule
   removes is not decided: the supervisor lists the OpenCV parts of certify and asks the user.
   [ADR-V87Y](V87Y-decisions-of-the-user-the-opencv-block-of-certify-runs-only-on-request-q1221-to-q1224.md)
   holds his answer: the block stays, and it runs only on request.
4. The full level of certify gets the native control tests. They are written after the release 2.0.0 pre, not
   before.

## Reason

The user decided. For rule 3 he gave the reason: OpenCV is already a known quantity.

## Consequences

Option (A) and option (B) are not built. On Linux and macOS, a new run in the 10 s after such a crash can find
the camera busy.

Not verified on Linux and macOS: that an orphan gets a new parent, and that the work folder is deleted while
the camera process holds a file in it. T-CERT-218 in the Linux and macOS CI jobs gives the result.

No OpenCV part of certify is removed by this entry.

## Open work

[open-work.md](../open-work.md)
