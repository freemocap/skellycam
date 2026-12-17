# V87Y — Decisions of the user: the OpenCV block of certify runs only on request, Q1221 to Q1224

**Status:** absorbed into [`specs/certify.md#1-purpose-and-the-start-question`](../../specs/certify.md#1-purpose-and-the-start-question), [`specs/certify.md#21-processes-a`](../../specs/certify.md#21-processes-a), [`specs/certify.md#22-the-product-path-a`](../../specs/certify.md#22-the-product-path-a), [`specs/certify.md#24-package-options-a`](../../specs/certify.md#24-package-options-a), [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-07 (user, two statements of 2026-12-07 after Q1221 to Q1224; commit to dom/native-jpeg)).

## Decision

Rule 3 of [ADR-Y49B](Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md) holds the
words of the user: "OpenCV is already a known quantity, so I do not want it as part of the certify tests." The
supervisor then listed the OpenCV parts of certify: one block, section 10.8 of `specs/certify.md`, in the level
`full`. It asked Q1221 (remove the whole block?), Q1222 (does the row of an iPhone or iPad go with it?) and Q1223
(does the option `open_retries` of the OpenCV source stay?).

The answer of the user, his words, 2026-12-07: "I want to keep the OpenCV tests as an optional flag we can run,
but don't run them by default on any system."

Q1224, the question that the user saw, word for word:

> **The form of the flag**: How is the OpenCV block turned on?
> - **(a)** An environment variable, for example `SKELLYCAM_CERTIFY_OPENCV=1`. With it set, the full level also
>   runs the OpenCV block, on any system. Without it, no OpenCV check runs and none is in the plan. The Windows
>   fall-back switch `SKELLYCAM_WINDOWS_CAPTURE=opencv` alone no longer turns the block on.
> - **(b)** A new argument of `skellycam.certify(...)`, for example `opencv=True`. This changes the signature that
>   the shared certify contract in skellycertify describes, so that contract and the FreeMoCap caller need a
>   change too.

The recommendation with it was (a). The user did not accept it.

The answer of the user, his words, 2026-12-07: "it's nearly always going to be freemocap running the tests, so
for Win, Mac, and Linux it must be an arg to skellycam.certify instead of an env var".

The rules:

1. The OpenCV block of certify (10.8) stays. No part of it is removed: the rate rows, the controls row, the row
   of an iPhone or iPad, `opencv:detect`, the report field `details.opencv`, and the option `open_retries`.
2. The block does not run by default on any system. Without the request of rule 3, no check of the block runs,
   and no check of the block is in the plan.
3. An argument of `skellycam.certify` requests the block, on Windows, Linux and macOS. An environment variable
   does not request it. `SKELLYCAM_WINDOWS_CAPTURE=opencv` alone does not request it.
4. This changes when the block runs (Q1066 and Q1073 of
   [ADR-V54P](V54P-opencv-block-decisions.md)). The other rules of the block do not change.

The user did not decide the name of the argument, its default form, or the level at which a request applies.
The lane puts these choices in a `proposed` entry.

## Reason

The user decided. His reasons: OpenCV is already a known quantity, and FreeMoCap is nearly always the program
that runs the tests.

## Consequences

On Linux and macOS, OpenCV is the only capture path of the product today. Without a request, the level `full`
then measures no capture rate on those systems.

The signature of `skellycam.certify` gets a new argument. The certify contract in the skellycertify repository
and the caller in FreeMoCap must learn it. This repository does not change them.

## Open work

[open-work.md](../open-work.md)
