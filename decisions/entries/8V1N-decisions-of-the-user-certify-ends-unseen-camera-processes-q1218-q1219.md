# 8V1N — Decisions of the user: certify ends the camera processes that it did not see, Q1218 and Q1219

**Status:** absorbed into [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#95-cleanup-a`](../../specs/certify.md#95-cleanup-a), [`.claude/skills/supervise-lanes/SKILL.md#reviews`](../../.claude/skills/supervise-lanes/SKILL.md#reviews), 2026-12-08 (commit to dom/housekeeping-6; was accepted, 2026-12-07 (user, Q1218 and Q1219 of 2026-12-07; commit to dom/native-jpeg).)

## Decision

The fault that the questions are about: the caller of certify asks the session child for its camera
processes at most one time each second. When the session child crashes less than about 1 s after it starts a
camera process, the caller did not see that process. The caller does not wait for it and does not kill it. The
process lives for about 10 s, until its heartbeat check ends it. It holds the camera and a log file in the work
folder. Certify returns before that and gives the cleanup row `delete-work-folder` with `not-deleted`.

Q1218, the question that the user saw, word for word:

> **Camera process the caller never saw**: After a crash of the session child, should certify also find and end
> the camera processes it did not see? The lane's fix options are:
> - (a) the session child reports each camera process's pid the moment it starts it;
> - (b) after a crash, the caller looks for processes whose parent is the dead child and waits for or kills them
>   like the others;
> - (c) retry the folder delete for a while, which hides the leftover process and does not end it.

The recommendation with it, word for word: "Yes, with (b): it needs nothing from the crashed child, and it ends
the process instead of hiding it. Because it touches how a camera is released, it gets a design review before
the build, then a test that fails first."

Q1219, the question that the user saw, word for word:

> **Push while this is open**: The current product branch (7a810948f: Q1212, housekeeping, the Q1217 entry) had a
> green full run here. The fault above is already in the commit on your fork, so CI there can stay red on this
> test until the fix lands. Do I push 7a810948f now?

The recommendation with it, word for word: "Yes, once the T-REC-48 diagnosis is in and is not a product fault of
its own. The push adds no new failure, and FreeMoCap gets the Q1212 rule that matches the kit."

Before the answer, the supervisor told the user that the T-REC-48 failure was a harness fault, that its fix was
merged, and that the branch was then at commit a52078a90 with a green full run. It asked again: "push a52078a90
to your fork now?"

The answer of the user to the two questions, his words, 2026-12-07: "Q1218-1219 agree".

The rules:

1. After a crash of the session child, certify also finds and ends the camera processes that the caller did
   not see. The caller looks for the processes whose parent is the dead session child. It waits for them or
   kills them as it does for the camera processes that it saw (option (b)).
2. The change gets a design review before the build. A test that fails without the fix comes before the fix.
3. Certify does not use a retry of the folder delete as the fix (option (c)).
4. The push of commit a52078a90 was allowed while the fork CI can stay red on the test of this fault. This was
   an answer for one push. The rule of Q1211 for a red fork CI does not change.

## Reason

The user decided. `specs/certify.md` says in section 9.5 that certify deletes the work folder also after a
crash. Item 6 of its section 8 says that the caller waits for the camera processes "that it saw". The spec
says nothing about a camera process that the caller did not see.

## Consequences

The spec, the tests and the code change in the lane of this entry. Until the fix is merged, the test of this
fault can fail on the Windows runner of the fork CI.

The push of rule 4 is done: the fork branch `dom/native-jpeg` is at commit a52078a90.

Not measured: how frequently the caller does not see a camera process, and the timing on the CI runner.

## Open work

[open-work.md](../open-work.md)
