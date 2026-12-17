# H606 — Decision of the user on takes with the old name, Q1395

**Status:** absorbed into [`specs/recorder.md#610-a-take-with-the-old-in-file-name`](../../specs/recorder.md#610-a-take-with-the-old-in-file-name), [`specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31`](../../specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31), 2026-12-09 (commit to dom/old-name-takes; was accepted, 2026-12-09 (user, Q1395, Q1409 and Q1410)).

## Decision

The user wrote two answers on 2026-12-09.

- Q1395: "do not convert name change only takes, just open them without complaining."
- Q1409 and Q1410, after he saw the result of Q1395 and its conflict with the format repository:
  "don't put this into the code, skellyfileformat was never deployed so any recordings just exist on
  this machine. Do a one-time pass of recordings and convert them in place now, then remove any
  checks for the old skellyfileformat name in the codebase, it will never be needed."

The second answer replaces the first. The rule that stays:

1. The format was never deployed under the old name.
2. The takes of this machine are converted, one time. The conversion of 2026-12-03 did it: the
   supervisor checked that each recording of this machine has the new name. No conversion is left.
3. The code has no check and no reader for the old name. A file with the old name is not a file of
   this format [SFF-864, SFF-875].

This agrees with Q1124 of
[ADR-CY2V](CY2V-decisions-of-the-user-on-the-format-sync-to-skellyspecs.md) and with SFF-864 and item 2
of skellyspecs ADR-6PNN.

## Reason

The answers of the user.

## Alternatives rejected

- A reader that accepts the old name, with no message (Q1395, built and merged on 2026-12-09): the
  user removed it (Q1409, Q1410).
- A reader that refuses the old name with a message that names a converter, and the converter: the
  user rejected it (Q1395).
